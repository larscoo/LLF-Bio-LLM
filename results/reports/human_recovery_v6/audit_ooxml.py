"""Read-only recovery investigation. Run with bundled Python (lxml/openpyxl).

Usage: python audit_ooxml.py REPO_ROOT ECMA_TRANSITIONAL_XSD_DIRECTORY
No input is saved or repaired. Core XSD projections are diagnostic views only.
"""
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import posixpath
import sys
from urllib.parse import unquote, urlsplit
from zipfile import ZipFile

from lxml import etree as X
from openpyxl import load_workbook

ROOT, SCHEMAS = map(Path, sys.argv[1:])
sys.path.insert(0,str(ROOT))
from llm_experiments import human_ooxml, human_workbook, human_acceptance

OUT=ROOT/'results/reports/human_recovery_v6'
SML=human_workbook.NS
R='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
schema_names={SML:'sml.xsd',
 'http://schemas.openxmlformats.org/drawingml/2006/main':'dml-main.xsd',
 'http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing':'dml-spreadsheetDrawing.xsd',
 'http://schemas.openxmlformats.org/officeDocument/2006/extended-properties':'shared-documentPropertiesExtended.xsd'}
schemas={ns:X.XMLSchema(X.parse(str(SCHEMAS/name))) for ns,name in schema_names.items()}
digest=lambda b:hashlib.sha256(b).hexdigest()


def projection(root):
    """Core-XSD view, not a full Office extension/MCE validator or file repair."""
    root=deepcopy(root);removed=Counter()
    known={SML,R,'http://schemas.openxmlformats.org/drawingml/2006/main',
           'http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing',
           'http://schemas.openxmlformats.org/officeDocument/2006/extended-properties',
           'http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes'}
    for element in list(root.iter()):
        if not isinstance(element.tag,str):continue
        # ext has an explicit schema wildcard: keep opaque extension payloads.
        if any(X.QName(a).localname=='ext' for a in element.iterancestors()):continue
        if X.QName(element).namespace not in known and element is not root:
            parent=element.getparent()
            if parent is not None:
                removed['extension_or_MC_elements']+=1;parent.remove(element)
            continue
        for key in list(element.attrib):
            if key.startswith('{') and X.QName(key).namespace not in known:
                removed['xml_space' if key=='{'+human_ooxml.XML+'}space' else 'extension_or_MC_attributes']+=1
                del element.attrib[key]
    return root,dict(removed)


def audit(path):
    result={'path':str(path.relative_to(ROOT)),'sha256':digest(path.read_bytes()),'bytes':path.stat().st_size}
    with ZipFile(path) as archive:
        names=archive.namelist();parts={n:archive.read(n) for n in names}
        result.update(zip_crc_pass=archive.testzip() is None,duplicate_parts=len(names)-len(set(names)),
                      part_sha256={n:digest(b) for n,b in parts.items()})
    roots={};errors=[];mce=[];xsd={};bindings={}
    parser=X.XMLParser(resolve_entities=False,no_network=True)
    for name,data in parts.items():
        if not name.endswith(('.xml','.rels','.vml')):continue
        try:root=X.fromstring(data,parser);roots[name]=root
        except X.XMLSyntaxError as e:errors.append({'part':name,'error':str(e)});continue
        bindings[name]={'root_namespace_bindings':root.nsmap,'compatibility_attributes':[
            {'element':X.QName(n).localname,'attribute':X.QName(k).localname,'value':v}
            for n in root.iter() if isinstance(n.tag,str) for k,v in n.attrib.items()
            if k.startswith('{'+human_ooxml.MC+'}')]}
        try:human_ooxml.check_xml(data,name)
        except ValueError as e:mce.append(str(e))
        schema=schemas.get(X.QName(root).namespace)
        if schema is not None:
            view,removed=projection(root);ok=schema.validate(view)
            xsd[name]={'core_projection_pass':ok,'view_exclusions':removed,
                       'errors':[e.message for e in schema.error_log]}
    rels={};relationship_errors=[]
    for name,root in roots.items():
        if not name.endswith('.rels'):continue
        owner='' if name=='_rels/.rels' else name.replace('/_rels/','/').removesuffix('.rels')
        rels[owner]={}
        for node in root:
            ident=node.get('Id');target=node.get('Target');external=node.get('TargetMode')=='External'
            if ident in rels[owner]:relationship_errors.append('Duplicate relationship '+name+' '+ident)
            if not target:relationship_errors.append('Empty target '+name);continue
            resolved=None if external else posixpath.normpath(posixpath.join(posixpath.dirname(owner),unquote(urlsplit(target).path)))
            if resolved and resolved.startswith('/'):resolved=resolved.lstrip('/')
            rels[owner][ident]={**node.attrib,'resolved_part':resolved}
            if resolved and resolved not in parts:relationship_errors.append('Missing relationship target '+name+' '+resolved)
        if owner and owner not in parts:relationship_errors.append('Missing relationship owner '+owner)
    dangling=[]
    for name,root in roots.items():
        for element in root.iter():
            for key,value in element.attrib.items():
                if key.startswith('{'+R+'}') and value not in rels.get(name,{}):dangling.append(name+' '+key+'='+value)
    types=roots['[Content_Types].xml'];defaults={};overrides={};type_errors=[]
    for el in types:
        key=el.get('PartName',el.get('Extension'));dest=overrides if el.get('PartName') else defaults
        if key in dest:type_errors.append('Duplicate content type '+key)
        dest[key]=el.get('ContentType')
    for name in parts:
        if name=='[Content_Types].xml':continue
        if '/'+name not in overrides and name.rsplit('.',1)[-1] not in defaults:type_errors.append('Uncovered content type '+name)
    for name in overrides:
        if name.lstrip('/') not in parts:type_errors.append('Missing overridden part '+name)
    sheets=[];workbook=roots['xl/workbook.xml'];shared=roots.get('xl/sharedStrings.xml')
    shared_count=0 if shared is None else len(shared)
    for s in workbook.findall('{*}sheets/{*}sheet'):
        part=rels['xl/workbook.xml'][s.get('{'+R+'}id')]['resolved_part'];root=roots[part]
        cells=root.findall('./{*}sheetData/{*}row/{*}c');formulas=[c for c in cells if c.find('{*}f') is not None]
        validations=root.findall('./{*}dataValidations/{*}dataValidation');cf=root.findall('./{*}conditionalFormatting')
        structural=[];seen=set();shared_formulas={}
        for c in cells:
            addr=c.get('r')
            if addr in seen:structural.append('Duplicate cell '+addr)
            seen.add(addr)
            if c.get('t')=='s' and not 0<=int(c.findtext('{*}v'))<shared_count:structural.append('Bad shared string '+addr)
            f=c.find('{*}f')
            if f is not None and f.get('t')=='shared' and f.text:shared_formulas[f.get('si')]=addr
        for c in formulas:
            f=c.find('{*}f')
            if f.get('t')=='shared' and f.get('si') not in shared_formulas:structural.append('Missing shared formula base '+c.get('r'))
        dv=root.find('{*}dataValidations')
        if dv is not None and dv.get('count') is not None and int(dv.get('count'))!=len(validations):structural.append('Data-validation count mismatch')
        sheets.append({'name':s.get('name'),'part':part,'state':s.get('state','visible'),
           'root_child_order':[X.QName(n).localname for n in root],
           'sheet_properties':dict(root.find('{*}sheetPr').attrib),'dimension':root.find('{*}dimension').get('ref'),
           'cells':len(cells),'cell_types':dict(Counter(c.get('t','n') for c in cells)),
           'formula_cells':len(formulas),'cached_formula_values':sum(c.find('{*}v') is not None for c in formulas),
           'error_cells':[c.get('r') for c in cells if c.get('t')=='e'],
           'validations':[{'attributes':dict(n.attrib),'formulas':[c.text for c in n]} for n in validations],
           'conditional_formats':[{'sqref':g.get('sqref'),'rules':[{'attributes':dict(r.attrib),'formulas':[c.text for c in r]} for r in g]} for g in cf],
           'hyperlinks':[dict(n.attrib) for n in root.findall('./{*}hyperlinks/{*}hyperlink')],
           'drawing_references':[dict(n.attrib) for n in root.findall('./{*}drawing')],
           'structural_errors':structural})
    try:
        loaded=load_workbook(path,read_only=True,keep_vba=True,data_only=False)
        readable={'readable':True,'sheets':loaded.sheetnames};loaded.close()
    except Exception as e:readable={'readable':False,'error':str(e)}
    result.update(xml_well_formedness_errors=errors,compatibility_errors=mce,namespace_bindings=bindings,
      relationships=rels,relationship_errors=relationship_errors,dangling_relationship_ids=dangling,
      content_types={'defaults':defaults,'overrides':overrides,'errors':type_errors},
      core_schema_projection=xsd,complete_office_extension_schema_validation=False,
      defined_names=[dict(n.attrib,text=n.text) for n in workbook.findall('{*}definedNames/{*}definedName')],
      calculation_properties=dict(workbook.find('{*}calcPr').attrib),calculation_chain_present='xl/calcChain.xml' in parts,
      worksheets=sheets,shared_string_items=shared_count,vba_sha256=digest(parts['xl/vbaProject.bin']),
      drawing_sha256={n:digest(b) for n,b in parts.items() if n.startswith('xl/drawings/')},
      programmatic_readability=readable,native_excel_open_save_reopen_verified=False)
    return result


if __name__=='__main__':
    paths=[ROOT/'docs/Review_Template_Rubric_v2_0_Macro.xlsm',
      ROOT/'results/tests/human_native_v2/synthetic_private/primary.xlsm',
      ROOT/'results/tests/human_native_v2/Human_Review_Synthetic_Completed.xlsm',
      *sorted((ROOT/'results/tests').glob('human_native_v[3456]/*.xlsm'))]
    reports=[audit(p) for p in paths]
    document={'schema_source':'https://ecma-international.org/wp-content/uploads/ECMA-376-4_5th_edition_december_2016.zip',
      'schema_archive_sha256':digest(Path('/private/tmp/ecma376_part4.zip').read_bytes()),
      'xsd_sha256':{p.name:digest(p.read_bytes()) for p in sorted(SCHEMAS.glob('*.xsd'))},
      'schema_limits':'Core ECMA transitional XSD views only: separately check MC scope, omit MC/extension markup outside explicit ext wildcard and xml:space attributes in validation-only memory. Original XML is never rewritten. Not full Office extension or native Excel validation.',
      'workbooks':reports}
    (OUT/'package_audit.json').write_text(json.dumps(document,indent=2,ensure_ascii=False)+'\n')
    for r in reports:
        print(r['path'], 'MC errors:',len(r['compatibility_errors']), 'core-XSD failures:',sum(not v['core_projection_pass'] for v in r['core_schema_projection'].values()),'readable:',r['programmatic_readability']['readable'])

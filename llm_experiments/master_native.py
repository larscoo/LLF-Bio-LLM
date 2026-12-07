"""Read-only native master validation; no repair, import or metric evaluation."""
from pathlib import Path
import xml.etree.ElementTree as ET
from zipfile import ZipFile

from dataset_pipeline import rubric_v20 as rubric
from . import review_consolidation as c, judge_review_runtime as rt
from . import human_ooxml, vba_integrity, human_native, human_acceptance


def parts(path):
    with ZipFile(path) as z:return {n:z.read(n) for n in z.namelist()}


def sheet_parts(data):
    rels={r.get('Id'):r.get('Target') for r in ET.fromstring(data['xl/_rels/workbook.xml.rels'])}
    out={}
    for node in ET.fromstring(data['xl/workbook.xml']).find('{*}sheets'):
        target=rels[node.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id')]
        out[node.get('name')]=target.lstrip('/') if target.startswith('/') else 'xl/'+target
    return out


def formulas(data):
    """Expand native shared formulas without calculating anything.

    Native compression may share across columns as well as rows; use the
    established read-only openpyxl A1 translator, never its XLSM serializer.
    """
    from openpyxl.formula.translate import Translator
    out={}
    for name,part in sheet_parts(data).items():
        root=ET.fromstring(data[part]);anchors={};items={}
        for cell in root.findall('./{*}sheetData/{*}row/{*}c'):
            f=cell.find('{*}f')
            if f is None:continue
            items[cell.get('r')]=f
            if f.get('t')=='shared' and f.text:anchors[f.get('si')]=(cell.get('r'),f.text)
        out[name]={}
        for address,f in items.items():
            if f.get('t')=='shared' and not f.text:
                if f.get('si') not in anchors:raise ValueError('Missing native shared-formula anchor')
                origin,text=anchors[f.get('si')]
                text=Translator('='+text,origin=origin).translate_formula(address)[1:]
            else:text=f.text or ''
            out[name][address]=text
    return out


def effective_rules(data):
    """All nine sheets; populated controls up to the existing 1,000-row bound."""
    result={};dxfs=list(ET.fromstring(data['xl/styles.xml']).find('{*}dxfs'))
    for name,part in sheet_parts(data).items():
        root=ET.fromstring(data[part]);dv={};cf={}
        populated=[int(r.get('r')) for r in root.findall('./{*}sheetData/{*}row') if len(r)]
        if populated and max(populated)>1000:raise ValueError('Control audit bound exceeded')
        for rule in root.findall('.//{*}dataValidation'):
            signature=(tuple(sorted((k,v) for k,v in rule.attrib.items() if k!='sqref' and k.split('}')[-1]!='uid')),
                       tuple(human_acceptance._xml_signature(n) for n in rule))
            for address in human_acceptance._addresses(rule.get('sqref')):dv.setdefault(str(address),[]).append(signature)
        for group in root.findall('{*}conditionalFormatting'):
            for rule in group:
                signature=(tuple(sorted((k,v) for k,v in rule.attrib.items() if k not in ('priority','dxfId'))),
                    tuple(human_acceptance._xml_signature(n) for n in rule),
                    human_acceptance._xml_signature(dxfs[int(rule.get('dxfId'))]) if rule.get('dxfId') is not None else None)
                for address in human_acceptance._addresses(group.get('sqref')):cf.setdefault(str(address),[]).append((int(rule.get('priority')),signature))
        if any(n.tag.endswith('}cfRule') and n.tag!=c.native.tag('cfRule') for n in root.iter()):raise ValueError('Unreviewed extension rule')
        result[name]={'validation':{k:sorted(v,key=repr) for k,v in dv.items()},
                      'formatting':{k:[v for _,v in sorted(items)] for k,items in cf.items()}}
    return result


def verify(saved,issued,*,final=False):
    """Compare actual native save to issuance, retaining independent evidence.

    Relationship IDs may be relabeled only if sheet names/numeric IDs/order,
    targets/code names/visibility remain identical. Formula caches on Übersicht
    can change through native recalculation; they are neither reported nor used.
    All scientific cell values and independent classifications must be exact.
    """
    saved,issued=Path(saved),Path(issued);sha=rt.digest(saved)
    xml=human_ooxml.validate_package_xml(saved);storage=c.validate_cell_storage(saved)
    layout=c.validate_main_layout(saved,final=final)
    a,b=parts(issued),parts(saved);before,after=rubric.workbook_source(issued),rubric.workbook_source(saved)
    allowed_native={'xl/calcChain.xml','xl/metadata.xml'}
    if (a.keys()^b.keys())-allowed_native:raise ValueError('Native package part inventory changed')
    def types(data):
        return sorted(tuple(sorted(n.attrib.items())) for n in ET.fromstring(data['[Content_Types].xml'])
                      if n.get('PartName','').lstrip('/') not in allowed_native)
    if types(a)!=types(b):raise ValueError('Native executable content types changed')
    def normal_styles(data):
        root=ET.fromstring(data['xl/styles.xml'])
        return [(n.tag,human_acceptance._xml_signature(n)) for n in root if n.tag!=c.native.tag('dxfs')]
    # Excel compacts unused/duplicate dxfs; effective rule checks below resolve
    # their actual formatting rather than requiring obsolete numeric dxf IDs.
    if normal_styles(a)!=normal_styles(b):raise ValueError('Native base styles changed')
    for name,part in sheet_parts(a).items():
        def cell_styles(raw):
            return {n.get('r'):n.get('s','0') for n in ET.fromstring(raw).findall('./{*}sheetData/{*}row/{*}c')
                    if n.find('{*}f') is not None or n.find('{*}v') is not None or n.find('{*}is') is not None}
        if cell_styles(a[part])!=cell_styles(b[part]):raise ValueError('Native cell style assignments changed')
    if tuple(before)!=tuple(after) or tuple(before)!=(*c.human_xml.SHEETS,*c.EXTRA_SHEETS):raise ValueError('Native nine-sheet inventory changed')
    if formulas(a)!=formulas(b):raise ValueError('Expanded native formula changed')
    for name in before:
        if before[name]['state']!=after[name]['state']:raise ValueError('Worksheet visibility changed')
        for address in set(before[name]['cells'])|set(after[name]['cells']):
            if name=='Übersicht' and address in before[name]['formulas']:continue
            if before[name]['cells'].get(address,'')!=after[name]['cells'].get(address,''):raise ValueError('Native immutable data or classification changed: '+name+'!'+address)
    rid='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id'
    sa=list(ET.fromstring(a['xl/workbook.xml']).find('{*}sheets'));sb=list(ET.fromstring(b['xl/workbook.xml']).find('{*}sheets'))
    if [{k:v for k,v in s.attrib.items() if k!=rid} for s in sa]!=[{k:v for k,v in s.attrib.items() if k!=rid} for s in sb]:raise ValueError('Sheet numeric IDs/order changed')
    pa,pb=sheet_parts(a),sheet_parts(b)
    if pa!=pb:raise ValueError('Native worksheet targets changed')
    for name in pa:
        def code(raw):
            n=ET.fromstring(raw).find('{*}sheetPr')
            return None if n is None else n.get('codeName')
        if code(a[pa[name]])!=code(b[pb[name]]):raise ValueError('Native code name changed')
    if human_native._macro_surface(a)!=human_native._macro_surface(b):raise ValueError('Executable macro surface/dependencies changed')
    vba=vba_integrity.compare(a['xl/vbaProject.bin'],b['xl/vbaProject.bin'])
    if effective_rules(a)!=effective_rules(b):raise ValueError('Native effective dropdown or conditional formatting changed')
    if rt.digest(saved)!=sha:raise ValueError('Actual native submission changed during validation')
    return {'status':'pass','saved_sha256':sha,'issued_sha256':rt.digest(issued),'layout':layout,
        'physical_storage':storage,'package_xml':xml,'immutable_scientific_inputs_assessments_and_notes':'exact',
        'expanded_formula_definitions':'exact','independent_and_final_classification_caches':'exact',
        'effective_controls_all_nine_sheets':'exact','base_styles_and_populated_cell_style_assignments':'exact','sheet_identities_and_resolved_relationship_targets':'exact',
        'vba':vba,'native_overview_caches':'not used or disclosed; native recalculation only',
        'researcher_native_session_independently_observed':False,'submission_modified':False}


def main(argv=None):
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('saved',type=Path);parser.add_argument('issued',type=Path)
    parser.add_argument('--final',action='store_true');parser.add_argument('--report',type=Path,required=True)
    args=parser.parse_args(argv)
    if args.report.exists():raise FileExistsError('Preserve existing native receipt; use a fresh report path')
    proof=verify(args.saved,args.issued,final=args.final)
    rt.write_json(args.report,proof)
    print(rt.canonical({'native_saved_copy_revalidation':'pass','report':str(args.report),'source_workbooks_modified':False}))
    return 0


if __name__=='__main__':raise SystemExit(main())

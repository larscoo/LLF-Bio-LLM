"""Prepare macro-preserving Rubric v2.0 copies from immutable completed runs.

Only worksheet XML inputs/row extensions and recalculation flags are patched.
The original ZIP parts (including VBA, hidden criteria, styles, relationships and
controls) are retained; no macro or Excel calculation engine is invoked.
"""
import argparse
from collections import Counter, defaultdict
from copy import deepcopy
import hashlib
from functools import lru_cache
import json
import os
from pathlib import Path
import re
import tempfile
import textwrap
import xml.etree.ElementTree as ET
import zipfile

from dataset_pipeline import rubric_v20
from .schema import strict_json

ROOT = Path(__file__).resolve().parents[1]
NS = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
ET.register_namespace('', NS)
def tag(name): return '{'+NS+'}'+name
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path): return strict_json(Path(path).read_text())
def records(path): return [strict_json(s) for s in Path(path).read_text().splitlines() if s.strip()]
def xml(element): return ET.tostring(element, encoding='unicode')


def discover(root=ROOT):
    # Reuse the catalogue's campaign grouping, setting/digest checks, disjoint
    # block checks and saved-summary validation rather than infer scope by name.
    import sys
    sys.path.insert(0, str(Path(root)/'scripts'))
    from build_results import catalogue
    index=catalogue(Path(root)); included=[]; excluded=[]
    for experiment in index['experiments']:
        active=[p for p in experiment['runs'] if p.startswith('results/runs/')]
        if not active: continue
        reason=None
        if len(active)!=len(experiment['runs']): reason='mixed active/archive group'
        elif experiment['scope']!='full': reason='not a full experiment according to campaign/task-set metadata'
        elif not experiment['complete']: reason='incomplete experiment'
        elif experiment['stats']['selected']!=140: reason='not the complete 140-task dataset'
        item={'experiment_id':experiment['id'],'source_runs':active,
              'selected':experiment['stats']['selected'],'recorded':experiment['stats']['recorded']}
        if reason: excluded.append({**item,'reason':reason});continue
        common=Path(os.path.commonpath(active))
        # Grouped runs are stored as individual immutable array blocks.
        if common.name=='blocks': common=common.parent
        included.append({**item,'directory':str(common)})
    return included,excluded


def source_pairs(experiment, root=ROOT):
    pairs=[]; inputs={}
    for relative in experiment['source_runs']:
        directory=Path(root)/relative
        selected=read(directory/'selected_tasks.json')['tasks']
        responses=records(directory/'responses.jsonl')
        if len({t['id'] for t in selected})!=len(selected):raise ValueError('Duplicate selected tasks.')
        if len({r['task_id'] for r in responses})!=len(responses):raise ValueError('Duplicate responses.')
        byid={r['task_id']:r for r in responses}
        if set(byid)!={t['id'] for t in selected}:raise ValueError('Missing/unexpected responses.')
        for task in selected:
            response=byid[task['id']]
            if task['task_type']!=response['task_type']:raise ValueError('Task category mismatch.')
            pairs.append((task,response))
        for name in ('config.json','selected_tasks.json','responses.jsonl','summary.json'):
            inputs[str((directory/name).relative_to(root))]=sha(directory/name)
    if len({t['id'] for t,r in pairs})!=len(pairs):raise ValueError('Duplicate tasks across blocks.')
    if len(pairs)!=experiment['selected']:raise ValueError('Incomplete experiment.')
    return pairs,inputs


def cell_value(cell, shared):
    value=cell.findtext(tag('v'))
    if cell.get('t')=='s':return shared[int(value)] if value is not None else ''
    if cell.get('t')=='inlineStr':return ''.join(x.text or '' for x in cell.findall('.//'+tag('t')))
    return value or ''


def set_text(cell, value):
    if len(value)>32767:raise ValueError('Excel cell limit would truncate original text.')
    for child in list(cell):cell.remove(child)
    cell.set('t','inlineStr')
    text=ET.SubElement(ET.SubElement(cell,tag('is')),tag('t'))
    text.set('{http://www.w3.org/XML/1998/namespace}space','preserve');text.text=value


def translate(formula, offset):
    # Only A1 references outside quoted Excel string literals; absolute row
    # references and whole-column references are intentionally left unchanged.
    parts=re.split(r'("(?:[^"]|"")*")',formula)
    for i in range(0,len(parts),2):
        parts[i]=re.sub(r'(?<![A-Za-z0-9_])([$]?[A-Z]{1,3})([0-9]+)\b',
            lambda m:m[1]+str(int(m[2])+offset),parts[i])
    return ''.join(parts)


def replace_data(raw, rows, dimension=None):
    text=raw.decode('utf-8')
    text=re.sub(r'<sheetData>.*?</sheetData>',lambda m:'<sheetData>'+''.join(xml(r) for r in rows)+'</sheetData>',text,flags=re.S)
    if dimension:text=re.sub(r'<dimension\b[^>]*/>',f'<dimension ref="{dimension}"/>',text,count=1)
    return text


@lru_cache(maxsize=4)
def input_headers(path,digest):
    return {k[:-1]:v for k,v in rubric_v20.workbook_source(Path(path))['Aufgaben & Antworten']['cells'].items()
            if k.endswith('1') and k[:-1].isalpha()}


def task_inputs(task,response, *, defer=True):
    correct=response.get('answer_correct')
    if type(correct) not in (bool,type(None)):raise ValueError('Unexpected stored answer correctness.')
    ex=response.get('explanation')
    if ex is not None and not isinstance(ex,str):raise ValueError('Invalid stored explanation type.')
    values={'A':task['task_type'],'B':task['id'],'C':response.get('heuristic_difficulty') or task['difficulty']['level'],
            'D':task['question'],'E':ex or '',
            'F':'correct' if correct is True else 'incorrect' if correct is False else '',
            'O':response.get('model') or ''}
    if defer:
        headers=input_headers(str(rubric_v20.TEMPLATE),sha(rubric_v20.TEMPLATE))
        for col in ('F','O'):
            if 'erst nach Bewertung' in headers.get(col,''):values[col]=''
    return values


def input_row_height(task,response):
    """Conservative display height; original text and column styles stay intact."""
    values=task_inputs(task,response)
    lines=max(sum(max(1,len(textwrap.wrap(line,width))) for line in values[col].split('\n'))
              for col,width in (('B',34),('D',64),('E',90)))
    return str(min(409.5,max(68,lines*15+12)))


def prepare_parts(template, pairs):
    with zipfile.ZipFile(template) as z:
        parts={n:z.read(n) for n in z.namelist()}
    shared=[''.join(t.text or '' for t in s.findall('.//{*}t')) for s in ET.fromstring(parts['xl/sharedStrings.xml'])]
    hidden=ET.fromstring(parts['xl/worksheets/sheet6.xml'])
    base_rows={int(r.get('r')):r for r in hidden.findall('.//'+tag('row'))}
    by_kind=defaultdict(list)
    for n,row in base_rows.items():
        cells={re.sub(r'\d','',c.get('r')):cell_value(c,shared) for c in row}
        if n>1 and cells.get('C'):by_kind[cells['A']].append((n,row,cells))
    main=ET.fromstring(parts['xl/worksheets/sheet4.xml'])
    original_rows=main.find(tag('sheetData'))
    original_by_row={int(r.get('r')):r for r in original_rows}
    rows=[deepcopy(original_by_row[1])]
    for n,(task,response) in enumerate(pairs,2):
        row=deepcopy(original_by_row.get(n,original_by_row[2]));row.set('r',str(n));row.set('ht',input_row_height(task,response));row.set('customHeight','1')
        cells={re.sub(r'\d','',c.get('r')):c for c in row}
        for col,c in cells.items():c.set('r',col+str(n))
        for col,value in task_inputs(task,response).items():
            c=cells.get(col)
            if c is None:c=ET.SubElement(row,tag('c'),{'r':col+str(n),'s':'2'})
            c.set('r',col+str(n));set_text(c,value)
        for col in ('H','I','K','L','N'):
            c=cells.get(col)
            if c is not None:
                for child in list(c):c.remove(child)
                c.attrib.pop('t',None)
        for col in ('G','J','M'):
            c=cells.get(col)
            if c is None:c=ET.SubElement(row,tag('c'),{'r':col+str(n),'s':'2'})
            if n not in original_by_row or c.find(tag('f')) is None:
                source=original_by_row[2].find(f"{tag('c')}[@r='{col}2']")
                for child in list(c):c.remove(child)
                c.set('t','str');ET.SubElement(c,tag('f')).text=translate(source.findtext(tag('f')),n-2)
            # Remove obsolete cached classifications; Excel recalculates on open.
            for child in list(c):
                if child.tag==tag('v'):c.remove(child)
        rows.append(row)
    text=replace_data(parts['xl/worksheets/sheet4.xml'],rows,f'A1:O{len(pairs)+1}')
    # Extend existing row-2 conditional rules to additional tasks, without
    # inventing colors/status definitions absent from the authoritative source.
    max_priority=max((int(r.get('priority')) for r in main.findall('.//'+tag('cfRule'))),default=0)
    extra=[]
    for cf in main.findall(tag('conditionalFormatting')):
        for area in cf.get('sqref').split():
            if not re.fullmatch(r'[A-Z]+2(?::[A-Z]+\d+)?',area):continue
            col=re.match(r'[A-Z]+',area)[0]
            if col not in ('F','G','J','N'):continue
            # Source rules may now cover the entire input region. Extend only
            # beyond existing coverage, retaining every authoritative rule.
            covered=max(int(re.search(r'\d+$',a.split(':')[-1])[0])
                for item in main.findall(tag('conditionalFormatting')) for a in item.get('sqref').split()
                if re.match(r'[A-Z]+',a)[0]==col)
            first=max(12,covered+1)
            if first>len(pairs)+1:continue
            node=deepcopy(cf);node.set('sqref',f'{col}{first}:{col}{len(pairs)+1}')
            for rule in node:
                max_priority+=1;rule.set('priority',str(max_priority))
                for f in rule.findall(tag('formula')):f.text=translate(f.text,first-2)
            extra.append(xml(node))
    if len(pairs)>10:text=text.replace('<dataValidations', ''.join(extra)+'<dataValidations',1)
    parts['xl/worksheets/sheet4.xml']=text.encode()
    criterion_count=0
    for sheetno in (2,3):
        target=ET.fromstring(parts[f'xl/worksheets/sheet{sheetno}.xml'])
        newrows=[deepcopy(target.find(tag('sheetData'))[0])];validations=deepcopy(target.find(tag('dataValidations')))
        re_cells=[];vc_cells=[];format_groups={}
        for task,response in pairs:
            for src,base,cells in by_kind[task['task_type']]:
                n=len(newrows)+1;row=deepcopy(base);row.set('r',str(n));row.set('ht','68');row.set('customHeight','1')
                for c in row:
                    col=re.sub(r'\d','',c.get('r'));c.set('r',col+str(n))
                    if col=='B':set_text(c,task['id'])
                    if col in ('G','H','I','J','K'):
                        for ch in list(c):c.remove(ch)
                        c.attrib.pop('t',None)
                newrows.append(row);(re_cells if cells['D']=='RE' else vc_cells).append('G'+str(n))
                # Copy the hidden criterion row's actual CF behavior, as the
                # existing macro's range copy does (including known stale colors).
                for cf in hidden.findall(tag('conditionalFormatting')):
                    for area in cf.get('sqref').split():
                        first,last=(area.split(':')+[area])[:2] if ':' in area else (area,area)
                        if re.sub(r'\d','',first)!='G' or not int(re.sub(r'\D','',first))<=src<=int(re.sub(r'\D','',last)):continue
                        for rule in cf:
                            copy=deepcopy(rule);copy.attrib.pop('priority',None)
                            for f in copy.findall(tag('formula')):f.text=translate(f.text,n-int(re.sub(r'\D','',first)))
                            key=re.sub(r'G\d+', 'G#',xml(copy));entry=format_groups.setdefault(key,([],copy))
                            entry[0].append(n)
        for dv in validations:
            formula=dv.findtext(tag('formula1')) or ''
            if 'Missing' in formula:dv.set('sqref',' '.join(re_cells))
            elif formula.startswith('"Correct,'):dv.set('sqref',' '.join(vc_cells))
        newcf=[]
        for priority,(indices,rule) in enumerate(format_groups.values(),1):
            rule.set('priority',str(priority));cf=ET.Element(tag('conditionalFormatting'),{'sqref':' '.join('G'+str(n) for n in indices)})
            cf.append(rule);newcf.append(xml(cf))
        text=replace_data(parts[f'xl/worksheets/sheet{sheetno}.xml'],newrows,f'A1:K{len(newrows)}')
        text=re.sub(r'<conditionalFormatting\b.*?</conditionalFormatting>','',text,flags=re.S)
        text=re.sub(r'<dataValidations\b.*?</dataValidations>',lambda m:''.join(newcf)+xml(validations),text,flags=re.S)
        parts[f'xl/worksheets/sheet{sheetno}.xml']=text.encode();criterion_count=len(newrows)-1
    overview=ET.fromstring(parts['xl/worksheets/sheet1.xml'])
    for c in overview.findall('.//'+tag('c')):
        if c.find(tag('f')) is not None:
            for v in list(c.findall(tag('v'))):c.remove(v)
    parts['xl/worksheets/sheet1.xml']=replace_data(parts['xl/worksheets/sheet1.xml'],list(overview.find(tag('sheetData')))).encode()
    parts['xl/workbook.xml']=re.sub(rb'<calcPr\b[^>]*/>',b'<calcPr calcId="191029" fullCalcOnLoad="1" forceFullCalc="1"/>',parts['xl/workbook.xml'])
    return parts,criterion_count


def expanded_validation_ranges(sheet,cells):
    """Describe the actual dropdown behavior at explicit input addresses."""
    def inside(address,area):
        col=re.match(r'[A-Z]+',address)[0];n=int(re.search(r'\d+',address)[0])
        bounds=area.split(':');first,last=bounds[0],bounds[-1]
        return (re.match(r'[A-Z]+',first)[0]<=col<=re.match(r'[A-Z]+',last)[0]
                and int(re.search(r'\d+',first)[0])<=n<=int(re.search(r'\d+',last)[0]))
    return {address:[(v['type'],v['formula1']) for v in sheet['validations']
                     if any(inside(address,area) for area in v['range'].split())] for address in cells}


def conditional_specs(sheet):
    result=[]
    for cf in sheet.findall(tag('conditionalFormatting')):
        areas=[]
        for area in cf.get('sqref').split():
            a,b=area.split(':') if ':' in area else (area,area)
            areas.append((re.match(r'[A-Z]+',a)[0],re.match(r'[A-Z]+',b)[0],
                          int(re.search(r'\d+',a)[0]),int(re.search(r'\d+',b)[0])))
        rules=[(tuple(sorted((k,v) for k,v in rule.attrib.items() if k!='priority')),
                tuple(f.text for f in rule.findall(tag('formula')))) for rule in cf]
        result.append((areas,areas[0][2],rules))
    return result


def conditional_rules_at(sheet,address,specifications=None):
    """Resolve relative CF references at one cell, preserving source semantics."""
    col=re.match(r'[A-Z]+',address)[0];n=int(re.search(r'\d+',address)[0]);result=[]
    for areas,anchor,rules in specifications if specifications is not None else conditional_specs(sheet):
        if any(a<=col<=b and start<=n<=end for a,b,start,end in areas):
            for attrs,formulas in rules:result.append((attrs,tuple(translate(f,n-anchor) for f in formulas)))
    return sorted(result)


def validate_workbook(path, template, pairs):
    catalog=rubric_v20.load_catalog()
    source=rubric_v20.workbook_source(template);actual=rubric_v20.workbook_source(path)
    inputs=actual['Aufgaben & Antworten']['cells']
    for n,(task,response) in enumerate(pairs,2):
        for col,value in task_inputs(task,response).items():
            if inputs.get(col+str(n),'')!=value:raise ValueError('Input text changed: '+col+str(n))
        for col in ('H','I','K','L','N'):
            if inputs.get(col+str(n),''):raise ValueError('Premature reviewer evaluation.')
    for name in source:
        if source[name]['state']!=actual[name]['state']:raise ValueError('Sheet visibility changed.')
        for addr,formula in source[name]['formulas'].items():
            if actual[name]['formulas'].get(addr)!=formula:raise ValueError('Existing formula changed: '+name+'!'+addr)
    formula_columns=('G','J','M')
    for n in range(2,len(pairs)+2):
        for col in formula_columns:
            address=col+str(n)
            if address not in actual['Aufgaben & Antworten']['formulas']:raise ValueError('Missing task aggregation formula: '+address)
            if address not in source['Aufgaben & Antworten']['formulas']:
                expected_formula=translate(source['Aufgaben & Antworten']['formulas'][col+'2']['text'],n-2)
                if actual['Aufgaben & Antworten']['formulas'][address]['text']!=expected_formula:raise ValueError('Incorrect extended formula: '+address)
    if source['_Kriterien_Vorlage']!=actual['_Kriterien_Vorlage']:raise ValueError('Hidden rubric altered.')
    expected=sum(len(catalog['catalogs'][t['task_type']]['criteria']) for t,r in pairs)
    with zipfile.ZipFile(template) as z:
        hidden_xml=ET.fromstring(z.read('xl/worksheets/sheet6.xml'))
    hidden_cells=source['_Kriterien_Vorlage']['cells']
    source_rows={value:int(address[1:]) for address,value in hidden_cells.items()
                 if re.fullmatch(r'C\d+',address) and address!='C1'}
    hidden_rules={ident:conditional_rules_at(hidden_xml,'G'+str(n)) for ident,n in source_rows.items()}
    for name in ('Kriterienbewertung A','Kriterienbewertung B'):
        cells=actual[name]['cells'];n=2
        for task,response in pairs:
            for criterion in catalog['catalogs'][task['task_type']]['criteria']:
                values={'A':task['task_type'],'B':task['id'],'C':criterion['id'],'D':criterion['dimension'],'E':criterion['description'],'F':criterion['applicability']}
                if any(cells.get(col+str(n))!=v for col,v in values.items()):raise ValueError('Criterion mapping changed.')
                if any(cells.get(col+str(n),'') for col in 'GHIJK'):raise ValueError('Invented criterion evaluation.')
                n+=1
        if n!=expected+2:raise ValueError('Criterion count mismatch.')
        all_ids=[v for a,v in cells.items() if re.fullmatch(r'C\d+',a) and a!='C1' and v]
        if len(all_ids)!=expected:raise ValueError('Extra/missing criterion rows.')
        expected_dropdowns={}
        row=2
        for task,response in pairs:
            for criterion in catalog['catalogs'][task['task_type']]['criteria']:
                expected_dropdowns['G'+str(row)]=catalog['statuses'][criterion['dimension']];row+=1
        mapped=expanded_validation_ranges(actual[name],expected_dropdowns)
        for address,statuses in expected_dropdowns.items():
            if mapped[address]!=[('list','"'+','.join(statuses)+'"')]:raise ValueError('Reviewer dropdown differs from criterion dimension: '+address)
        sheetno=2 if name.endswith(' A') else 3
        with zipfile.ZipFile(path) as z:target_xml=ET.fromstring(z.read(f'xl/worksheets/sheet{sheetno}.xml'))
        specifications=conditional_specs(target_xml)
        for n in range(2,expected+2):
            ident=cells['C'+str(n)];offset=n-source_rows[ident]
            rules=sorted((attrs,tuple(translate(f,offset) for f in formulas)) for attrs,formulas in hidden_rules[ident])
            if conditional_rules_at(target_xml,'G'+str(n),specifications)!=rules:raise ValueError('Criterion conditional formatting differs from source: '+name+'!G'+str(n))
    addresses=[col+str(n) for n in range(2,len(pairs)+2) for col in ('F','H','I','K','L','N')]
    main_dropdowns=expanded_validation_ranges(actual['Aufgaben & Antworten'],addresses)
    if main_dropdowns!=expanded_validation_ranges(source['Aufgaben & Antworten'],addresses):raise ValueError('Authoritative input dropdowns changed.')
    confirmed_values='"'+','.join(catalog['annotation_contract']['final_labels'])+'"'
    input_gaps=[a for a,v in main_dropdowns.items() if not v]
    incompatible_confirmed=[a for a,v in main_dropdowns.items() if a.startswith('N') and v!=[('list',confirmed_values)]]
    with zipfile.ZipFile(template) as a,zipfile.ZipFile(path) as b:
        changed=[name for name in a.namelist() if a.read(name)!=b.read(name)]
        if set(changed)-{'xl/workbook.xml',*[f'xl/worksheets/sheet{i}.xml' for i in (1,2,3,4)]}:raise ValueError('Unexpected changed workbook part.')
        if set(a.namelist())!=set(b.namelist()):raise ValueError('Workbook parts lost/added.')
    return {'task_response_pairs':len(pairs),'criterion_rows_per_reviewer':expected,'rubric_version':rubric_v20.VERSION,
        'existing_formulas_preserved':True,'VBA_and_unedited_ZIP_parts_byte_identical':True,
        'hidden_criteria_preserved':True,'original_inputs_exact':True,'reviewer_evaluations_empty':True,
        'reviewer_status_dropdowns_dimension_correct':True,'aggregation_formulas_all_task_rows':True,
        'reviewer_conditional_formats_match_source_per_cell':True,
        'input_dropdowns_match_authoritative_template':True,
        'full_run_input_dropdowns_consistent':not input_gaps and not incompatible_confirmed,
        'inherited_input_validation_gaps':input_gaps,
        'inherited_confirmed_label_dropdown_discrepancies':incompatible_confirmed,
        'VBA_executed':False,'Excel_recalculated':False,'template_ambiguities': [a['id'] for a in catalog['ambiguities']]}


def inspect_existing(path, pairs):
    """Describe an existing workbook without changing or validating away reviews."""
    sheets=rubric_v20.workbook_source(path)
    methods=sheets.get('Methodik',{}).get('cells',{})
    version='2.0' if methods.get('B28','').startswith('2.0;') else 'unknown/legacy'
    tasks=sheets.get('Aufgaben & Antworten',{}).get('cells',{})
    found=[v for k,v in tasks.items() if re.fullmatch(r'B[2-9]\d*|B1\d+',k) and v]
    expected={t['id'] for t,r in pairs}
    review_fields=[]
    for name in ('Kriterienbewertung A','Kriterienbewertung B'):
        cells=sheets.get(name,{}).get('cells',{})
        review_fields.extend(name+'!'+k for k,v in cells.items() if re.fullmatch(r'[G-K][0-9]+',k) and k[1:]!='1' and v)
    confirmed=[k for k,v in tasks.items() if re.fullmatch(r'N[0-9]+',k) and k!='N1' and v]
    task_review=[k for k,v in tasks.items() if re.fullmatch(r'[HIKL][0-9]+',k) and k[1:]!='1' and v]
    return {'rubric_version':version,'task_rows':len(found),'duplicate_task_ids':len(found)-len(set(found)),
        'missing_task_ids':sorted(expected-set(found)),'unexpected_task_ids':sorted(set(found)-expected),
        'nonempty_criterion_review_fields':len(review_fields),'confirmed_classification_cells':confirmed,
        'task_reviewer_fields':task_review,'has_reviewer_work':bool(review_fields or confirmed or task_review)}


def generate(experiment, root=ROOT, template=rubric_v20.TEMPLATE):
    rubric_v20.load_catalog();pairs,inputs=source_pairs(experiment,root)
    directory=Path(root)/experiment['directory'];rid=re.sub(r'[^A-Za-z0-9_.-]+','_',experiment['experiment_id'])
    output=directory/f'Review_{rid}_Rubric_v2.0.xlsm';metadata=output.with_suffix('.manifest.json')
    companion=output.with_suffix('.candidates.jsonl')
    if output.exists():
        inspection=inspect_existing(output,pairs)
        if not metadata.exists():return {'path':str(output.relative_to(root)),'status':'existing_preserved_unmanaged','inspection':inspection,'reason':'Existing workbook preserved; no trusted generation manifest.'}
        old=read(metadata)
        if old['input_sha256']!=inputs or old['template_sha256']!=sha(template):raise ValueError('Existing workbook has different source/template; preserved, not overwritten.')
        if old['workbook_sha256']!=sha(output):return {'path':str(output.relative_to(root)),'status':'existing_reviewer_work_preserved','inspection':inspection,'reason':'Workbook modified since preparation; preserve reviewer work.'}
        if not companion.exists() or sha(companion)!=old['candidate_sidecar_sha256']:raise ValueError('Candidate sidecar missing/changed; no overwrite.')
        validate_workbook(output,template,pairs)
        return {**old,'path':str(output.relative_to(root)),'status':'verified_existing'}
    if metadata.exists() or companion.exists():raise ValueError('Existing companion files; refusing overwrite.')
    parts,count=prepare_parts(template,pairs)
    with tempfile.NamedTemporaryFile(dir=directory,suffix='.xlsm',delete=False) as f:stage=Path(f.name)
    try:
        with zipfile.ZipFile(template) as original,zipfile.ZipFile(stage,'w') as new:
            for info in original.infolist():new.writestr(info,parts[info.filename])
        checks=validate_workbook(stage,template,pairs)
        os.link(stage,output)  # Atomic exclusive publication, never replace reviewer work.
    finally:stage.unlink(missing_ok=True)
    # No answer column exists in the template. Preserve exact structured answers,
    # raw public messages and generation status in a separate provenance sidecar.
    with companion.open('x',encoding='utf-8') as f:
        for task,response in pairs:f.write(json.dumps({'task_id':task['id'],'task_type':task['task_type'],
            'answer':response.get('answer'),'explanation':response.get('explanation'),
            'raw_response':response.get('raw_response'),'generation_status':response.get('status')},ensure_ascii=False)+'\n')
    report={'experiment_id':experiment['experiment_id'],'path':str(output.relative_to(root)),
        'status':'created','template_sha256':sha(template),'workbook_sha256':sha(output),
        'input_sha256':inputs,'candidate_sidecar':str(companion.relative_to(root)),
        'candidate_sidecar_sha256':sha(companion),'validation':checks,
        'remaining_steps':['Open copy in desktop Excel; enable automatic calculation and Calculate Now.',
            'Criterion rows are populated offline by copying hidden rows as the VBA algorithm specifies. Optional: run KriterienAktualisieren to confirm/synchronize; VBA was not executed here.',
            'Resolve authoritative template ambiguities before live judge calibration. No confirmed explanation labels or reviewer names were prefilled.']}
    with metadata.open('x',encoding='utf-8') as f:json.dump(report,f,ensure_ascii=False,indent=2)
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--report',type=Path,required=True)
    parser.add_argument('--check',action='store_true',help='Inventory only; no workbook writes.')
    args=parser.parse_args()
    if args.report.exists():raise ValueError('Report exists; choose a fresh report path.')
    included,excluded=discover()
    report={'rubric_version':'2.0','included':included,'excluded':excluded,
            'workbooks':[] if args.check else [generate(e) for e in included]}
    args.report.parent.mkdir(parents=True,exist_ok=True)
    args.report.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'full_experiments':len(included),'excluded_experiments':len(excluded),'workbooks':len(report['workbooks'])}))


if __name__=='__main__':main()

"""Read-only staging diagnostics; never an alternative trusted import path.

Records partial/unassessed native inputs verbatim even when integrity fails.
No ledger, finalized import, unblinded output or scientific score is created.
"""
import argparse
from collections import Counter
from copy import deepcopy
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from zipfile import ZipFile
import hashlib

from dataset_pipeline import rubric_v20 as rubric
from . import human_review as human, human_workbook as workbook, human_notes
from . import judge_review_runtime as rt


def _addresses(sqref, maximum=1000):
    for area in sqref.split():
        first,_,last=area.partition(':');last=last or first
        a,b=re.fullmatch(r'([A-Z]+)(\d+)',first),re.fullmatch(r'([A-Z]+)(\d+)',last)
        if not a or not b: raise ValueError('Unsupported cell area')
        col=lambda s:sum((ord(c)-64)*26**i for i,c in enumerate(s[::-1]))
        for row in range(int(a[2]),min(int(b[2]),maximum)+1):
            for number in range(col(a[1]),col(b[1])+1):
                yield (number,row)


def _xml_signature(node):
    if node is None:return None
    return (node.tag,tuple(sorted(node.attrib.items())),node.text or '',tuple(_xml_signature(c) for c in node))


def native_rules(path):
    """Effective per-cell rules, ignoring only transport grouping/priority gaps.

    Actual rule order, conditions, stop flags and differential styles remain.
    This is diagnostic evidence, never permission to bypass pinned checks.
    """
    result={}
    with ZipFile(path) as z:
        styles=ET.fromstring(z.read('xl/styles.xml'));dxfs=list(styles.find('{*}dxfs'))
        for i,name in enumerate(workbook.SHEETS,1):
            root=ET.fromstring(z.read(f'xl/worksheets/sheet{i}.xml'))
            dv={};cf={}
            for rule in root.findall('.//'+workbook.tag('dataValidation')):
                signature=(tuple(sorted((k,v) for k,v in rule.attrib.items() if k!='sqref' and k.split('}')[-1]!='uid')),tuple(_xml_signature(c) for c in rule))
                for addr in _addresses(rule.get('sqref')):dv.setdefault(str(addr),[]).append(signature)
            for group in root.findall(workbook.tag('conditionalFormatting')):
                for rule in group:
                    attrs={k:v for k,v in rule.attrib.items() if k not in ('priority','dxfId')}
                    signature=(tuple(sorted(attrs.items())),tuple(_xml_signature(c) for c in rule),
                               _xml_signature(dxfs[int(rule.get('dxfId'))]) if rule.get('dxfId') is not None else None)
                    for addr in _addresses(group.get('sqref')):cf.setdefault(str(addr),[]).append((int(rule.get('priority')),signature))
            result[name]={'validations':{k:sorted(v,key=repr) for k,v in dv.items()},
                          'conditional_formats':{k:[v for _,v in sorted(values)] for k,values in cf.items()},
                          'extension_rule_count':sum(c.tag.endswith('}cfRule') and c.tag!=workbook.tag('cfRule') for c in root.iter())}
    return result


def stage(private, submitted, output):
    private,manifest,mapping,snapshots=human._private(private)
    submitted,output=Path(submitted),Path(output)
    if output.exists():raise FileExistsError('Choose a fresh staging destination')
    if 'primary' not in manifest['assignments']:raise ValueError('Primary assignment required')
    meta=manifest['assignments']['primary'];issued=private/meta['issued_file']
    before=rt.digest(submitted);a,b=workbook.worksheet_cells(submitted),workbook.worksheet_cells(issued)
    try:workbook.verify_submission(submitted,issued,meta['locations']);strict=None
    except ValueError as e:strict=str(e)
    rules_a,rules_b=native_rules(submitted),native_rules(issued)
    allowed={'Aufgaben & Antworten':set(),'Kriterienbewertung A':set()}
    for loc in meta['locations'].values():
        allowed['Aufgaben & Antworten'].update(col+str(loc['task_row']) for col in ('G','I'))
        allowed['Kriterienbewertung A'].update(col+str(n) for n in range(loc['criterion_first'],loc['criterion_last']+1) for col in 'GHIJK')
    immutable_differences={name:[addr for addr in set(a[name]['cells'])|set(b[name]['cells'])
                               if addr not in allowed.get(name,set()) and addr not in b[name]['formulas']
                               and a[name]['cells'].get(addr,'')!=b[name]['cells'].get(addr,'')] for name in workbook.SHEETS}
    criteria=a['Kriterienbewertung A']['cells'];main=a['Aufgaben & Antworten']['cells'];catalog=rubric.load_catalog()
    rows=[];counts=Counter();rating_count=0;valid_criteria=0
    with ZipFile(submitted) as z:
        root=ET.fromstring(z.read('xl/worksheets/sheet4.xml'))
        caches={c.get('r'):c.findtext('{*}v') for c in root.findall('.//{*}sheetData/{*}row/{*}c') if c.find('{*}f') is not None}
    for rid,loc in meta['locations'].items():
        raw=[{'criterion_id':criteria.get('C'+str(n),''),'dimension':criteria.get('D'+str(n),''),
              'description':criteria.get('E'+str(n),''),'applicability':criteria.get('F'+str(n),''),
              **{key:criteria.get(col+str(n),'') for col,key in [('G','status'),('H','justification'),('I','evidence_quote'),('J','checked'),('K','reviewer_note')]}}
             for n in range(loc['criterion_first'],loc['criterion_last']+1)]
        rated=sum(bool(c['status']) for c in raw);rating_count+=rated
        entered=any(c[k] for c in raw for k in ('status','justification','evidence_quote','checked','reviewer_note')) or bool(main.get('I'+str(loc['task_row']),''))
        bucket='unassessed' if not entered else 'ratings_complete' if rated==len(raw) else 'partially_entered'
        counts[bucket]+=1
        pub=snapshots['primary'][rid];candidate,reference=deepcopy(pub['candidate']),deepcopy(pub['reference'])
        candidate['task_id']=reference['task_id']=rid
        converted=deepcopy(raw)
        for item in converted:item['status']=item['status'] or None
        try:
            for c in converted:c.update(human_notes.criterion_fields(c['status'],c['checked'],c['reviewer_note'],c['dimension'],reference['task_applicability'][c['criterion_id']]))
            review={'review_schema_version':rt.SCHEMA_VERSION,'rubric_version':'2.0','task_id':rid,'task_type':candidate['task_type'],
                    'criterion_evaluations':converted,**human_notes.task_fields(main.get('I'+str(loc['task_row']),''))}
            checked=rt.validate_review(review,candidate,reference,catalog);error=None
            counts['scientifically_complete' if checked['complete'] else 'scientifically_incomplete']+=1
            valid_criteria+=len(converted)
        except (ValueError,KeyError,TypeError) as e:error=str(e);counts['scientifically_invalid']+=1
        try:provisional=rubric.aggregate({c['criterion_id']:c['status'] for c in converted},candidate['task_type'])['label']
        except (ValueError,KeyError):provisional=None
        cached=caches.get('F'+str(loc['task_row']))
        rows.append({'review_id':rid,'entry_state':bucket,'raw_criterion_records':raw,'rated_criteria':rated,
                     'scientific_validation_error':error,'trusted_import':False,'task_reviewer_note':main.get('I'+str(loc['task_row']),''),
                     'rating_only_provisional_label':provisional,'excel_cached_label':cached,
                     'aggregation_cache_agrees':None if cached is None else cached==provisional})
    with ZipFile(submitted) as z,ZipFile(issued) as original:
        vb={'issued_sha256':hashlib.sha256(original.read('xl/vbaProject.bin')).hexdigest(),
            'submitted_sha256':hashlib.sha256(z.read('xl/vbaProject.bin')).hexdigest(),
            'issued_size':len(original.read('xl/vbaProject.bin')),'submitted_size':len(z.read('xl/vbaProject.bin'))}
    report={'staging_only':True,'trusted_import':False,'submitted_sha256':before,'pinned_layout_version':manifest['workbook_layout_version'],
            'strict_integrity_error':strict,'vba':vb,'expected_reviews':len(rows),'counts':dict(counts),
            'immutable_cell_differences':immutable_differences,'six_sheet_structure_equal':tuple(a)==tuple(b)==workbook.SHEETS,
            'raw_criterion_rows':sum(len(r['raw_criterion_records']) for r in rows),'entered_ratings':rating_count,
            'scientifically_valid_criterion_rows':valid_criteria,'trusted_imported_criterion_rows':0,'duplicate_review_ids':[],
            'cached_aggregations_available':sum(r['excel_cached_label'] is not None for r in rows),
            'cached_aggregation_mismatches':[r['review_id'] for r in rows if r['aggregation_cache_agrees'] is False],
            'sheet_checks':{name:{'formulas_equal':a[name]['formulas']==b[name]['formulas'],
                                  'raw_validations_equal':a[name]['validations']==b[name]['validations'],
                                  'effective_validations_equal':rules_a[name]['validations']==rules_b[name]['validations'],
                                  'raw_cf_equal':a[name]['conditional_formats']==b[name]['conditional_formats'],
                                  'effective_cf_equal':rules_a[name]['conditional_formats']==rules_b[name]['conditional_formats'],
                                  'effective_validation_differences':[addr for addr in rules_a[name]['validations'].keys()|rules_b[name]['validations'].keys()
                                                                     if rules_a[name]['validations'].get(addr)!=rules_b[name]['validations'].get(addr)],
                                  'extension_cf_rules':rules_a[name]['extension_rule_count']} for name in workbook.SHEETS},
            'finalization_or_unblinding_permitted':False}
    output.mkdir(parents=True)
    rt.write_json(output/'staging_report.json',report);rt.write_jsonl(output/'partial_records.jsonl',rows)
    if rt.digest(submitted)!=before:raise ValueError('Submitted workbook changed during diagnostics')
    return report


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--private',type=Path,required=True);p.add_argument('--workbook',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args(argv);r=stage(a.private,a.workbook,a.output)
    print(rt.canonical({k:r[k] for k in ('staging_only','strict_integrity_error','expected_reviews','counts','entered_ratings')}))


if __name__=='__main__':main()

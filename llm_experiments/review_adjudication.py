"""Authorized response-level adjudication; independent scientific ratings stay immutable."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import csv
import re
import xml.etree.ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED

from dataset_pipeline import rubric_v20 as rubric
from . import review_consolidation as c, judge_review_runtime as rt, human_contract
from . import master_native, human_review, human_review_v3

VERSION='1.0'
LABELS=tuple(rubric.load_catalog()['annotation_contract']['final_labels'])


def usable(state):
    return bool(state and state.get('present') and state.get('valid') is True
                and state.get('complete') is True and state.get('label') in LABELS)


def decide(eligible,judge_a=None,judge_b=None,human=None):
    """Apply the authorized priority, never a vote or scientific reassessment."""
    source='unresolved_disagreement';rule='3';label=None;reason='missing_incomplete_or_invalid_judge_assessment'
    if not eligible:source='ineligible_response';rule='4';reason='excluded_from_explanation_evaluation'
    elif human and human.get('present'):
        if usable(human):source='human_review';rule='1';label=human['label'];reason='complete_valid_human_precedence'
        else:reason='human_review_incomplete_or_invalid_no_judge_fallback'
    elif usable(judge_a) and usable(judge_b):
        if judge_a['label']==judge_b['label']:source='judge_consensus';rule='2';label=judge_a['label'];reason='exact_complete_valid_ordinal_agreement'
        else:reason='ordinal_judge_disagreement'
    return {'policy_version':VERSION,'rule':rule,'adjudication_source':source,'reason':reason,
        'final_explanation_classification':label,'final_binary_classification':rubric.binary_label(label),
        'requires_manual_adjudication':bool(eligible and label is None),'adjudicated':label is not None}


def review_states(entry,context):
    result={}
    for slot in ('judge_a','judge_b','human'):
        review=entry['reviews'].get(slot)
        present=review is not None or slot=='human' and entry.get('human') is not None
        state={'present':present,'valid':False,'complete':False,'label':None}
        if review is not None:
            try:
                inp=context['responses'][entry['response_key']]
                validator=human_contract.validate_review if slot=='human' else rt.validate_review
                proof=validator(review,inp['candidate'],inp['reference'],rubric.load_catalog())
                aggregation=c.aggregate(review)
                state.update(valid=True,complete=proof['complete'],label=aggregation['label'] if aggregation['label'] in LABELS else None)
            except (ValueError,KeyError,TypeError) as error:state['validation_error']=str(error)
        result[slot]=state
    return result


def final_formula(row,states,locations,ends):
    """Native non-volatile logical/count/lookup formulas only; source validity plus live completeness guards.

    Full scientific validity is established by the pinned trusted validators,
    never inferred from an Excel label alone. Live guards additionally reject
    missing/duplicate criterion blocks, invalid dimension statuses and unchecked
    rows. Existing invalid/incomplete human evidence cannot trigger fallback.
    """
    def quote(value):return '"'+str(value).replace('"','""')+'"'
    def guard(slot,label_col,status_col):
        sheet={'judge_a':'Kriterienbewertung A','judge_b':'Kriterienbewertung B','human':c.HUMAN_SHEET}[slot]
        prefix="'"+sheet+"'!";items=locations[slot]
        valid='TRUE' if usable(states[slot]) else 'FALSE'
        tests=[valid,f'{status_col}{row}="reviewed"','OR('+','.join(f'{label_col}{row}={quote(v)}' for v in LABELS)+')',
               f'COUNTIF({prefix}$B$2:$B${ends[slot]},B{row})={len(items)}']
        catalog=rubric.load_catalog()
        if items:
            items=sorted(items,key=lambda i:i['row']);first,last=items[0]['row'],items[-1]['row']
            if last-first+1!=len(items):raise ValueError('Criterion block must remain contiguous')
            span=lambda col:f'{prefix}${col}${first}:${col}${last}'
            ids='{'+ ';'.join(quote(i['criterion_id']) for i in items)+'}'
            dims='{'+ ';'.join(quote(i['dimension']) for i in items)+'}'
            tests.extend([f'COUNTIFS({span("B")},B{row},{span("J")},"ja")={len(items)}',
                          f'SUMPRODUCT(--({span("C")}={ids}))={len(items)}',
                          f'SUMPRODUCT(--({span("D")}={dims}))={len(items)}'])
            valid_terms=[]
            for dimension in ('RE','VC'):
                choices='{'+','.join(quote(v) for v in catalog['statuses'][dimension])+'}'
                valid_terms.append(f'({span("D")}="{dimension}")*ISNUMBER(MATCH({span("G")},{choices},0))')
            tests.append('SUMPRODUCT('+ '+'.join(valid_terms)+f')={len(items)}')
        return 'AND('+','.join(tests)+')'
    hprefix="'"+c.HUMAN_SHEET+"'!"
    present='TRUE' if states['human']['present'] else 'FALSE'
    hp=f'OR({present},R{row}<>"nicht ausgewählt",COUNTIF({hprefix}$B$2:$B${ends["human"]},B{row})>0)'
    hg=guard('human','Q','R');ag=guard('judge_a','G','H');bg=guard('judge_b','J','K')
    formula=f'IF(T{row}<>"ja","",IF({hp},IF({hg},Q{row},""),IF(AND({ag},{bg},G{row}=J{row}),G{row},"")))'
    if len(formula)>8192:raise ValueError('Final formula exceeds native Excel limit')
    return formula


def locations(sheets):
    result={};ends={}
    for slot,name in [('judge_a','Kriterienbewertung A'),('judge_b','Kriterienbewertung B'),('human',c.HUMAN_SHEET)]:
        result[slot]={};cells=sheets[name]['cells'];last=2
        for addr,cid in cells.items():
            if not re.fullmatch(r'C[2-9][0-9]*|C1[0-9]+',addr) or not cid:continue
            n=int(addr[1:]);last=max(last,n);tid=cells.get('B'+str(n))
            result[slot].setdefault(tid,[]).append({'row':n,'criterion_id':cid,'dimension':cells['D'+str(n)]})
        ends[slot]=last
    return result,ends


def apply_workbook(base,destination,entries,states,decisions,*,applied_date):
    """Patch only existing main N and adjudication surfaces; fresh destination."""
    base,destination=Path(base),Path(destination)
    if destination.exists():raise FileExistsError('Preserve existing adjudicated workbook')
    c.validate_main_layout(base);c.validate_cell_storage(base)
    data=master_native.parts(base);sheets=rubric.workbook_source(base)
    loc,ends=locations(sheets);main_part=master_native.sheet_parts(data)['Aufgaben & Antworten']
    rows=c._rows(data[main_part]);mainloc={};formulas={}
    for row in rows:
        n=int(row.get('r'))
        if n==1:c._cell(row,'N','Finale Bewertung');continue
        tid=sheets['Aufgaben & Antworten']['cells'].get('B'+str(n))
        if not tid:continue
        if sheets['Aufgaben & Antworten']['cells'].get('N'+str(n),''):raise ValueError('Existing confirmed classification must be preserved')
        mainloc[tid]=n
        specific={slot:values.get(tid,[]) for slot,values in loc.items()}
        formula=final_formula(n,states[tid],specific,ends);formulas[tid]=formula
        c._cell(row,'N',formula=formula,cached=decisions[tid]['final_explanation_classification'] or '')
    if set(mainloc)!={e['task']['id'] for e in entries}:raise ValueError('Adjudication task coverage differs')
    data[main_part]=c.human_xml._replace_rows(data[main_part],rows,'U')
    adjpart=master_native.sheet_parts(data)['Adjudikation'];old=c._rows(data[adjpart]);adj=[deepcopy(old[0])]
    existing=sheets['Adjudikation']['cells']
    for addr in existing:
        if re.fullmatch(r'[JKLM][0-9]+',addr) and addr[1:]!='1' and existing.get(addr,''):raise ValueError('Existing adjudication decisions/notes cannot be overwritten')
    for entry in sorted(entries,key=lambda e:mainloc[e['task']['id']]):
        tid=entry['task']['id'];record=c.response_record(entry);a,b,h=(record['reviews'][s] for s in ('judge_a','judge_b','human'));d=decisions[tid]
        oldrow=next((addr[1:] for addr,value in existing.items() if re.fullmatch(r'B[0-9]+',addr) and value==tid),None)
        if oldrow:
            values=[existing.get(c.column(n)+oldrow,'') for n in range(1,20)]
        else:
            values=[entry['model'],tid,entry['task']['task_type'],'',a['label'],b['label'],h['label'],record['human_reviewer'],
                    '','','','','','ja' if record['validation_10_percent_member'] else 'nein','ja' if record['targeted_human_member'] else 'nein',
                    'pending','pending','',str(sum(s['additional_errors'] for s in (a,b,h)))]
        values[8:13]=[d['adjudication_source'],None,'Rule '+d['rule']+': '+d['reason'],'Automated policy v'+VERSION,applied_date]
        n=len(adj)+1;row=c.human_xml._row(values,n,old[min(1,len(old)-1)])
        c._cell(row,'J',formula="'Aufgaben & Antworten'!N"+str(mainloc[tid]),cached=d['final_explanation_classification'] or '')
        adj.append(row)
    raw=c.human_xml._replace_rows(data[adjpart],adj,'S')
    # Preserve the existing J validation, extending only its populated row bound.
    raw=re.sub(rb'J2:J[0-9]+',('J2:J'+str(len(adj))).encode(),raw)
    data[adjpart]=c._navigation(raw,'S',len(adj))
    overview=master_native.sheet_parts(data)['Übersicht']
    # The original final-N overview formulas already cover all four labels.
    # Clear stale caches rather than compute study metrics during implementation.
    data[overview]=re.sub(rb'(<c\b[^>]*>\s*<f\b.*?</f>)\s*<v>.*?</v>',rb'\1',data[overview],flags=re.S)
    data['xl/workbook.xml']=re.sub(rb'<calcPr\b[^>]*/>',b'<calcPr calcMode="auto" fullCalcOnLoad="1" forceFullCalc="1"/>',data['xl/workbook.xml'])
    data.pop('xl/calcChain.xml',None)
    data['xl/_rels/workbook.xml.rels']=re.sub(rb'<Relationship\b[^>]*Type="[^"]*/calcChain"[^>]*/>',b'',data['xl/_rels/workbook.xml.rels'])
    data['[Content_Types].xml']=re.sub(rb'<Override\b[^>]*PartName="/xl/calcChain.xml"[^>]*/>',b'',data['[Content_Types].xml'])
    with destination.open('xb') as f,ZipFile(f,'w',ZIP_DEFLATED) as z:
        for name,raw in data.items():z.writestr(name,raw)
    return verify_workbook(destination,base,entries,states,decisions)


def verify_workbook(path,base,entries,states,decisions):
    xml=c.ooxml.validate_package_xml(path);physical=c.validate_cell_storage(path);layout=c.validate_main_layout(path,final=True)
    old,new=master_native.parts(base),master_native.parts(path)
    a,b=rubric.workbook_source(base),rubric.workbook_source(path)
    if tuple(a)!=tuple(b):raise ValueError('Adjudication changed worksheet structure')
    named=master_native.sheet_parts(old);allowed={named[n] for n in ('Aufgaben & Antworten','Adjudikation','Übersicht')}
    allowed|={'xl/workbook.xml','xl/_rels/workbook.xml.rels','[Content_Types].xml','xl/calcChain.xml'}
    changed={n for n in old.keys()|new.keys() if old.get(n)!=new.get(n)}
    if changed-allowed:raise ValueError('Independent workbook parts changed: '+repr(sorted(changed-allowed)))
    for name in ('Kriterienbewertung A','Kriterienbewertung B',c.HUMAN_SHEET,'Prüfnotizen','Methodik','_Kriterien_Vorlage'):
        if old[named[name]]!=new[named[name]]:raise ValueError('Independent scientific worksheet changed')
    loc,ends=locations(b);seen=set()
    for addr,tid in b['Aufgaben & Antworten']['cells'].items():
        if not re.fullmatch(r'B[0-9]+',addr) or addr=='B1' or not tid:continue
        n=int(addr[1:]);seen.add(tid);expected=decisions[tid]['final_explanation_classification'] or ''
        if b['Aufgaben & Antworten']['cells'].get('N'+str(n),'')!=expected:raise ValueError('Final cache differs from independent policy result')
        formula=final_formula(n,states[tid],{s:v.get(tid,[]) for s,v in loc.items()},ends)
        if b['Aufgaben & Antworten']['formulas']['N'+str(n)]['text']!=formula:raise ValueError('Final formula differs from authorized policy')
    if seen!={e['task']['id'] for e in entries}:raise ValueError('Final workbook task coverage differs')
    for addr,value in a['Aufgaben & Antworten']['cells'].items():
        if re.fullmatch(r'N[0-9]+',addr):continue
        if b['Aufgaben & Antworten']['cells'].get(addr,'')!=value:raise ValueError('Independent main value changed: '+addr)
    for addr,f in a['Aufgaben & Antworten']['formulas'].items():
        if b['Aufgaben & Antworten']['formulas'].get(addr)!=f:raise ValueError('Independent main formula changed')
    adj=b['Adjudikation']['cells'];ids={v:addr[1:] for addr,v in adj.items() if re.fullmatch(r'B[0-9]+',addr) and addr!='B1'}
    if set(ids)!=seen:raise ValueError('Adjudication provenance coverage differs')
    for tid,n in ids.items():
        if adj.get('I'+n)!=decisions[tid]['adjudication_source'] or adj.get('J'+n,'')!=(decisions[tid]['final_explanation_classification'] or ''):raise ValueError('Adjudication source/final differs')
    return {'status':'pass','responses':len(seen),'final_classifications':sum(d['adjudicated'] for d in decisions.values()),
        'source_counts':dict(Counter(d['adjudication_source'] for d in decisions.values())),
        'all_independent_scientific_worksheets_byte_identical':True,'independent_main_values_and_formulas_exact':True,
        'final_caches_and_formulas_crosschecked':True,'adjudication_provenance_complete':True,
        'VBA_binary_unchanged':old['xl/vbaProject.bin']==new['xl/vbaProject.bin'],
        'main_layout':layout,'physical_storage':physical,'package_xml':xml,'native_final_acceptance':'pending',
        'overview_formulas':'unchanged; stale caches removed; no metrics calculated','sha256':rt.digest(path)}


def export_analysis(entries,states,decisions,destination,*,authority):
    destination=Path(destination)
    if destination.exists():raise FileExistsError('Preserve existing adjudicated exports')
    destination.mkdir(mode=0o700,parents=True)
    rows=[]
    for entry in entries:
        tid=entry['response_key'];baseline=c.response_record(entry)
        rows.append({**baseline,'pre_adjudication_response_sha256':rt.value_hash(baseline),
            'final_explanation_classification':decisions[tid]['final_explanation_classification'],
            'final_binary_classification':decisions[tid]['final_binary_classification'],
            'adjudication_status':('finalized_'+decisions[tid]['adjudication_source'] if decisions[tid]['adjudicated'] else 'awaiting_manual_adjudication' if entry['eligible'] else 'excluded_from_explanation_evaluation'),
            'adjudication':{'pre_adjudication_status':baseline['adjudication_status'],**deepcopy(decisions[tid]),'independent_aggregation_inputs':deepcopy(states[tid]),'authority':authority},
            'adjudicated':decisions[tid]['adjudicated']})
    rt.write_jsonl(destination/'responses.jsonl',rows)
    headers=['candidate_alias','candidate_model','task_id','task_type','eligible','judge_a','judge_b','human','final_explanation_classification','final_binary_classification','adjudication_source','rule','requires_manual_adjudication','validation_10_percent_member','targeted_human_member']
    with (destination/'responses.tsv').open('x',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,headers,delimiter='\t');w.writeheader()
        for r in rows:
            row={k:c._text(r.get(k)) for k in headers if k in r}
            row.update({s:c._text(r['reviews'][s]['label']) for s in ('judge_a','judge_b','human')})
            row.update({k:c._text(r['adjudication'][k]) for k in ('adjudication_source','rule','requires_manual_adjudication')});w.writerow(row)
    rt.write_json(destination/'manifest.json',{'policy_version':VERSION,'authority':authority,'responses':len(rows),
        'source_counts':dict(Counter(r['adjudication']['adjudication_source'] for r in rows)),
        'files_sha256':{p.name:rt.digest(p) for p in destination.iterdir() if p.is_file()},
        'independent_baseline_preserved':True,'scientific_metrics_calculated':False,
        'analysis_restriction':'Use original independent assessments for agreement and judge validation; consensus-derived final labels are not an independent human reference.'})
    return rows


def load_consolidated(root):
    """Revalidate frozen six-import closure and canonical human associations read-only."""
    root=Path(root)
    seal=rt.read_json(root/'results/reviews/consolidated/v1/dataset.v1.json')
    oldcode=root/'results/reports/review_consolidation_v1/native_recovery_v1/evidence/consolidation_before.py'
    for ref in seal['bindings']:
        if rt.digest(root/ref['path'])==ref['sha256']:continue
        if ref['path']=='llm_experiments/review_consolidation.py' and rt.digest(oldcode)==ref['sha256']:continue
        raise ValueError('Frozen consolidated source changed: '+ref['path'])
    context=human_review_v3.load_main(root/'results/reviews/rubric_v2_standalone_v1_1',
        [root/('results/reviews/imports/'+key) for key in ('ja_01','ja_02','ja_03','jb_01','jb_02','jb_03')],execution_index=root/'results/reports/main_exec_v2/execution.v2.json')
    analysis=root/'results/reviews/consolidated/v1/analysis'
    for filename,sha in rt.read_json(analysis/'manifest.json')['files_sha256'].items():
        if rt.digest(analysis/filename)!=sha:raise ValueError('Authoritative analysis export changed')
    entries=[]
    for alias,meta in context['manifest']['candidates'].items():
        responses={r['response_key']:r for r in rt.jsonl(analysis/'responses.jsonl') if r['candidate_alias']==alias}
        review_rows=[r for r in rt.jsonl(analysis/'reviews.jsonl') if r['candidate_alias']==alias]
        reviews={}
        for row in review_rows:reviews.setdefault(row['response_key'],{})[row['review_source']]=row
        human_records={r['association']['response_key']:r for r in rt.jsonl(root/'results/reviews/consolidated/v1/human_unblinded/human_assessments.jsonl')}
        private=root/'results/reviews/private/human';private_context=human_review._private(private);mapping=private_context[2]
        imported=root/'results/reviews/imports/human_01';provenance=rt.read_json(imported/'import_manifest.json')
        for filename,sha in provenance['files_sha256'].items():
            if rt.digest(imported/filename)!=sha:raise ValueError('Trusted human import changed')
        blinded={r['review_id']:r for r in rt.jsonl(imported/'human_reviews.jsonl')}
        eligibility={(r['candidate_alias'],r['task_id']):r for r in rt.jsonl(root/'results/reviews/rubric_v2_standalone_v1_1/private/response_eligibility.jsonl')}
        for run in meta['source_run_metadata']:
            folder=root/run['source_directory'];tasks=rt.read_json(folder/'selected_tasks.json')['tasks'];raw={r['task_id']:r for r in rt.jsonl(folder/'responses.jsonl')}
            for task in tasks:
                tid=task['id'];key=human_review._key(alias,tid);export=responses[key];stored=raw[tid]
                if rt.value_hash(stored)!=export['source']['response_sha256']:raise ValueError('Original response differs from authoritative export')
                source_reviews={s:r['review'] for s,r in reviews.get(key,{}).items()}
                if export['eligible']:
                    for slot in ('judge_a','judge_b'):
                        if source_reviews[slot]!=context['responses'][key]['judges'][slot]:raise ValueError('Canonical judge assessment mismatch')
                h=human_records.get(key)
                if h:
                    private_identity=mapping[h['review_id']]
                    if (private_identity['candidate_alias'],private_identity['original_task_id'])!=(alias,tid):raise ValueError('Human identity association differs')
                    expected=deepcopy(blinded[h['review_id']]['review']);expected['task_id']=tid
                    if expected!=source_reviews['human'] or expected!=h['review']:raise ValueError('Canonical human assessment mismatch')
                entry={'alias':alias,'model':meta['model'],'response_key':key,'task':task,'response':stored,'eligible':export['eligible'],
                    'eligibility':eligibility[(alias,tid)],'reviews':source_reviews,'human':h,'source':export['source'],
                    'review_sources':{s:r['source_provenance'] for s,r in reviews.get(key,{}).items()}}
                if c.response_record(entry)!=export:raise ValueError('Original response/aggregation/selection projection differs')
                entries.append(entry)
    if len(entries)!=420 or sum(e['eligible'] for e in entries)!=352:raise ValueError('Consolidated population differs')
    return context,entries

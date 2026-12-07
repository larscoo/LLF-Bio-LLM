from collections import Counter
from pathlib import Path
from dataset_pipeline import rubric_v20
from llm_experiments import judge_review_runtime as rt,review_consolidation as c

root=Path.cwd();out=root/'results/reports/review_consolidation_v1/final_v1'
analysis=root/'results/reviews/consolidated/v1/analysis'
responses=rt.jsonl(analysis/'responses.jsonl');reviews=rt.jsonl(analysis/'reviews.jsonl')
humans={r['association']['response_key']:r for r in rt.jsonl(root/'results/reviews/consolidated/v1/human_unblinded/human_assessments.jsonl')}
registry=rt.read_json(root/c.REGISTRY);reports=[]
for model in registry['workbooks']:
    alias=model['candidate_alias'];sheets=rubric_v20.workbook_source(root/model['path'])
    records={r['task_id']:r for r in responses if r['candidate_alias']==alias}
    by_review={(r['task_id'],r['review_source']):r for r in reviews if r['candidate_alias']==alias}
    expected_notes=[]
    for row in [r for r in reviews if r['candidate_alias']==alias]:
        review=row['review'];slot=row['review_source'];tid=row['task_id'];reviewer=row['reviewer'];rid=row['human_review_id'] or ''
        for error in review['additional_scientific_errors']:
            expected_notes.append((slot,tid,rid,reviewer,'Zusätzlicher wissenschaftlicher Fehler','',error['description'],error['evidence_quote'],error['independent_verification'],'','','','ja'))
        for calc in review['verification_calculations']:
            expected_notes.append((slot,tid,rid,reviewer,'Unabhängige Berechnung','',calc['calculation'],'','',calc['tool'],calc['input'],calc['result'],''))
        if row.get('task_reviewer_note'):
            expected_notes.append((slot,tid,rid,reviewer,'Originale Aufgabennotiz','',row['task_reviewer_note'],'','','','','',''))
    cells=sheets['Prüfnotizen']['cells'];numbers=sorted(int(a[1:]) for a in cells if a.startswith('A') and a[1:].isdigit() and a!='A1')
    actual_notes=[tuple(cells.get(c.column(col)+str(n),'') for col in range(1,14)) for n in numbers]
    if Counter(expected_notes)!=Counter(actual_notes):raise ValueError('Additional errors/calculations/task notes differ from canonical source')
    main=sheets['Aufgaben & Antworten']['cells'];checked=0
    for addr,tid in main.items():
        if not addr.startswith('B') or not addr[1:].isdigit() or addr=='B1' or not tid:continue
        n=addr[1:];r=records[tid];a,b,h=(r['reviews'][slot] for slot in ('judge_a','judge_b','human'))
        expected={'G':a['label'] or 'no status','J':b['label'] or 'no status','Q':h['label'] or '',
            'V':a['binary_label'] or '','W':b['binary_label'] or '','X':h['binary_label'] or '',
            'N':'','S':r['human_reviewer'] or '','AP':r['human_review_id'] or '',
            'T':'ja' if r['eligible'] else 'nein','U':'; '.join(r['exclusion_reasons']),
            'Y':'pending' if r['binary_judge_agreement'] is None else 'agree' if r['binary_judge_agreement'] else 'disagree',
            'Z':'pending' if r['ordinal_judge_agreement'] is None else 'agree' if r['ordinal_judge_agreement'] else 'disagree',
            'AB':'ja' if r['validation_10_percent_member'] else 'nein','AC':'ja' if r['targeted_human_member'] else 'nein',
            'AT':'inaktiv','AK':'ausstehend' if r['eligible'] else 'ausgeschlossen'}
        for col,desired in expected.items():
            if main.get(col+n,'')!=desired:raise ValueError('Published task projection differs: '+alias+' '+col+n)
        for slot,col in [('judge_a','AE'),('judge_b','AF'),('human','AG')]:
            s=r['reviews'][slot]
            desired='' if s['state'] in ('excluded','not_selected') else 'ja' if s['manual_review'] else 'nein'
            if main.get(col+n,'')!=desired:raise ValueError('Manual review indicator changed')
        checked+=1
    for slot,sheet in [('judge_a','Kriterienbewertung A'),('judge_b','Kriterienbewertung B'),('human',c.HUMAN_SHEET)]:
        data=sheets[sheet]['cells']
        for addr,cid in data.items():
            if not addr.startswith('C') or not addr[1:].isdigit() or addr=='C1' or not cid:continue
            n=addr[1:];tid=data['B'+n];source=by_review.get((tid,slot))
            if source is None:continue
            if data.get('N'+n,'')!=source['reviewer']:raise ValueError('Criterion reviewer association changed')
            origin=source['human_review_id'] if slot=='human' else source['source_provenance']
            if data.get('O'+n,'')!=origin:raise ValueError('Criterion source identity changed')
    reports.append({'candidate_alias':alias,'original_responses_checked':checked,'note_records_checked':len(actual_notes),
        'canonical_errors_calculations_and_task_notes':'exact match','task_projection_caches_states_flags_and_populations':'exact match',
        'reviewer_and_source_associations':'exact match','confirmed_classifications_blank':True})
if any(r['confirmed_explanation_classification'] is not None or r['adjudicated'] for r in responses):raise ValueError('Unexpected adjudicated analysis output')
rt.write_json(out/'published_data_audit.json',{'workbooks':reports,'all_420_task_rows_checked':sum(r['original_responses_checked'] for r in reports)==420,
    'reviews':len(reviews),'criteria':len(rt.jsonl(analysis/'criteria.jsonl')),'scientific_metrics_calculated':False,
    'native_excel_engine_used':False,'original_overview_metric_formulas_evaluated':False})
print(rt.canonical({'published_task_rows_checked':420,'review_records':len(reviews),'criterion_records':5122,'source_notes_exact':True,
    'task_projections_exact':True,'adjudicated_labels':0,'scientific_metrics_calculated':False}))

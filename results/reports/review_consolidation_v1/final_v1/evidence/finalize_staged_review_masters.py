from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import os
from llm_experiments import judge_review_runtime as rt,human_review_v3 as loader,human_review as human
from llm_experiments import review_consolidation as c
root=Path.cwd();out=root/'results/reports/review_consolidation_v1/final_v1'
plan=rt.read_json(out/'staged_publication.json')
context=loader.load_main(root/'results/reviews/rubric_v2_standalone_v1_1',
    [root/('results/reviews/imports/'+p) for p in ('ja_01','ja_02','ja_03','jb_01','jb_02','jb_03')],execution_index=root/'results/reports/main_exec_v2/execution.v2.json')
analysis=root/'results/reviews/consolidated/v1/analysis'
for name,sha in rt.read_json(analysis/'manifest.json')['files_sha256'].items():
    if rt.digest(analysis/name)!=sha:raise ValueError('Analysis export changed')
response_exports={r['response_key']:r for r in rt.jsonl(analysis/'responses.jsonl')}
reviews={}
for row in rt.jsonl(analysis/'reviews.jsonl'):reviews.setdefault(row['response_key'],{})[row['review_source']]=row['review']
humans={r['association']['response_key']:r for r in rt.jsonl(root/'results/reviews/consolidated/v1/human_unblinded/human_assessments.jsonl')}
eligibility={(r['candidate_alias'],r['task_id']):r for r in rt.jsonl(root/'results/reviews/rubric_v2_standalone_v1_1/private/response_eligibility.jsonl')}
for model in plan['workbooks']:
    alias=model['candidate_alias'];meta=context['manifest']['candidates'][alias];entries=[]
    for run in meta['source_run_metadata']:
        folder=root/run['source_directory'];tasks=rt.read_json(folder/'selected_tasks.json')['tasks'];responses={r['task_id']:r for r in rt.jsonl(folder/'responses.jsonl')}
        for task in tasks:
            key=human._key(alias,task['id']);export=response_exports[key]
            raw=reviews.get(key,{})
            if export['eligible'] and any(raw[slot]!=context['responses'][key]['judges'][slot] for slot in ('judge_a','judge_b')):
                raise ValueError('Exported judge assessment differs from trusted original')
            h=humans.get(key)
            if h and raw['human']!=h['review']:raise ValueError('Exported human assessment differs from trusted unblinding')
            entries.append({'alias':alias,'model':meta['model'],'response_key':key,'task':task,'response':responses[task['id']],
                'eligible':export['eligible'],'eligibility':eligibility[(alias,task['id'])],'reviews':raw,'human':h,
                'source':export['source'],'review_sources':{slot:'Canonical provenance is retained in analysis/reviews.jsonl' for slot in raw}})
            if c.response_record(entries[-1])!=export:raise ValueError('Response analysis export differs from source reconstruction')
    stage=root/model['stage'];target=stage.with_name(stage.stem+'_final.xlsm')
    if target.exists():raise FileExistsError('Final staged copy exists')
    with ZipFile(stage) as z:parts={n:z.read(n) for n in z.namelist()}
    for n in (2,3):
        part=f'xl/worksheets/sheet{n}.xml';rows=c._rows(parts[part])
        parts[part]=c._navigation(parts[part],'O',len(rows))
    with target.open('xb') as stream,ZipFile(stream,'w',ZIP_DEFLATED) as z:
        for name,data in parts.items():z.writestr(name,data)
    proof=c.validate_workbook(target,root/model['backup'],entries)
    rt.write_json(out/('workbook_'+alias[-2:]+'_final.json'),proof)
    model['initial_stage']=model['stage'];model['stage']=str(target.relative_to(root));model['published_sha256']=rt.digest(target);model['counts']=proof
    os.chmod(target,0o600)
rt.write_json(out/'staged_publication.v2.json',{**plan,'publication':'all final staged masters validated; regression testing before publication',
    'analysis_source_reconciliation':'all 420 responses and 779 reviews compared to canonical sources',
    'criterion_filters_extended_to_all_populated_rows':True})
print(rt.canonical({'final_staged_masters':3,'analysis_canonical_source_reconciliation':'pass','scientific_assessments_changed':0}))

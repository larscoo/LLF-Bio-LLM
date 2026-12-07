from collections import Counter
from pathlib import Path
from zipfile import ZipFile
import os, shutil
from llm_experiments import judge_review_runtime as rt,human_review_v3 as loader,human_review as human
from llm_experiments import review_consolidation as c,human_vba_scan

root=Path.cwd();out=root/'results/reports/review_consolidation_v1/final_v1'
destination=root/'results/reviews/consolidated/v1'
experiment=root/'results/reviews/rubric_v2_standalone_v1_1'
imports=[root/('results/reviews/imports/'+p) for p in ('ja_01','ja_02','ja_03','jb_01','jb_02','jb_03')]
context=loader.load_main(experiment,imports,execution_index=root/'results/reports/main_exec_v2/execution.v2.json')
manifest=context['manifest'];eligibility=rt.jsonl(experiment/'private/response_eligibility.jsonl')
eligibility={(r['candidate_alias'],r['task_id']):r for r in eligibility}
humans=rt.jsonl(destination/'human_unblinded/human_assessments.jsonl')
by_human={r['association']['response_key']:r for r in humans}
if len(by_human)!=75:raise ValueError('Human associations duplicated or missing')
judge_sources={p['package_id']:p['import_manifest_sha256'] for p in context['source_provenance']}
entries=[];models=[];reviewer_counts=Counter();reviewer_criteria=Counter()
stages=out/'staged';backups=out/'backups'
stages.mkdir(mode=0o700);backups.mkdir(mode=0o700)
for alias,meta in manifest['candidates'].items():
    originals=c.original_master(root,meta)
    code=alias[-2:];backup=backups/(code+'.xlsm')
    shutil.copyfile(originals,backup);os.chmod(backup,0o444)
    if rt.digest(backup)!=meta['master_workbook_sha256']:raise ValueError('Master backup mismatch')
    with ZipFile(originals) as z:modules=human_vba_scan.sources(z.read('xl/vbaProject.bin'))
    text='\n'.join(v.decode('cp1252') for v in modules.values())
    if 'Unprotect' in text or 'UserInterfaceOnly' in text or 'Workbook_Open' in text:
        raise ValueError('Unexpected VBA execution/protection dependency')
    rt.write_json(out/('vba_'+code+'.json'),{'module_source_sha256':{k:rt.value_hash(v.decode('cp1252')) for k,v in modules.items()},
        'sync_writes_only_original_A_B':True,'no_unprotect_or_ui_only_bypass':True,'no_workbook_open_event':True,
        'code_preserved':True,'regeneration_button_will_be_disarmed':True,'locked_assessment_sheets_block_regenerator_writes':True})
    source=[]
    for run in meta['source_run_metadata']:
        folder=root/run['source_directory'];tasks=rt.read_json(folder/'selected_tasks.json')['tasks']
        responses=rt.jsonl(folder/'responses.jsonl');mapped={r['task_id']:(line,r) for line,r in enumerate(responses,1)}
        if len(mapped)!=len(responses):raise ValueError('Source response duplicate')
        for task in tasks:
            tid=task['id'];line,response=mapped[tid];key=human._key(alias,tid);eligible=eligibility[(alias,tid)]['evaluation_eligible']
            judges=context['responses'][key]['judges'] if eligible else {}
            h=by_human.get(key)
            if h is not None:
                if not eligible or (h['association']['candidate_alias'],h['association']['original_task_id'])!=(alias,tid):raise ValueError('Human reassociation differs')
                original=h['association']['original_response_identifier']
                if original['response_sha256']!=rt.value_hash(response):raise ValueError('Human original-response hash mismatch')
                reviewer_counts[h['reviewer']]+=1;reviewer_criteria[h['reviewer']]+=len(h['review']['criterion_evaluations'])
            sources={slot:{'package_id':slot+'_'+alias,'import_manifest_sha256':judge_sources[slot+'_'+alias]} for slot in judges}
            if h is not None:sources['human']={'human_import_manifest_sha256':rt.digest(root/'results/reviews/imports/human_01/import_manifest.json'),'review_id':h['review_id']}
            entry={'alias':alias,'model':meta['model'],'response_key':key,'task':task,'response':response,'eligible':eligible,
                'eligibility':eligibility[(alias,tid)],'reviews':{**judges,**({'human':h['review']} if h else {})},
                'review_sources':{slot:rt.canonical(value) for slot,value in sources.items()},
                'source':{'run_id':run['run_id'],'source_file':str((folder/'responses.jsonl').relative_to(root)),
                    'source_sha256':rt.digest(folder/'responses.jsonl'),'response_line':line,'response_sha256':rt.value_hash(response)},'human':h}
            if eligible and (task['question']!=context['responses'][key]['candidate']['question'] or response.get('explanation')!=context['responses'][key]['candidate']['explanation']):
                raise ValueError('Frozen candidate input differs from original run')
            source.append(entry)
    if len(source)!=140 or len({e['task']['id'] for e in source})!=140:raise ValueError('Expected 140 original responses per master')
    stage=stages/(code+'.xlsm')
    proof=c.build_workbook(originals,stage,source)
    rt.write_json(out/('workbook_'+code+'.json'),proof)
    models.append({'candidate_alias':alias,'candidate_model':meta['model'],'path':meta['master_workbook'],
        'backup':str(backup.relative_to(root)),'stage':str(stage.relative_to(root)),
        'original_sha256':rt.digest(originals),'published_sha256':rt.digest(stage),'counts':proof['validation']})
    entries.extend(source)
if len(entries)!=420 or sum(e['eligible'] for e in entries)!=352:raise ValueError('Overall response reconciliation failed')
counts=c.export_analysis(entries,destination/'analysis')
if (counts['reviews'],counts['criterion_assessments'],counts['human_responses'],counts['validation_10_responses'])!=(779,5122,75,38):
    raise ValueError('Analysis export reconciliation differs')
rt.write_json(out/'staged_publication.json',{'workbooks':models,'all_three_validated':True,'analysis':counts,
    'human_reviewer_responses':dict(reviewer_counts),'human_reviewer_criteria':dict(reviewer_criteria),
    'scientific_metrics_calculated':False,'publication':'pending regression checks'})
for folder in (out,destination,root/'results/reviews/imports/human_01'):
    for p in folder.rglob('*'):
        if p.is_dir():os.chmod(p,0o700)
        elif not p.is_relative_to(backups) and p.name!='native_received.xlsm':os.chmod(p,0o600)
print(rt.canonical({'staged_masters':3,'responses':420,'eligible':352,'judge_reviews':704,'human_reviews':75,'criterion_assessments':5122,'published':False}))

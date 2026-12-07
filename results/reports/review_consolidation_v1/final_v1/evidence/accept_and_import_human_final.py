from pathlib import Path
from llm_experiments import judge_review_runtime as rt,human_review_v2 as loader
from llm_experiments import human_amendment as amended,human_review as human
root=Path.cwd();out=root/'results/reports/review_consolidation_v1/final_v1'
experiment=root/'results/reviews/rubric_v2_standalone_v1_1'
imports=[root/('results/reviews/imports/'+key) for key in ('ja_01','ja_02','ja_03','jb_01','jb_02','jb_03')]
context=loader.load_main(experiment,imports,execution_index=root/'results/reports/main_exec_v2/execution.v2.json')
responses=context['responses']
reviews=[r for response in responses.values() for r in response['judges'].values()]
criteria=sum(len(r['criterion_evaluations']) for r in reviews)
if (len(responses),len(reviews),criteria)!=(352,704,4580):raise ValueError('Judge population or criterion coverage mismatch')
rt.write_json(out/'judge_verification.json',{'trusted_assignments':6,'eligible_responses':352,'reviews':704,'criterion_assessments':4580,
    'population_identical_between_judges':all(set(r['judges'])=={'judge_a','judge_b'} for r in responses.values()),
    'canonical_assessments_revalidated':True,'execution_supplements_gate':'passed','new_judge_imports':0,
    'execution_provenance':context['source_provenance'],'independent_full_session_execution_observation':False})
private=root/'results/reviews/private/human'
source=root/'results/reports/review_consolidation_v1/amendment_v1/Human_Review_Corrected_Native.xlsm'
destination=root/'results/reviews/imports/human_01'
report=amended.import_workbook(private,source,destination,finalized=True)
rt.write_json(out/'human_import.json',{'report':report,'import_path':str(destination.relative_to(root)),
    'import_manifest_sha256':rt.digest(destination/'import_manifest.json'),'native_received_sha256':rt.digest(source),
    'exact_received_bytes_archived':rt.digest(destination/'submitted.xlsm')==rt.digest(source),'human_documentation_contract':'1.1'})
restored=root/'results/reviews/consolidated/v1/human_unblinded'
result=human.unblind(private,destination,restored,authorized=True)
if result['unblinded_reviews']!=75 or result['validation_population']!=38:
    raise ValueError('Unexpected human population after authorized association')
rt.write_json(out/'human_unblinding.json',{'result':result,'path':str(restored.relative_to(root)),
    'manifest_sha256':rt.digest(restored/'unblinding_manifest.json'),'controlled_unblinding_authorized':True,
    'adjudicated_ground_truth':False})
# Read-only duplicate rejection: the unchanged receipt set is checked before
# and after; no new destination or ledger entry may be created.
ledger=private/'import_history'
before={p.name:rt.digest(p) for p in ledger.iterdir()}
duplicate=out/'duplicate_must_not_exist'
try:amended.import_workbook(private,source,duplicate,finalized=True)
except ValueError as e:
    if 'Duplicate human assessment snapshot' not in str(e):raise
else:raise ValueError('Semantic duplicate import unexpectedly accepted')
if duplicate.exists() or before!={p.name:rt.digest(p) for p in ledger.iterdir()}:
    raise ValueError('Duplicate rejection mutated receipts')
rt.write_json(out/'duplicate_protection.json',{'duplicate_rejected':True,'existing_receipts_unchanged':True,'new_output_created':False})
print(rt.canonical({'judge_reviews':704,'judge_criteria':4580,'human_imported':75,'human_criteria':542,
    'validation_population':38,'controlled_unblinding':'passed','semantic_duplicate_rejection':'passed'}))

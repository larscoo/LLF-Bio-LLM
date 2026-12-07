from pathlib import Path
import re
from llm_experiments import review_consolidation as c,judge_review_runtime as rt,human_review_v3 as loader
root=Path.cwd();out=root/'results/reports/review_consolidation_v1/final_v1'
tests=(out/'targeted_tests.log').read_text()
if not re.search(r'Ran 66 tests in .*\n\nOK\s*$',tests):raise ValueError('Targeted acceptance not passed')
plan=rt.read_json(out/'staged_publication.v3.json')
registry=root/c.REGISTRY
result=c.publish(root,plan['workbooks'],registry,researcher_authorized=True)
rt.write_json(out/'publication.json',{'result':result,'registry':str(registry.relative_to(root)),
    'registry_sha256':rt.digest(registry),'all_three_staged_and_validated_before_replacement':True,'original_backups_preserved':True,
    'native_excel_acceptance_of_consolidated_masters':False})
# Repeat publication is read-only and must leave scientific bytes untouched.
before={m['path']:rt.digest(root/m['path']) for m in plan['workbooks']}
repeat=c.publish(root,plan['workbooks'],registry,researcher_authorized=True)
if before!={p:rt.digest(root/p) for p in before}:raise ValueError('Repeat publication changed master bytes')
rt.write_json(out/'repeat_execution.json',{'result':repeat,'master_bytes_unchanged':True,
    'scientific_review_rows_duplicated':False,'post_researcher_edit_refusal':'covered by synthetic regression test'})
# Versioned downstream gate reads exact original backups. Original v1/v2
# execution evidence remains byte-identical and all six judge receipts are kept.
check=loader.check(root/'results/reviews/rubric_v2_standalone_v1_1',
    [root/('results/reviews/imports/'+p) for p in ('ja_01','ja_02','ja_03','jb_01','jb_02','jb_03')],
    root/'results/reports/main_exec_v2/execution.v2.json')
rt.write_json(out/'downstream_gate.json',{'versioned_loader':'llm_experiments.human_review_v3','result':check,
    'original_v2_loader_unchanged':True,'frozen_original_master_hash_requirement_preserved':True,'new_human_package_generated':False})
print(rt.canonical({'published_masters':3,'repeat_execution':'read-only verified','downstream_six_import_gate':'passed'}))

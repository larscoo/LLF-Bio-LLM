from pathlib import Path
import os,shutil
from llm_experiments import judge_review_runtime as rt,review_consolidation as c
root=Path.cwd();out=root/'results/reports/freeze_v1';destination=root/'results/reviews/consolidated/freeze_v1'
if destination.exists():raise FileExistsError('Preserve existing freeze revision')
if rt.read_json(out/'reconciliation.json')['status']!='pass' or rt.read_json(out/'native_acceptance.json')['status']!='pass':raise ValueError('Final acceptance gate incomplete')
destination.mkdir(mode=0o700);(out/'previous').mkdir(mode=0o700)
expected=rt.read_json(root/'results/reviews/rubric_v2_standalone_v1_1/private/experiment_manifest.json')['candidates']
issued=rt.read_json(root/'results/reports/adjudication_v1/workbooks.v1.json')['workbooks'];old=rt.read_json(root/c.REGISTRY);oldmap={r['path']:r for r in old['workbooks']}
receipts={};records=[]
for rec in issued:
 alias=rec['candidate_alias'];path=rec['intended_authoritative_path']
 if expected[alias]['master_workbook']!=path or not (root/path).resolve().is_relative_to(root):raise ValueError('Intended authoritative path differs from issued assignment')
 frozen=c.original_master(root,expected[alias]);expected_sha=expected[alias]['master_workbook_sha256']
 if rt.digest(frozen)!=expected_sha:raise ValueError('Original frozen master no longer authenticates')
 previous=rt.digest(root/path)
 if previous!=oldmap[path]['published_sha256']:raise ValueError('Unexpected intervening researcher edit; preserved')
 backup=out/'previous'/f'{alias[-2:]}.xlsm';shutil.copyfile(root/path,backup);os.chmod(backup,0o444)
 receipt=out/f'native_{alias[-2:]}.json';proof=rt.read_json(receipt);saved=root/rec['expected_native_saved_copy'];stage=out/'evidence'/f'{alias}.xlsm'
 if rt.digest(saved)!=proof['saved_sha256'] or rt.digest(stage)!=proof['saved_sha256']:raise ValueError('Actual accepted native bytes changed after validation')
 records.append({'path':path,'backup':str(backup.relative_to(root)),'stage':str(stage.relative_to(root)),
  'original_sha256':previous,'published_sha256':rt.digest(stage),'candidate_alias':alias})
 receipts[path]={'path':str(receipt.relative_to(root)),'sha256':rt.digest(receipt)}
options={'researcher_authorized':True,'native_receipts':receipts,'previous_registry':{'path':c.REGISTRY,'sha256':rt.digest(root/c.REGISTRY)},
 'authority':{'path':str((out/'evidence/request.txt').relative_to(root)),'sha256':rt.digest(out/'evidence/request.txt')}}
result=c.publish(root,records,destination/'workbooks.v1.json',**options)
for rec in records:
 if rt.digest(root/rec['path'])!=rec['published_sha256']:raise ValueError('Published bytes differ from accepted native source')
 if rt.digest(c.original_master(root,expected[rec['candidate_alias']]))!=expected[rec['candidate_alias']]['master_workbook_sha256']:raise ValueError('Original source provenance broken after publication')
# Read-only repeat verifies exact published bytes, backups and receipt lineage.
repeat=c.publish(root,records,destination/'workbooks.v1.json',**options)
rt.write_json(out/'publication.json',{'status':'pass','publication':result,'repeat':repeat,'actual_authoritative_paths_verified':True,
 'all_published_bytes_equal_accepted_native_files':True,'frozen_original_sources_resolve_through_preserved_registry_chain':True,
 'previous_registry_unchanged':rt.digest(root/c.REGISTRY)==options['previous_registry']['sha256'],'workbooks':records})
print('Published all three accepted native workbooks byte-for-byte; prior versions preserved; repeat publication is read-only.')

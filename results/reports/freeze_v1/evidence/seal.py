from pathlib import Path
from collections import Counter
import json,os,re,sys,shutil
from llm_experiments import judge_review_runtime as rt,review_consolidation as c
root=Path.cwd();out=root/'results/reports/freeze_v1';frozen=root/'results/reviews/consolidated/freeze_v1'
if (frozen/'dataset.v1.json').exists():raise FileExistsError('Final baseline already sealed; preserve it')
assert (out/'full_tests.log').read_text().rstrip().endswith('OK') and 'Ran 409 tests' in (out/'full_tests.log').read_text()
before=json.loads(Path('/tmp/freeze_before.json').read_text());pub=rt.read_json(out/'publication.json')['workbooks']
allowed={'llm_experiments/review_consolidation.py','docs/review_adjudication.md','docs/review_consolidation.md','results/reports/adjudication_v1/REPORT.md',*[r['path'] for r in pub]}
changed=[];missing=[]
for path,sha in before.items():
 p=root/path
 if not p.is_file():missing.append(path)
 elif rt.digest(p)!=sha:changed.append(path)
if missing or set(changed)!=allowed:raise ValueError('Unexpected original artifact change: '+repr({'changed':changed,'missing':missing}))
archives={'llm_experiments/review_consolidation.py':'consolidation_before.py','docs/review_adjudication.md':'adjudication_doc_before.md','docs/review_consolidation.md':'consolidation_doc_before.md','results/reports/adjudication_v1/REPORT.md':'adjudication_report_before.md'}
for path,name in archives.items():
 if rt.digest(out/'evidence'/name)!=before[path]:raise ValueError('Pre-change code/document archive mismatch')
rt.write_json(out/'preservation.json',{'preexisting_files_checked':len(before),'missing_preexisting_files':missing,'authorized_existing_paths_changed':changed,'unexpected_changes':[],
 'all_independent_ratings_eligibility_scientific_exports_private_mappings_receipts_and_ledgers_unchanged':True,
 'all_previous_master_versions_preserved_byte_for_byte':True,'accepted_native_submissions_unchanged':True,'pre_update_code_and_documents_preserved':archives,
 'authority':'evidence/request.txt','no_import_unblinding_analysis_or_new_inference':True})
rt.write_json(out/'preserved.v1.json',{'preexisting_files_sha256':before,'authorized_changes':{p:{'before_sha256':before[p],'after_sha256':rt.digest(root/p)} for p in changed}})
shutil.copyfile('/tmp/seal_experiment_freeze.py',out/'evidence/seal.py')
# Check every newly created path, including the final artifacts about to be sealed.
new=[p for folder in ('results','llm_experiments','dataset_pipeline','docs','tests') for p in (root/folder).rglob('*') if p.is_file() and '__pycache__' not in str(p) and not p.name.startswith('~$') and str(p.relative_to(root)) not in before]
new+=[frozen/'dataset.v1.json',frozen/'dataset.v1.sha256',out/'artifact_manifest.json',out/'paths.json']
reserved=re.compile(r'^(CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])(?:\.|$)',re.I)
for p in new:
 rel=p.relative_to(root)
 if any(re.search(r'[<>:"/\\|?*\x00-\x1f]',v) or v.endswith((' ','.')) or reserved.match(v) for v in rel.parts):raise ValueError('Windows-incompatible name: '+str(rel))
 if len(str(rel))>150 or len(str(p))+1>=260:raise ValueError('New path too long: '+str(rel))
if len({str(p.relative_to(root)).casefold() for p in new})!=len(new):raise ValueError('New case-only path collision')
rt.write_json(out/'paths.json',{'new_paths_checked':len(new),'windows_filenames':'pass','case_collisions':0,'maximum_repository_relative_characters':max(len(str(p.relative_to(root))) for p in new),'maximum_current_checkout_characters_including_null':max(len(str(p))+1 for p in new),'longer_windows_checkout_roots':'must be checked separately'})
bindings={};resolutions=[]
def add(path,role,expected=None):
 path=Path(path);path=path if path.is_absolute() else root/path
 if not path.resolve().is_relative_to(root) or not path.is_file():raise ValueError('Missing/unsafe freeze reference: '+str(path))
 rel=str(path.relative_to(root));sha=rt.digest(path)
 if expected is not None and expected!=sha:raise ValueError('Frozen source hash mismatch: '+rel)
 item=bindings.setdefault(rel,{'path':rel,'sha256':sha,'roles':[]})
 if item['sha256']!=sha:raise ValueError('Source changed while sealing')
 if role not in item['roles']:item['roles'].append(role)
 return item

def manifest(path,role):
 path=Path(path);path=path if path.is_absolute() else root/path;add(path,role);doc=rt.read_json(path)
 for name,sha in doc.get('files_sha256',{}).items():add(path.parent/name,role,sha)
 return doc

legacy=root/'results/reviews/consolidated/v1/dataset.v1.json';add(legacy,'immutable_pre_adjudication_baseline_manifest')
legacydoc=rt.read_json(legacy);prior_by_path={r['path']:r for r in pub}
for ref in legacydoc['bindings']:
 path=ref['path'];expected=ref['sha256']
 if rt.digest(root/path)==expected:add(path,'pre_adjudication_scientific_authority',expected);continue
 if path in prior_by_path:archive=prior_by_path[path]['backup'];reason='Exact historical master before final native publication'
 elif path=='llm_experiments/review_consolidation.py':archive='results/reports/review_consolidation_v1/native_recovery_v1/evidence/consolidation_before.py';reason='Exact implementation originally bound by immutable pre-adjudication seal'
 else:raise ValueError('Unexpected historical scientific binding changed: '+path)
 add(archive,'historical_scientific_binding_preserved',expected)
 resolutions.append({'historical_manifest':str(legacy.relative_to(root)),'historical_path':path,'historical_sha256':expected,'preserved_path':archive,'reason':reason})
# Preserve the earlier technical seal, explicitly resolving only approved active-path changes.
previous=root/'results/reports/adjudication_v1/artifact_manifest.json';add(previous,'historical_adjudication_acceptance_seal');d=rt.read_json(previous)
for name,sha in d['files_sha256'].items():
 path=previous.parent/name
 if rt.digest(path)==sha:add(path,'historical_adjudication_acceptance_evidence',sha)
 elif str(path.relative_to(root)) in archives:
  archive=out/'evidence'/archives[str(path.relative_to(root))];add(archive,'historical_technical_binding_preserved',sha)
  resolutions.append({'historical_manifest':str(previous.relative_to(root)),'historical_path':str(path.relative_to(root)),'historical_sha256':sha,'preserved_path':str(archive.relative_to(root)),'reason':'Exact historical report; current-status update separately bound'})
 else:raise ValueError('Unexpected historical technical evidence change: '+str(path))
for path,sha in d['code_and_documentation_sha256'].items():
 if rt.digest(root/path)==sha:add(path,'historical_implementation_or_documentation',sha)
 elif path in archives:
  archive=out/'evidence'/archives[path];add(archive,'historical_technical_binding_preserved',sha)
  resolutions.append({'historical_manifest':str(previous.relative_to(root)),'historical_path':path,'historical_sha256':sha,'preserved_path':str(archive.relative_to(root)),'reason':'Exact pre-freeze code/document; authorized publication-lineage or current-status update'})
 else:raise ValueError('Unexpected historical implementation changed: '+path)
# Separate scientific export authorities; do not duplicate the data themselves.
manifest('results/reviews/consolidated/v1/analysis/manifest.json','independent_pre_adjudication_exports')
manifest('results/reviews/consolidated/adjudicated_v2/manifest.json','authoritative_adjudicated_exports')
add('results/reviews/consolidated/adjudicated_v2/provenance.v1.json','adjudicated_export_provenance')
# Reference every trusted import artifact and raw-output byte, with existing manifests.
for slot in ('ja_01','ja_02','ja_03','jb_01','jb_02','jb_03'):
 directory=root/'results/reviews/imports'/slot;doc=manifest(directory/'import_manifest.json','trusted_independent_judge_import')
 add(directory/'validated_reviews.jsonl','trusted_independent_judge_reviews',doc['validated_reviews_sha256'])
 for name,sha in doc['raw_output_files_sha256'].items():add(directory/'raw_returned_outputs'/name,'original_judge_output',sha)
 for path in directory.rglob('*'):
  if path.is_file() and '__pycache__' not in str(path):add(path,'trusted_judge_import_artifact')
manifest('results/reviews/imports/human_01/import_manifest.json','trusted_independent_human_import_contract_v1_1')
for path in (root/'results/reviews/imports/human_01').rglob('*'):
 if path.is_file() and '__pycache__' not in str(path):add(path,'trusted_independent_human_import_artifact')
for path in (root/'results/reviews/consolidated/v1/human_unblinded').iterdir():
 if path.is_file():add(path,'existing_controlled_reassociation')
# Frozen distribution authority, eligibility, selection, references and receipt ledger.
experiment=root/'results/reviews/rubric_v2_standalone_v1_1';exp=rt.read_json(experiment/'private/experiment_manifest.json')
for path in (experiment/'private').iterdir():
 if path.is_file() and path.suffix in ('.json','.jsonl'):add(path,'frozen_assignment_eligibility_sampling_or_reference_authority')
for path in (experiment/'import_history').rglob('*'):
 if path.is_file():add(path,'original_trusted_judge_import_receipt')
for alias,meta in exp['candidates'].items():
 for name,sha in meta['source_sha256'].items():add(name,'original_candidate_source',sha)
 for run in meta['source_run_metadata']:
  for name in ('selected_tasks.json','responses.jsonl'):add(root/run['source_directory']/name,'original_candidate_task_or_response_records')
 for record in pub:
  if record['candidate_alias']==alias:
   add(record['path'],'final_authoritative_native_master',record['published_sha256']);add(record['backup'],'pre_publication_master',record['original_sha256']);add(record['stage'],'accepted_native_master_archive',record['published_sha256'])
   submitted=next(r for r in rt.read_json(root/'results/reports/adjudication_v1/workbooks.v1.json')['workbooks'] if r['candidate_alias']==alias)['expected_native_saved_copy'];add(submitted,'actual_researcher_native_submission',record['published_sha256'])
manifest('results/reviews/private/human/human_review_manifest.json','approved_human_selection_assignments_and_private_mapping')
for path in (root/'results/reviews/private/human').rglob('*'):
 if path.is_file() and '__pycache__' not in str(path):add(path,'human_contract_selection_mapping_or_existing_receipt')
for path in (root/'results/reports/review_consolidation_v1/corrections_v1').iterdir():
 if path.is_file() and path.suffix in ('.json','.md','.txt'):add(path,'authorized_nine_applicability_corrections_and_acceptance')
for path in (root/'results/reports/review_consolidation_v1/amendment_v1').iterdir():
 if path.is_file() and path.suffix in ('.json','.md','.txt'):add(path,'human_contract_amendment_and_authorization_evidence')
add('docs/Review_Template_Rubric_v2_0_Macro.xlsm','frozen_authoritative_rubric_template')
add('dataset_pipeline/rubrics.v2.0.json','frozen_rubric_catalog')
add('llm_experiments/prompts/Scientific Evaluation Prompt — Rubric v2.txt','frozen_scientific_instructions')
add('results/reports/adjudication_v1/evidence/request.txt','authorized_response_level_adjudication_policy')
add('results/reports/adjudication_v1/REPORT.md','updated_adjudication_report')
for prefix in ('llm_experiments','dataset_pipeline','tests'):
 for path in (root/prefix).rglob('*'):
  if path.is_file() and '__pycache__' not in str(path) and path.suffix in ('.py','.json','.mjs','.txt'):add(path,'frozen_implementation_or_regression_specification')
for name in ('docs/review_adjudication.md','docs/review_consolidation.md','docs/human_review.md','AGENTS.md'):add(name,'current_technical_or_methodological_documentation')
for base in ('results/reports/main_accept_v1','results/reports/main_exec_v2'):
 for name in ('REPORT.md','execution.v1.json','execution.v2.json'):
  path=root/base/name
  if path.is_file():add(path,'existing_consolidated_judge_acceptance_or_execution_evidence')
for path in (root/'results/reviews/recovery').glob('*/REPORT.md'):add(path,'existing_individual_judge_technical_acceptance')
add(frozen/'workbooks.v1.json','final_publication_registry')
for path in out.rglob('*'):
 if path.is_file():add(path,'final_native_acceptance_publication_freeze_evidence')
import openpyxl
rt.write_json(frozen/'dataset.v1.json',{'dataset_version':'1.0','baseline_kind':'final_experimental_freeze','date':'2026-12-07',
 'status':'EXPERIMENTAL DATA FREEZE COMPLETE — READY FOR SCIENTIFIC ANALYSIS',
 'counts':{'original_responses':420,'eligible':352,'excluded':68,'independent_judge_reviews':704,'judge_criterion_assessments':4580,'independent_human_reviews':75,'human_criterion_assessments':542,'authorized_applicability_corrections':9,'final_classifications':352,'human_derived':75,'judge_consensus_derived':277,'unresolved':0},
 'bindings':[bindings[p] for p in sorted(bindings)],'historical_binding_resolutions':resolutions,
 'independent_pre_adjudication_baseline':'results/reviews/consolidated/v1/dataset.v1.json','independent_export_authority':'results/reviews/consolidated/v1/analysis/manifest.json','adjudicated_export_authority':'results/reviews/consolidated/adjudicated_v2/manifest.json',
 'final_publication_registry':c.FINAL_REGISTRY,'researcher_native_acceptance_confirmed':True,'native_sessions_independently_observed':False,'actual_saved_copy_integrity_independently_verified':True,
 'adjudication_policy_authorization_timing':'after independent assessments and before scientific performance analysis',
 'analysis_authorization':'Await researcher-approved statistical analysis plan; no scientific analysis initiated',
 'scientific_metrics_computed':False,'human_import_or_unblinding_repeated':False,
 'limitations':['Unknown extent of previously disclosed LLM assistance in individual human assessments','Judge-consensus final labels are not an independent human reference','Representative 10% validation population and targeted human selection must remain separate','Execution evidence retains its original researcher-confirmed/screenshot/independent-verification distinctions'],
 'immutability':'Versioned checksum-bound references, read-only manifest and published native files; detectable mutation, not hardware WORM. Changes require a new baseline.',
 'technical_validation_runtime':{'python':sys.version.split()[0],'openpyxl':openpyxl.__version__,'native_excel_version':None,'native_excel_version_note':'not supplied; no version inferred'}})
sha=rt.digest(frozen/'dataset.v1.json');(frozen/'dataset.v1.sha256').write_text(sha+'  dataset.v1.json\n')
# Recheck all final bindings via the existing read-only manifest verifier.
proof=c.verify_publication(root)
if proof['provenance_bindings']!='pass':raise ValueError('Final manifest was not verified')
# Keep a detached final seal outside its own closure to avoid circular hashes.
rt.write_json(out/'artifact_manifest.json',{'date':'2026-12-07','status':'EXPERIMENTAL DATA FREEZE COMPLETE — READY FOR SCIENTIFIC ANALYSIS',
 'baseline_manifest':{'path':str((frozen/'dataset.v1.json').relative_to(root)),'sha256':sha},
 'detached_checksum':{'path':str((frozen/'dataset.v1.sha256').relative_to(root)),'sha256':rt.digest(frozen/'dataset.v1.sha256')},
 'final_publication_verification':proof,'files_sha256':{str(p.relative_to(out)):rt.digest(p) for p in out.rglob('*') if p.is_file()},
 'baseline_bindings':len(bindings),'historical_bindings_preserved_via_explicit_resolution':len(resolutions),'no_scientific_analysis_started':True})
for path in (frozen/'dataset.v1.json',frozen/'dataset.v1.sha256',frozen/'workbooks.v1.json',out/'artifact_manifest.json',*[root/r['path'] for r in pub]):os.chmod(path,0o444)
print(rt.canonical({'status':'EXPERIMENTAL DATA FREEZE COMPLETE — READY FOR SCIENTIFIC ANALYSIS','baseline_bindings':len(bindings),'historical_resolutions':len(resolutions),'baseline_manifest_sha256':sha,'unexpected_original_changes':0,'scientific_analysis_started':False}))

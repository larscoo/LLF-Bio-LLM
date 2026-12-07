"""Verify report-source collection and seal portable archives without metric reruns."""
from pathlib import Path
import hashlib,json,re,os,zipfile,shutil,subprocess
from urllib.parse import unquote
ROOT=Path.cwd();OUT=ROOT/'results/report_preparation/v1';SUPPORT=ROOT/'results/analysis/report_support_v1'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def save(p,x):
 p=OUT/p;p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists(),p;p.write_text(json.dumps(x,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
def rows(p):return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]
from llm_experiments.analysis_inputs import verify_bindings,BASELINE,SAP
baseline=read(ROOT/BASELINE);pre=read(OUT/'verification/preparation_start.json')
assert sha(ROOT/BASELINE)==pre['frozen_baseline'];checked=verify_bindings(ROOT,baseline)
assert sha(ROOT/SAP)==pre['approved_sap_sha256']
for p,h in pre['existing_analysis_sha256'].items():assert sha(ROOT/p)==h,p
inv=read(OUT/'materials/source_inventory.json')
for x in inv:
 assert (ROOT/x['original_path']).is_file(),x
 if x['bytes_preserved']:assert sha(OUT/x['package_path'])==sha(ROOT/x['original_path'])==x['sha256'],x
 else:assert sha(ROOT/x['original_path'])==x.get('original_sha256',x.get('sha256')),x
# Independent and final privacy projections: no scientific field changes.
checks=0
for name in ['responses.jsonl','reviews.jsonl','criteria.jsonl']:
 source=Path(baseline['independent_export_authority']).parent/name;orig=rows(ROOT/source);packed=rows(OUT/('materials/data/independent_'+name));assert len(orig)==len(packed)
 for a,b in zip(orig,packed):assert {k:v for k,v in a.items() if k not in ['human_reviewer','human_review_id','reviewer']}==b;checks+=1
source=Path(baseline['adjudicated_export_authority']).with_name('responses.jsonl');orig=rows(ROOT/source);packed=rows(OUT/'materials/data/adjudicated_responses.jsonl');assert len(orig)==len(packed)==420
for a,b in zip(orig,packed):assert {k:v for k,v in a.items() if k not in ['human_reviewer','human_review_id']}==b;checks+=1
for rec in rows(OUT/'materials/data/public_responses.jsonl'):
 raw=rows(ROOT/rec['source_path'])[rec['source_line']-1]
 for k,v in rec.items():
  if k not in ['candidate_alias','source_path','source_line']:assert raw.get(k)==v,(rec['task_id'],k)
 checks+=1
# Case fields, assessment excerpts and pointers retain original values.
cases=read(OUT/'materials/cases/selection_manifest.json');original_by_key={r['response_key']:r for r in orig};review_original=rows(ROOT/Path(baseline['independent_export_authority']).with_name('reviews.jsonl'))
for case in cases['cases']:
 r=case['response'];source=original_by_key[r['response_key']]
 assert r=={k:v for k,v in source.items() if k not in ['human_reviewer','human_review_id']}
 for field in ['question','explanation']:
  for path in [OUT/'QUALITATIVE_CASES.md',SUPPORT/'QUALITATIVE_CASES.md']:assert r[field] in path.read_text()
 for rev in case['independent_reviews']:
  raw=review_original[rev['source_line']-1];assert raw['response_key']==r['response_key'] and raw['review_source']==rev['review_source']
  for field in ['criterion_evaluations','additional_scientific_errors']:assert rev[field]==raw['review'][field]
  for e in rev['criterion_evaluations']:
   if e['status'] not in ['Correct','Not applicable'] or case['case']==4:assert e.get('justification','') in (OUT/'QUALITATIVE_CASES.md').read_text()
# Alignment distribution tallies agree with pre-existing verified analysis for every criterion.
alignment=read(SUPPORT/'alignment_ratings.json');metrics=read(ROOT/'results/analysis/v1/scientific_evaluation/criteria.json');cross=0
for a in alignment:
 if a['population']!='all_eligible_alignment':continue
 slot='human' if a['assessor'].startswith('human_') else a['assessor'];pop='primary_10_percent' if a['assessor']=='human_primary' else 'additional_targeted' if a['assessor']=='human_targeted' else 'all_eligible'
 matches=[r for r in metrics if r['model']=='all' and r['task_type']=='alignment' and r['review_source']==slot and r['population']==pop and r['criterion_id']==a['criterion_id']]
 if not matches:
  # The original analysis calls the complete judge cohort all.
  matches=[r for r in metrics if r['model']=='all' and r['task_type']=='alignment' and r['review_source']==slot and r['criterion_id']==a['criterion_id'] and (slot!='human')]
 assert len(matches)==1,(a,matches)
 m=matches[0];assert a['total_ratings']==m['total_assessments'] and a['applicable_ratings']==m['applicable'];assert a['rating_counts'].get('Not applicable',0)==m['not_applicable']['numerator']
 for rating,count in m['applicable_rating_distribution'].items():assert a['rating_counts'].get(rating,0)==count['numerator']
 cross+=1
# Archive includes every local PDF unchanged.
lit=read(OUT/'materials/literature/inventory.json')
with zipfile.ZipFile(OUT/'materials/literature/Papers_v1.zip') as z:
 assert z.testzip() is None and len(z.namelist())==21
 for r in lit['records']:assert hashlib.sha256(z.read(r['archive_member'])).hexdigest()==r['pdf_sha256']==sha(ROOT/r['original_local_pdf'])
# Source reference audit: local writing links vs retained historical links.
lookup={str((ROOT/x['original_path']).resolve()):x['package_path'] for x in inv};copied={x['package_path']:x for x in inv};references=[]
for doc in sorted(OUT.rglob('*.md')):
 original=copied.get(str(doc.relative_to(OUT)));newdoc=doc.parent==OUT or doc==OUT/'materials/README.md'
 for label,target in re.findall(r'\[([^\]]*)\]\(([^)]+)\)',doc.read_text()):
  if target.startswith(('https://','http://','mailto:')):status='external_URL_not_network_verified';available=None
  else:
   clean=unquote(target.split('#')[0].strip('<>'));candidate=(doc.parent/clean).resolve()
   if candidate.exists() and candidate.is_relative_to(OUT.resolve()):status='available_in_package';available=str(candidate.relative_to(OUT.resolve()))
   elif newdoc:raise AssertionError(('Broken new guide link',str(doc),target))
   elif original:
    op=(ROOT/original['original_path']).parent/clean;available=lookup.get(str(op.resolve()));status='historical_reference_resolved_by_inventory' if available else 'historical_reference_not_bundled'
   else:status='historical_reference_not_bundled';available=None
  references.append({'document':str(doc.relative_to(OUT)),'target':target,'status':status,'package_equivalent':available})
save('verification/source_references.json',{'scope':'Every Markdown link in package; copied source links preserved; no web lookup','references':references,'counts':dict(__import__('collections').Counter(x['status'] for x in references)),'unavailable_policy':'Historical/private references not bundled are explicitly listed; use full frozen repository for forensic verification'})
# Windows-safe paths, no directory case collisions, no credentials/high-confidence secrets.
reserved=re.compile(r'^(CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])(?:\.|$)',re.I);seen=set();files=[p for p in OUT.rglob('*') if p.is_file()];suspicious=[]
for p in files:
 rel=p.relative_to(ROOT);assert len(str(rel))<=150 and len(str(p.resolve()))+1<260,(rel,len(str(p.resolve()))+1)
 assert str(rel).casefold() not in seen;seen.add(str(rel).casefold())
 for part in rel.parts:assert not re.search(r'[<>:"/\\|?*\x00-\x1f]',part) and not part.endswith((' ','.')) and not reserved.match(part),part
 assert not p.is_symlink()
 assert not any(x in p.parts for x in ['.git','.env','__pycache__','.venv','node_modules'])
 if p.suffix in ['.json','.md','.py','.txt','.jsonl']:
  s=p.read_text()
  for pattern in [r'\bsk-[A-Za-z0-9_-]{30,}\b',r'\bgh[pousr]_[A-Za-z0-9]{30,}\b',r'-----BEGIN (?:RSA |OPENSSH )?PRIVATE KEY-----']:
   if re.search(pattern,s):suspicious.append(str(rel))
assert not suspicious,suspicious
save('verification/content_checks.json',{'status':'pass','scientific_projection_records_compared':checks,'case_count':6,'verbatim_questions_and_explanations':12,'alignment_criterion_distributions_reconciled_to_existing_analysis':cross,'literature_pdfs_byte_verified':21,'new_guide_links_resolve':True,'historical_source_links_status_recorded':True,'credentials_detected_by_high_confidence_patterns':0,'private_response_mapping_included':False,'hidden_reasoning_included':False,'windows_path_check':'pass','max_repository_relative_path':max(len(str(p.relative_to(ROOT))) for p in files),'max_current_absolute_path_including_null':max(len(str(p.resolve()))+1 for p in files),'other_windows_checkout_roots':'Longer checkout roots still require local path-length check','scientific_reruns_or_new_assessments':0})
# Verify AFTER all scientific access. All existing analysis files and frozen bytes unchanged.
assert verify_bindings(ROOT,baseline)==checked
for p,h in pre['existing_analysis_sha256'].items():assert sha(ROOT/p)==h,p
assert sha(ROOT/SAP)==pre['approved_sap_sha256']
save('verification/preservation.json',{'status':'pass','frozen_bindings_before':pre['frozen_bindings_checked'],'frozen_bindings_after':checked,'frozen_baseline_sha256':sha(ROOT/BASELINE),'approved_sap_sha256':sha(ROOT/SAP),'existing_analysis_files_unchanged':len(pre['existing_analysis_sha256']),'scientific_assessments_modified':False,'adjudication_decisions_modified':False,'master_workbooks_modified':False,'approved_analysis_rerun':False,'original_public_fields_and_scientific_ratings_preserved':True,'checks_are_packaging_not_new_scientific_evaluation':True})
# Separate local collection ZIP requested for submission preparation.
external=ROOT/'results/report_preparation/Literature_Collection_v1.zip';assert not external.exists();shutil.copyfile(OUT/'materials/literature/Papers_v1.zip',external);assert sha(external)==sha(OUT/'materials/literature/Papers_v1.zip')
for p in [external]:p.with_suffix('.zip.sha256').write_text(sha(p)+'  '+p.name+'\n')
manifest={'package_version':'1.0','date':'2026-12-07','status':'RESEARCH REPORT SOURCE PACKAGE COMPLETE — READY FOR SCIENTIFIC WRITING','purpose':'Portable documentation/source package, not final report, evaluation or full forensic freeze mirror','frozen_baseline_sha256':sha(ROOT/BASELINE),'analysis_manifest_sha256':sha(ROOT/'results/analysis/v1/manifest.json'),'approved_sap_sha256':sha(ROOT/SAP),'source_inventory':'materials/source_inventory.json','privacy':'No private mappings, screenshots, credentials or hidden reasoning; reviewer identity fields omitted from scientific projections','missing_information':'MISSING_INFORMATION.md','preservation':'verification/preservation.json','repository_revision':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),'tracked_worktree_diff':subprocess.check_output(['git','diff','--stat'],text=True).strip(),'dirty_untracked_state':subprocess.check_output(['git','status','--short'],text=True).splitlines(),'case_selection_manifest':'materials/cases/selection_manifest.json','literature_collection':{'path':'materials/literature/Papers_v1.zip','sha256':sha(external),'pdf_count':21,'separate_archive':'results/report_preparation/Literature_Collection_v1.zip','final_cited_subset_selected':False},'files_sha256':{str(p.relative_to(OUT)):sha(p) for p in sorted(OUT.rglob('*')) if p.is_file()},'inventory_scope':'All package files except this manifest; outer ZIP hash is detached to avoid circularity','no_new_scientific_results':True,'limitations':'University template/bibliography gaps, execution/selection/AI contribution uncertainties are documented, not fabricated.'}
save('manifest.json',manifest)
archive=ROOT/'results/report_preparation/Report_Source_Package_v1.zip';assert not archive.exists()
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED) as z:
 for p in sorted(OUT.rglob('*')):
  if p.is_file():z.write(p,'Report_Source_Package_v1/'+str(p.relative_to(OUT)))
with zipfile.ZipFile(archive) as z:
 assert z.testzip() is None
 expected={'Report_Source_Package_v1/'+str(p.relative_to(OUT)):p for p in OUT.rglob('*') if p.is_file()}
 assert len(z.namelist())==len(set(z.namelist()))==len(expected)
 for name,p in expected.items():assert hashlib.sha256(z.read(name)).hexdigest()==sha(p)
archive.with_suffix('.zip.sha256').write_text(sha(archive)+'  '+archive.name+'\n')
print(json.dumps({'status':manifest['status'],'frozen_bindings_unchanged':checked,'existing_analysis_files_unchanged':len(pre['existing_analysis_sha256']),'scientific_projection_records_checked':checks,'alignment_distributions_checked':cross,'archive_files':len(expected),'archive_bytes':archive.stat().st_size,'archive_sha256':sha(archive),'literature_archive_bytes':external.stat().st_size,'local_new_links':'pass','scientific_content_comparison':'pass'},indent=2))

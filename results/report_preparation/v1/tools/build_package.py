"""Collect report-writing sources without inference, adjudication or metric reruns."""
from pathlib import Path
from collections import Counter
import hashlib,json,shutil,subprocess,os,re
ROOT=Path.cwd();OUT=ROOT/'results/report_preparation/v1'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def jread(p):return json.loads(Path(p).read_text())
def jwrite(p,v):
 p=OUT/p;p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists(),p;p.write_text(json.dumps(v,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
def text(p,v):
 p=OUT/p;p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists(),p;p.write_text(v.strip()+'\n')
def jsonl(p,rows):
 p=OUT/p;p.parent.mkdir(parents=True,exist_ok=True);assert not p.exists();p.write_text(''.join(json.dumps(r,ensure_ascii=False,sort_keys=True)+'\n' for r in rows))
def rows(p):return [json.loads(s) for s in Path(p).read_text().splitlines() if s.strip()]
baseline=jread(ROOT/'results/reviews/consolidated/freeze_v1/dataset.v1.json');bound={r['path']:r['sha256'] for r in baseline['bindings']};inventory=[]
def copy(src,dest,role):
 src=Path(src);p=ROOT/src;d=OUT/dest;d.parent.mkdir(parents=True,exist_ok=True);assert not d.exists(),d;shutil.copyfile(p,d);assert sha(p)==sha(d)
 inventory.append({'original_path':str(src),'package_path':dest,'sha256':sha(p),'frozen_path_bound':str(src) in bound,'authority':role,'bytes_preserved':True});return dest

def projected(src,dest,fields,role):
 jwrite(dest,fields);inventory.append({'original_path':str(src),'package_path':dest,'original_sha256':sha(ROOT/src),'frozen_path_bound':str(src) in bound,'authority':role,'bytes_preserved':False,'transformation':'Explicit field selection / privacy projection; source scientific values unchanged'})
# Frozen authorities and portable scientific data.
copy('results/reviews/consolidated/freeze_v1/dataset.v1.json','materials/freeze/baseline.json','Final frozen authority; external file bindings retained as provenance, not all 1530 artifacts included')
copy('results/reviews/consolidated/freeze_v1/dataset.v1.sha256','materials/freeze/baseline.sha256','Detached original checksum')
copy('docs/Statistical_Analysis_Plan.md','materials/methods/Statistical_Analysis_Plan.md','Approved SAP v1.0, verified analysis authority')
copy('docs/Review_Template_Rubric_v2_0_Macro.xlsm','materials/rubric/Template_v2_0.xlsm','Frozen authoritative rubric template; unmodified')
copy('dataset_pipeline/rubrics.v2.0.json','materials/rubric/rubrics.v2.0.json','Frozen machine-readable rubric')
copy('llm_experiments/prompts/Scientific Evaluation Prompt — Rubric v2.txt','materials/rubric/Scientific_Evaluation_Prompt.txt','Frozen scientific review prompt, exact original bytes')
copy('llm_experiments/prompts/standalone_review_instructions.md','materials/rubric/Review_Instructions.md','Frozen operational scientific review instructions')
copy('results/reviews/rubric_v2_standalone_v1_1/private/reference_information.jsonl','materials/dataset/reference_information.jsonl','Frozen 140-task deterministic evidence')
exp=jread(ROOT/'results/reviews/rubric_v2_standalone_v1_1/private/experiment_manifest.json')
for name in ['dataset.jsonl','questions.jsonl','tasks.json','rubrics.v1.1.json']:
 p='datasets/pilot_v3/'+name;copy(p,'materials/dataset/'+name,'Inference dataset: content hash matches frozen run configuration')
 assert sha(ROOT/p)==jread(ROOT/'datasets/pilot_v3/manifest.json')['files_sha256'][name]
md=jread(ROOT/'datasets/pilot_v3/manifest.json');projected('datasets/pilot_v3/manifest.json','materials/dataset/generation_manifest.json',{k:v for k,v in md.items() if k!='migration'},'Generation specification; local migration directory omitted')
assert sha(ROOT/'datasets/pilot_v3/dataset.jsonl')==exp['dataset']['dataset_sha256']
assert sha(ROOT/'datasets/pilot_v3/manifest.json')==exp['dataset']['manifest_sha256']
copy('datasets/pilot_v2/dataset.jsonl','materials/pilot/dataset_v2.jsonl','Historical pilot; not an independent held-out scientific sample')
for src,name in [('docs/dataset_pipeline.md','dataset_generation.md'),('docs/difficulty_and_rubric.md','difficulty.md'),('docs/dataset_validation_v2.md','dataset_validation.md'),('docs/aufgabentypen_und_referenzsolver.md','reference_solvers.md'),('docs/response_eligibility.md','eligibility.md'),('docs/standalone_judge_review.md','standalone_review.md'),('docs/judge_return_handoff.md','judge_handoff.md'),('docs/rubric_v1.1_migration.md','rubric_development.md'),('docs/review_adjudication.md','adjudication.md'),('docs/scientific_analysis.md','analysis_reproduction.md'),('results/reports/20261123-prompt-comparison.md','prompt_comparison.md'),('results/reports/20261121-qwen35-comparison.md','qwen_comparison.md'),('results/reports/model_screening/model_screening_report.md','early_screening.md'),('docs/judge_smoke_acceptance.md','smoke_workflow.md')]:copy(src,'materials/docs/'+name,'Versioned contextual methodology/history; later final freeze supersedes historical pending statements')
for src,name in [('results/reports/freeze_v1/REPORT.md','freeze.md'),('results/reports/main_exec_v2/REPORT.md','execution_status.md'),('results/reports/main_exec_v2/EXECUTION.md','execution_evidence.md'),('results/reports/review_consolidation_v1/amendment_v1/REPORT.md','human_contract_amendment.md'),('results/reports/review_consolidation_v1/corrections_v1/REPORT.md','applicability_corrections.md')]:copy(src,'materials/docs/'+name,'Frozen technical evidence; historical pending statements superseded by final freeze')
sampling='results/reviews/rubric_v2_standalone_v1_1/private/human_validation_sampling.json';copy(sampling,'materials/human/sampling.json','Frozen nested stratified selection, original task IDs, no response mapping')
study=jread(ROOT/'llm_experiments/human_study.v1_1.json');alloc=study['reviewers']['final_names_by_category'];codes={name:'Human_'+str(i) for i,name in enumerate(sorted(set(alloc.values())),1)}
projected('llm_experiments/human_study.v1_1.json','materials/human/study.json',{k:v for k,v in study.items() if k not in ['reviewers','authorization','workload_source','previous_study_specification'] } | {'reviewer_category_assignments':{k:codes[v] for k,v in alloc.items()},'reviewers':3,'overlapping_assignments':False,'final_release_authority':'Later researcher authorization waived separate OneDrive test; initial study JSON release flags are historical'},'Frozen approved design; names and unnecessary private authorization paths omitted')
pre=Path(baseline['independent_export_authority']).parent;final=Path(baseline['adjudicated_export_authority']).parent
for name in ['responses.jsonl','reviews.jsonl','criteria.jsonl']:
 source=pre/name;rs=rows(ROOT/source)
 for r in rs:
  for field in ['human_reviewer','human_review_id','reviewer']:r.pop(field,None)
 jsonl('materials/data/independent_'+name,rs);inventory.append({'original_path':str(source),'package_path':'materials/data/independent_'+name,'original_sha256':sha(ROOT/source),'frozen_path_bound':str(source) in bound,'authority':'Frozen independent scientific records; only reviewer name and opaque human ID fields omitted','bytes_preserved':False,'rows':len(rs)})
source=final/'responses.jsonl';rs=rows(ROOT/source)
for r in rs:
 for field in ['human_reviewer','human_review_id']:r.pop(field,None)
jsonl('materials/data/adjudicated_responses.jsonl',rs);inventory.append({'original_path':str(source),'package_path':'materials/data/adjudicated_responses.jsonl','original_sha256':sha(ROOT/source),'frozen_path_bound':True,'authority':'Frozen final response/adjudication records; reviewer identity fields omitted','bytes_preserved':False,'rows':len(rs)})
# Exact public fields and stored scoring metadata only, no hidden reasoning / API bodies.
configs=[];original_responses=[]
for alias,item in exp['candidates'].items():
 for run in item['source_runs']:
  p=Path(run)/'config.json';cfg=jread(ROOT/p);mm=cfg['model_metadata'];record={'candidate_alias':alias,'run_id':cfg['run_id'],'created_at':cfg['created_at'],'parameters':cfg['parameters'],'prompt':cfg['prompt'],'host':cfg['host'],'effective_configuration':cfg['effective_configuration'],'resolved_model':cfg['resolved_model'],'model_metadata':{k:mm.get(k) for k in ['model','digest','quantization','ollama_version','backend_version','revision']},'model_details':mm.get('show',{}).get('details',{}),'advertised_model_defaults':mm.get('show',{}).get('parameters'),'source_path':str(p),'source_sha256':sha(ROOT/p),'source_code_sha256':cfg['source_sha256'],'dataset_content_sha256':cfg['dataset']['files_sha256']}
  configs.append(record)
  for line,r in enumerate(rows(ROOT/Path(run)/'responses.jsonl'),1):
   keep=['task_id','task_type','backend','model','model_digest','backend_version','prompt_version','prompt_sha256','timestamp','response_seconds','answer','explanation','answer_correct','answer_evaluation','status','errors','usage','requested_thinking','effective_thinking','thinking_verification','json_valid','format_valid','answer_schema_valid','response_schema_valid']
   original_responses.append({'candidate_alias':alias,'source_path':str(Path(run)/'responses.jsonl'),'source_line':line,**{k:r.get(k) for k in keep}})
assert len(configs)==42 and len(original_responses)==420
jwrite('materials/configuration/candidates.json',configs);jsonl('materials/data/public_responses.jsonl',original_responses)
for version in ['v1','v2']:copy('llm_experiments/prompts/bioinformatics_explanation_'+version+'.txt','materials/configuration/candidate_prompt_'+version+'.txt','Exact prompt source; configuration content/hash establishes actual run assignment')
# Supplementary session evidence kept in a minimal structured view; screenshots/opaque identifiers excluded.
execution=jread(ROOT/'results/reports/main_exec_v2/execution.v2.json');sessions=[]
for s in execution['sessions']:
 sessions.append({'package_id':s['package_id'],'intended_configuration':s['intended_configuration'],'supplementary_record':s,'limitations':'No independent continuous execution proof; opaque identifiers in source references are not invented'})
# Index contains no screenshot bytes; original session/source bindings are relevant provenance.
projected('results/reports/main_exec_v2/execution.v2.json','materials/configuration/execution.json',{'revision':execution['revision'],'recorded_on':execution['recorded_on'],'sessions':sessions},'Frozen supplementary execution metadata, source bindings retained; no independent full-run claim')
# Preserve the scientific results exactly. Omit log/user-authorization records unnecessary for writing.
for folder in ['descriptive','meta_evaluation','scientific_evaluation','sensitivity','tables','figures']:
 for p in sorted((ROOT/'results/analysis/v1'/folder).iterdir()):
  if p.is_file():copy(p.relative_to(ROOT),'materials/analysis/'+folder+'/'+p.name,'Verified scientific analysis output, exact bytes')
copy('results/analysis/v1/REPORT.md','materials/analysis/REPORT.md','Verified English scientific report, exact bytes')
for name in ['acceptance.json','independent_numerical_verification.json','bootstrap_configuration.json','bootstrap_diagnostics.json','reproducibility.json','post_analysis_integrity.json','table_figure_reconciliation.json','final_integrity.json']:
 copy('results/analysis/v1/verification/'+name,'materials/analysis/verification/'+name,'Verified analysis evidence, exact bytes')
# Current implementation source (separate from historical executed source hashes).
for folder in ['dataset_pipeline','reference_solvers','benchmark','llm_experiments','tests','scripts/mercury']:
 for p in sorted((ROOT/folder).rglob('*')):
  if not p.is_file() or '__pycache__' in p.parts:continue
  allow=p.suffix=='.py' or (folder=='scripts/mercury' and p.name in ['run_job.sh','README.md']) or ('schemas' in p.parts and p.suffix=='.json') or (folder=='llm_experiments' and p.parent.name=='prompts') or (folder=='dataset_pipeline' and p.name.startswith('rubrics.') and p.suffix=='.json')
  if allow:copy(p.relative_to(ROOT),'materials/code/'+str(p.relative_to(ROOT)),'Current source snapshot; per-run executed source hashes remain separately recorded')
for name in ['QUALITATIVE_CASES.md','selection_manifest.json','alignment_ratings.json','verification.json']:
 copy('results/analysis/report_support_v1/'+name, name if name=='QUALITATIVE_CASES.md' else 'materials/cases/'+name,'Read-only illustrative case supplement produced from frozen records')
# Package-local links in the report are a derived presentation; quoted source strings stay exact.
p=OUT/'QUALITATIVE_CASES.md';s=p.read_text().replace('](selection_manifest.json)','](materials/cases/selection_manifest.json)').replace('](alignment_ratings.json)','](materials/cases/alignment_ratings.json)')
# Case record line references now point to retained projections; original path/line keys remain in the manifest.
for a,b in [('../../reviews/consolidated/adjudicated_v2/responses.jsonl','materials/data/adjudicated_responses.jsonl'),('../../reviews/consolidated/v1/analysis/reviews.jsonl','materials/data/independent_reviews.jsonl'),('../../reviews/rubric_v2_standalone_v1_1/private/reference_information.jsonl','materials/dataset/reference_information.jsonl')]:s=s.replace(']('+a+')',']('+b+')')
s=re.sub(r'\]\(../../runs/[^)]+/responses.jsonl\)','](materials/data/public_responses.jsonl)',s)
s+='\nPackage-local links point to the same scientific values in privacy projections. Original source paths and JSONL line numbers refer to repository originals and are retained in the selection manifest; public_responses.jsonl retains original source_path/source_line. Reviewer names and opaque human IDs are omitted. No scientific field or quotation is modified.\n'
p.write_text(s)
for entry in inventory:
 if entry['package_path']=='QUALITATIVE_CASES.md':entry['bytes_preserved']=False;entry['transformation']='Local documentation links adapted; original questions/explanations/justifications preserved character-for-character'
# Configuration narrative drawn from all 42 records.
parts=['# Experimental configuration','All values below come from frozen selected run configurations and stored response metadata, not current model catalogue defaults. The [42-block configuration projection](materials/configuration/candidates.json) retains exact prompts, submitted options, model digests, backend observations and original source hashes. Endpoint ports are recorded loopback request addresses, not remote inference services.','| Candidate | Exact tag | Weight digest | Quantization | Prompt | Thinking request | Recorded generation timestamps (UTC) |','|---|---|---|---|---|---|---|']
for alias in sorted(exp['candidates']):
 xs=[x for x in configs if x['candidate_alias']==alias];r=xs[0];mm=r['model_metadata'];pr=r['parameters'];timestamps=[r['timestamp'] for r in original_responses if r['candidate_alias']==alias and r['timestamp']]
 for x in xs:
  assert x['prompt']==r['prompt'] and x['model_metadata']['digest']==mm['digest']
  for k in ['temperature','seed','max_tokens','context_size','timeout','thinking','backend','structured_output']:assert x['parameters'][k]==pr[k]
 parts.append('| '+' | '.join([alias,pr['model'],mm['digest'],str(mm['quantization']),str(r['prompt']['version']),str(pr['thinking']),min(timestamps)+' to '+max(timestamps)])+' |')
parts+=['','The providers are OpenAI (GPT-OSS family) and Qwen/Alibaba Cloud (Qwen3.5 family), as identified in existing model-family documentation and saved model licence/metadata. Tags are not immutable version identifiers: use the full digests above. A separate upstream release revision is null/unavailable; do not invent one. Qwen3.5-122B-A10B is the documented MoE model family; saved GGUF metadata advertises 125.1B total parameters, while the model tag is 122b. Preserve both statements rather than silently normalizing them.',
'## Inference environment and controls','All selected blocks record Ollama 0.40.15, Linux 6.8.0-149-generic x86_64/glibc 2.39 and Python 3.13.13 (conda-forge). The existing Mercury guides document Slurm jobs on NVIDIA A100 80 GB GPUs: one GPU for GPT-OSS and 9B, two for 122B. These allocation descriptions are documented configuration, not independent continuous hardware telemetry. Ollama API `/api/chat` is used with JSON-Schema structured output. Stored model metadata identifies GGUF and, where populated, the llama.cpp runner; no unrecorded llama.cpp build version is inferred.',
'Every selected configuration submits temperature **0.0**, seed **42**, context **40,960**, total maximum output **32,768 tokens**, request timeout **2,400 s**, and schema decoding. Reasoning consumes the output budget. GPT-OSS requests `medium`; Qwen requests boolean `true`. `supported_api_control` records advertised API support and submission, not independent access to private reasoning or a guarantee of equal compute across models. Ollama does not echo all effective sampling/runtime values. Effective top-p, top-k, penalties and sampler implementation are not confirmed; saved model defaults are explicitly separated from request options. Do not assume those defaults were all effective overrides.',
'## Exact candidate prompts','The system prompts are preserved as [v1](materials/configuration/candidate_prompt_v1.txt) and [v2](materials/configuration/candidate_prompt_v2.txt); each block retains its content/hash. The user message is the original task question, preserved for all 140 tasks. Gold answers are excluded from candidate requests. V2 adds an instruction to explain for someone with basic bioinformatics knowledge. **The final 122B condition uses v1; GPT-OSS and 9B use v2.** The study is therefore not a prompt-controlled comparison of model identity alone.',
'## Extraction, scoring and eligibility','The existing strict JSON parser/schema separates the public `answer` object and `explanation` string. Original deterministic answer-scoring metadata is preserved in [public_responses.jsonl](materials/data/public_responses.jsonl). Reference solvers evaluate final answers independently of explanations; alternative equally optimal global alignments are accepted. Truncation, unavailable final outputs and request/format failures remain distinct from evaluable incorrect answers. Eligibility requires an evaluable answer, established Boolean correctness and nonempty public explanation. All 68 actual exclusions are stored length truncations; none receives an explanation label. Both correct and incorrect complete answers remain eligible.',
'## Screening and selected-condition history','The historical seven-question screening assessed final-answer validity/completion, not rubric explanation quality. Its LM Studio MLX/GGUF runtime comparisons changed several practical controls and are not isolated causal experiments. Later Mercury comparisons varied Thinking and prompt. The [prompt comparison](materials/docs/prompt_comparison.md) explicitly states the saved best-run overview selected prompt v2 for GPT-OSS/9B and v1 for 122B after observing answer success. That is a post-observation configuration choice and must be reported, not described as a prespecified model-only experiment. The [Qwen comparison](materials/docs/qwen_comparison.md) documents the Thinking-on/off history. The frozen issued experiment manifest establishes the three exact selected conditions; a complete researcher rationale for excluding every other model, notably the completed 27B condition, was not found and requires confirmation.',
'## Judge execution settings','Judge A: GPT-6.2 Sol, High; Judge B: GPT-6.2 Astra, High. Three Judge A completed-run TOML records report matching settings. For Judge B, post-completion screenshots show the selector and the researcher explicitly confirmed settings remained unchanged throughout all three runs. The [supplementary execution projection](materials/configuration/execution.json) binds each session to its issued assignment, original import and evidence hashes. These are source-record/researcher confirmations, not independently verified continuous execution settings. Model build versions and most session times/environments are unavailable; do not invent them. Historical pending metadata is superseded for the configuration gate, not overwritten. All six imports are preserved.']
text('EXPERIMENTAL_CONFIGURATION.md','\n'.join(parts))
# Save non-personal source context and provenance.
jwrite('materials/configuration/selected_assignments.json',{'candidates':{a:{'model':x['model'],'experiment_id':x['experiment_id'],'source_runs':x['source_runs']} for a,x in exp['candidates'].items()},'original_manifest_sha256':sha(ROOT/'results/reviews/rubric_v2_standalone_v1_1/private/experiment_manifest.json'),'excluded_experiments':exp['excluded_experiments']})
# Supporting figures/results are source copies, not recomputed outputs.
text('METHODOLOGY_SUMMARY.md', '''# Methodology summary

## Dataset and reference validation

The final study uses **140 newly generated synthetic tasks**, 20 in each of seven categories: transcription, Hamming distance, translation, exact motif search, global alignment, phylogenetic distance and rooted phylogenetic relatedness. Six deterministic solver families support the seven categories. The dataset retains the pilot_v3 path but is the frozen full task population. It is not a separate held-out dataset from the seven-question development/smoke subsets. The copied [dataset](materials/dataset/dataset.jsonl), [questions](materials/dataset/questions.jsonl), [reference evidence](materials/dataset/reference_information.jsonl) and [generation manifest](materials/dataset/generation_manifest.json) preserve the scientific task/answer values. The historical pilot_v2 dataset is included as development evidence, not additional independent observations.

Generation uses seed **42**, independent per-category streams, input-derived stable IDs and task-specific construction strata. It frames English Given/Question/Return questions using Rosalind and BioinformaticsBench as framing guidelines; it does not copy their public task instances. The final dataset manifest records schema 2, difficulty 1.0 and historical rubric 1.1 metadata. Explanation review later uses frozen Rubric 2.0 without relabelling inference history. Lengths and construction strata are documented in [generation](materials/docs/dataset_generation.md); generation is not a claim of empirical representativeness or absence from model training.

Checks include uniqueness, question re-rendering, recomputed solver answers, schema/hash reconciliation and deterministic answer-evaluator acceptance. Solver validation includes all 64 standard codons, all four transcription strand/orientation combinations, overlapping motifs, exhaustive enumeration of **675 short alignment cases**, and independent graph-distance checks. These are internal consistency and software tests, not expert validation of every scientific explanation. Difficulty is a reproducible **heuristic**, based on length/operations and task-specific features, not an empirically calibrated cross-category scale; exact weights/cutoffs are in [difficulty](materials/docs/difficulty.md). No natural-language gold reasoning trace is required.

## Scientific explanation assessment

The unmodified [Scientific Evaluation Prompt](materials/rubric/Scientific_Evaluation_Prompt.txt) explicitly calls RE **Required Elements** and VC **Validity Constraints**. The workbook/catalog defines RE as coverage/completeness of task-specific explanatory content and VC as validity of explicit checkable scientific/computational claims. “Required Explanation” and “Validity Check” are report shorthand, not replacement authoritative names. The [catalog](materials/rubric/rubrics.v2.0.json) has **46 criteria: 21 RE and 25 VC**. The exact workbook bytes, catalogue and prompt are retained; version 2.0 alone does not distinguish all authorized wording refinements, so cite hashes as well.

RE statuses: Correct, Mostly correct, Mostly incorrect, Incorrect, Missing, Not applicable. VC statuses: Correct, Incorrect, Not applicable. A clearly explained wrong computation may satisfy RE while failing VC. RE Incorrect is reserved for substitution by categorically inappropriate reasoning; insufficient content is not itself a VC scientific error. Missing checkable VC claims may be Not applicable. Conditional motif overlap criteria require actual overlapping occurrences; translation RE-TR3 requires a relevant stop/incomplete codon; transcription criteria cover both strands/orientations. Equivalent valid justifications and alternative optimal alignments are accepted. Verifiability does not prescribe exhaustive intermediate steps or a unique traceback.

The unchanged deterministic aggregator is blank-first: an unrated criterion yields no completed status; then Incorrect or RE Missing → incorrect; RE Mostly incorrect → mostly incorrect; RE Mostly correct → mostly correct; otherwise Correct → correct. Not applicable is neutral; all-neutral gives no status. Binary negative joins incorrect/mostly incorrect. Extra scientific errors and manual flags remain documented and do not directly override criterion aggregation. Consequently broad CAEER includes some coverage deficiencies, whereas Strict CAEER counts only the lowest ordinal label; do not call every broad CAEER event a proven explicit scientific falsehood.

## Independent judges

Two isolated judge assignments per candidate receive the original question/public explanation, exact rubric/applicability, deterministic reference answers/evidence, schema and scientific/operational instructions. Candidate final-answer fields, correctness, model identity, other judges' ratings, human selections and aggregate outcomes are excluded through explicit field selection. References are factual solver evidence, not a required reasoning trace. Original task IDs/public text can still permit inference; aliasing and package boundaries are blinding safeguards, not proof of perfect anonymity. Separate sessions are used per candidate/judge. Technical tools verify frozen package hashes, canonical task order, batch persistence, full criterion coverage, justification/quotation validity, trusted import and deterministic export; they do not prove scientific truth. There are **704 independent judge reviews and 4,580 criterion assessments**, with no missing/invalid/duplicate accepted records. Complete technical evidence is documented by the final freeze; [execution configuration](EXPERIMENTAL_CONFIGURATION.md) distinguishes reported settings from independent evidence.

## Human design, contract and adjudication

The frozen sample uses Python random.Random(**42**), sorting full task IDs then shuffling each category once and taking nested prefixes. The active 10% task sample contains **14 task IDs (two/category), yielding 38 eligible responses** after the same eligibility filter. The optional nested 15% sample was not activated. Targeted review adds **37 deduplicated responses** from ordinal disagreements and mandatory manual-review cases, for **75 human reviews / 542 criteria**. Selection flags may overlap; the analysis partitions primary membership first and treats only additional human responses as targeted. Targeted cases do not estimate population-level judge validity.

Three humans have non-overlapping category assignments: Human_1—Hamming, motif search, phylogenetic distance; Human_2—global alignment; Human_3—transcription, translation, phylogenetic relatedness. These anonymous codes replace names solely in this documentation package. No overlapping human sample was active, so **no human–human inter-rater reliability estimate** is available. Reviewer and category effects are confounded. Reviewer-facing inputs excluded model identity, original task IDs, candidate answer/correctness, judge assessments and selection reasons; controlled mapping was used only after validated finalization. No actual private mapping is redistributed here.

Under Human Assessment Contract **v1.1**, criterion justification and quotation fields are optional; supplied text is preserved and present quotations must match public explanations. Empty text is not proof of independent verification of every judgment. Nine explicitly authorized applicability ratings changed Correct to Not applicable (six motif-overlap, three translation termination cells), preserving the remaining **533 ratings** and all supporting text. The frozen technical reports show **zero explanation-level classification changes** from these applicability corrections. Earlier structural and pending-status reports are historical and superseded by the final freeze/native acceptance. The researcher's acknowledged **LLM consultation during parts of human evaluation** has unknown per-record extent; no attribution to individual humans/records is inferred.

The authorized response-level policy prioritizes complete valid human reviews; otherwise exact complete valid ordinal judge agreement is accepted; invalid/incomplete human evidence blocks fallback. No majority vote or criterion consensus is constructed. Final provenance is **75 human-derived + 277 judge-consensus = 352 final labels**, with 68 excluded and zero unresolved. This operational reference is **not a fully independent human gold standard**. Independent assessments remain separate from final classifications.

## Statistical analysis and limitations

The approved [SAP v1.0](materials/methods/Statistical_Analysis_Plan.md), approved **7 December 2026 after data collection**, defines CAEER and Strict CAEER on the same eligible correct-answer denominator. Model-specific proportions use two-sided 95% Wilson intervals; pooled repeated-task estimates, paired differences, agreement/F1/bias use **10,000 category-stratified original-task-cluster bootstrap replicates, seed 42**, retaining all associated responses and paired assessments and repeated cluster multiplicities. Populations are fixed before resampling; fewer than 95% valid replicates suppresses the interval; undefined is NA and denominators below 10 are flagged. No confirmatory significance tests or p-values are used.

Judge–human validity uses only the original 38 primary human reviews; targeted reviews remain descriptive. The verified analysis includes own-population, common-eligible and common-correct task sensitivities, category/difficulty, independent RE/VC distributions and judge-specific outcomes. Reuse [analysis report](materials/analysis/REPORT.md) and its copied tables/figures; nothing was rerun for packaging. Interpret conditional metrics with unequal coverage, small human validation samples, potential correlated judge errors/self-preference, LLM-assisted humans, mixed prompts/post-observation configuration selection, reference dependence, category/reviewer confounding and limited synthetic-task generalizability.
''')
text('TECHNICAL_IMPLEMENTATION.md', '''# Technical implementation and reproduction

The package includes a current [source snapshot](materials/code), the 140-task dataset, deterministic reference evidence, public responses, privacy-preserving independent/final assessment exports, exact prompts and verified analysis outputs. Source collection preserves bytes and source SHA256 values; current code is distinguished from historical executed code hashes in each generation configuration. The Git revision and uncommitted state are recorded in manifest.json, not treated as a fully clean experiment commit.

The dataset_pipeline modules generate inputs, render questions, compute solver answers, assign heuristic difficulty and validate datasets. reference_solvers implements the six deterministic solver families; benchmark/evaluate.py and the existing inference evaluation adapters score final answers. llm_experiments separates task selection, request configuration, backends (Ollama and historical LM Studio), strict response/schema processing, stored provenance and scientific review preparation. Candidate generation is distinct from explanation judging. The final Mercury inference uses Ollama native chat with model digest pinning and schema output; historical LM Studio smoke behavior is not the final inference environment.

Standalone review modules build isolated frozen assignments and scientific reference companions; runtime validators, handoff/preflight and trusted import retain original assessments/receipts with duplicate protection. Human workbook modules preserve OOXML/VBA/layout and enforce input immutability; the native adapter recognizes permitted Excel serialization without weakening scientific field checks. Human Contract v1.1 is a separate explicitly authorized documentation amendment, not a change to scientific criteria. Consolidation preserves independent reviews; review_adjudication applies the authorized response-level priority policy. Master XLSM files are secondary reconciliation, not the primary analysis source.

The analysis_* modules verify frozen checksums/populations, calculate approved metrics and bootstrap uncertainty, verify key numbers independently, and write tables/figures. The existing scientific functions are reused; the documented validated catalogue cache changes neither frozen source nor formulas. Reproduction is deterministic under pinned software; preserved results include all plotting data and percentile diagnostics. The analysis receipt records **20 targeted and 429 complete repository regression tests passed**, 1,088 independent numerical checks, unchanged frozen inputs, and 85 byte-identical scientific files in a fresh process. These are existing verified results, not newly run tests during documentation packaging.

## Dependencies and commands

Generation/reference/inference orchestration requires Python 3.10+ and standard library; final recorded candidate runs used Python 3.13.13 and Ollama 0.40.15. Analysis used Python 3.12.16, NumPy 2.5.5, Matplotlib 3.10.8 and openpyxl 3.1.5. Human/judge XLSX preparation also uses the bundled Node artifact runtime; native macro execution/acceptance requires Microsoft Excel. Model weights, Ollama binaries, the proprietary desktop runtime and native Excel are not bundled. The literature inventory tool additionally uses pypdf for local bibliographic extraction.

From a complete repository checkout with the frozen evidence present, previously documented commands are:

```sh
python3 -m dataset_pipeline.generate --seed 42 --per-type 20 --output datasets/report_reproduction
python3 -m dataset_pipeline.validate --dataset datasets/report_reproduction
python3 -m unittest discover -s tests -v
python3 -m llm_experiments.review_consolidation verify
python3 -m llm_experiments.scientific_analysis --output results/analysis/report_reproduction
```

These commands are provided as references and were **not executed** for this packaging task. Choose fresh paths; never overwrite frozen data. Generation under a different Python/source version may differ; use the original content hashes and recorded source versions. Current default generation is not guaranteed byte-equivalent to historical pilot_v3 migration. No model-generation command is needed to write the report; exact historical configurations and campaign guides are included as evidence.

The ZIP is portable for **scientific writing**, with all required result tables, figures, scientific text/evidence and source code. It is not a byte-complete forensic mirror of all 1,530 frozen bindings: original raw API/hidden reasoning, private human mappings, master workbooks, transport archives and personal screenshot/chat evidence are intentionally omitted. Full-checkout integrity/import commands depend on that external frozen archive. Their absence is explicit in the source inventory; do not claim the writing ZIP alone can pass the original full-freeze gate. Machine-readable public/scientific views retain the original task/answer/explanation/rating values and source links, while removing reviewer names/opaque human IDs. The finalized mappings remain privately preserved in the repository.

Original copied documentation retains historical relative links and pending statements. Consult the package source inventory for local equivalents and the final freeze/report for current status. New guide links resolve within this package. No source code, datum, statistical method or workbook was changed by collection.
''')
text('AI_USAGE_DRAFT.md', '''# AI usage documentation draft

This is an evidence-qualified disclosure worksheet, not a completed personal contribution declaration. The researcher must confirm author/tool attribution and any institution-specific wording before submission.

| Role | Documented use | Evidence and limits | Confirmation still needed |
|---|---|---|---|
| Experimental candidate models | GPT-OSS-120B, Qwen3.5-122B and Qwen3.5-9B generated final answers and public scientific explanations | Exact selected model digests, prompts/configurations and public response projections are included | No additional experimental role inferred |
| Scientific explanation judges | Judge A GPT-6.2 Sol / High and Judge B GPT-6.2 Astra / High produced independent criterion assessments | Six trusted technical imports; reported/TOML and researcher-confirmed screenshot settings; no independent continuous runtime proof | Any available precise build/session/environment information |
| Software development | Repository workflow and implementation reports document AI-assisted construction, testing and technical recovery | Current code and recorded regression/acceptance evidence are included; passing software tests is not independent validation of every scientific judgment | Contributors, assistant tools/models, dates and scope of human code review |
| Methodological planning | The workflow includes researcher-approved rubric refinements, human contract amendments, sample/selection decisions, adjudication and SAP | Explicit approvals distinguish researcher decisions from implementation; not evidence that all design prose was authored independently of AI | Which planning/rubric/SAP drafts involved AI, tool versions and nature of human revision |
| Human assessment consultation | Researcher-reported LLM assistance occurred during parts of human evaluation | Final freeze and adjudication documentation preserve the limitation; affected records, frequency and tool configuration are unknown | Extent, tools, timing, independence precautions and how consultation influenced ratings |
| Statistical implementation | Approved SAP implemented with AI assistance; verified calculations, code, figures and report are preserved | 20 targeted/429 regression tests, direct numerical checks and fresh-process scientific output reproduction; these do not establish substantive validity of the operational reference | Human review/contribution attribution for the statistical implementation |
| Writing and editing | This source guide, configuration/methodology summaries, case-study formatting and literature inventory were prepared with AI assistance | Sources/hashes are recorded; case questions/public explanations/assessment quotations are not rewritten | Subsequent final-report drafting/editing tools, exact scope and institution-required disclosure |

Do not describe candidate public explanations as access to the models' internal reasoning. Do not claim that every AI-generated or AI-assisted statement was independently checked by an expert. No final research report has been drafted in this package; the researcher remains responsible for interpretation, citations and the final disclosure.
''')
text('MISSING_INFORMATION.md', '''# Missing information and researcher confirmation

The portable writing package is complete within the available source record. The following are information gaps, not grounds to fabricate values or rerun experiments.

1. **Official university LaTeX semester-thesis template:** no .tex, .cls or .sty was found in the repository. Obtain the official template and submission-specific APA/bibliography requirements. Do not substitute an unofficial template. The report target remains English, approximately 10–15 pages, APA, source code/data submission and a separate cited-paper ZIP.
2. **Bibliography:** no existing .bib or citation keys were found. All 21 local PDFs are included, but several year/venue/URL records remain incomplete; BioinformaticsBench is anonymous in the supplied edition. Gu's embedded author metadata differs from its title page. See the literature inventory. Complete APA records from authoritative sources before citation; decide the final cited subset and add PDFs for any new citations. No external lookup or download occurred.
3. **Candidate-selection rationale:** documented answer-success-based prompt/run selection is preserved, including v1 for 122B and v2 for GPT-OSS/9B. The full rationale for the three final model families, exclusion of the completed Qwen3.8-27B condition and resource/access tradeoffs needs researcher confirmation. Do not describe the mixed-prompt selection as prespecified or controlled solely for model identity.
4. **Execution settings:** submitted candidate controls/digests and recorded backend versions are available. Unreported effective top-p/top-k/penalties, exact upstream model revisions, full continuous hardware telemetry and llama.cpp build versions are unavailable. Judge model builds, most session timestamps and independently authenticated continuous execution settings are unavailable. Judge A run TOMLs are reported records; Judge B unchanged settings are researcher-confirmed with post-completion screenshots.
5. **Human AI consultation and contribution declarations:** affected individual records/tools/extent of LLM consultation are not documented; do not infer them. Confirm researcher/AI contributions to planning, software, statistical implementation and subsequent writing. No human–human overlap exists, so no inter-rater reliability estimate can be supplied.
6. **Privacy and forensic reproduction boundary:** private human mappings, personal screenshot/chat material, raw hidden reasoning/API traces and large native master/recovery archives are intentionally not redistributed. The frozen baseline lists their original path/hash bindings, but these external references are unavailable offline in this writing ZIP. The scientific public-field projections and all relevant results/code are included; original full-freeze verification still requires the preserved full repository/evidence archive. See materials/source_inventory.json. Original source documents may retain historical pending status or original path references; final freeze and analysis are authoritative for current status.
7. **Statistical design limitations remain substantive:** SAP approval followed data collection; the adjudicated reference partly depends on judges and LLM-assisted humans; unequal eligibility, small primary sample, correlated/self-preference risks and category–reviewer confounding remain. Packaging does not remove or resolve these limitations.
''')
text('REPORT_SOURCE_GUIDE.md', '''# Research report source guide

This package supplies the authoritative materials for an English university research report of approximately 10–15 pages using the official LaTeX semester-thesis template and APA style. It is source preparation, **not the final report or a new evaluation**. Existing scientific results, frozen assessments and approved methods are unchanged. The university template is not present and must be supplied by the researcher.

## Start here

- [Methodology summary](METHODOLOGY_SUMMARY.md): dataset/solvers, exact rubric terminology, independent judges, primary versus targeted human design, authorized amendments/adjudication and statistical methods.
- [Experimental configuration](EXPERIMENTAL_CONFIGURATION.md): three exact selected candidate conditions, full weight digests, prompt differences, submitted versus verified controls and six-session judge evidence limits.
- [Technical implementation](TECHNICAL_IMPLEMENTATION.md): architecture, source snapshot, dependencies, regression evidence and documented reproduction commands.
- [Illustrative cases](QUALITATIVE_CASES.md): six deterministic, nonrepresentative examples preserving original questions/explanations/assessment justifications, plus separate assessor-specific alignment criterion distributions.
- [Literature inventory](LITERATURE_INVENTORY.md), [AI usage draft](AI_USAGE_DRAFT.md) and [missing information](MISSING_INFORMATION.md).

## Authoritative evidence map

| Report topic | Included primary material | Authority and use |
|---|---|---|
| Frozen baseline | [Baseline](materials/freeze/baseline.json) and [final freeze report](materials/docs/freeze.md) | 1,530 source bindings verified before/after; not every large/private binding redistributed |
| Dataset | [140 records](materials/dataset/dataset.jsonl), [questions](materials/dataset/questions.jsonl), [generation manifest](materials/dataset/generation_manifest.json), [reference evidence](materials/dataset/reference_information.jsonl) | Exact dataset bytes match frozen run/issued-manifest hashes; no reference explanation trace imposed |
| Candidate inference | [42 configuration records](materials/configuration/candidates.json), [420 public response records](materials/data/public_responses.jsonl), [selected assignments](materials/configuration/selected_assignments.json) | Public-field projection retains exact values/scoring; original raw hidden reasoning is excluded |
| Rubric/scientific review | [Unmodified XLSM](materials/rubric/Template_v2_0.xlsm), [catalog](materials/rubric/rubrics.v2.0.json), [Scientific Evaluation Prompt](materials/rubric/Scientific_Evaluation_Prompt.txt), [review instructions](materials/rubric/Review_Instructions.md) | 46 criteria; authoritative source-specific terminology and independent RE/VC dimensions |
| Judge execution | [Supplementary metadata](materials/configuration/execution.json), [evidence audit](materials/docs/execution_evidence.md) | Source-bound reported/researcher-confirmed settings distinguished from independent verification |
| Human design | [Sampling](materials/human/sampling.json), [anonymous allocation/design](materials/human/study.json), [contract amendment](materials/docs/human_contract_amendment.md), [applicability corrections](materials/docs/applicability_corrections.md) | 38 primary + 37 targeted, three category-specific reviewers; historical pending statements superseded by final freeze |
| Independent assessments | [779 reviews](materials/data/independent_reviews.jsonl), [5,122 criteria](materials/data/independent_criteria.jsonl), [independent response view](materials/data/independent_responses.jsonl) | Scientific values preserved; human names/opaque IDs omitted; original hashes retained |
| Final classifications | [Adjudicated response view](materials/data/adjudicated_responses.jsonl), [policy](materials/docs/adjudication.md) | 75 human precedence + 277 exact judge consensus; 68 exclusions; not independent human gold |
| Statistical authority | [Approved SAP](materials/methods/Statistical_Analysis_Plan.md), [verified analysis report](materials/analysis/REPORT.md) | Reuse approved analyses/uncertainty; do not reinterpret missing outputs as errors |
| Quantitative writing | [Main tables](materials/analysis/tables), [PDF/PNG figures](materials/analysis/figures), [scientific results](materials/analysis/scientific_evaluation), [sensitivities](materials/analysis/sensitivity), [meta-evaluation](materials/analysis/meta_evaluation) | Exact existing output bytes, full-precision data and captions; no rerun |
| Reproducibility | [Source snapshot](materials/code), [analysis acceptance](materials/analysis/verification/acceptance.json), [fresh-process reproduction](materials/analysis/verification/reproducibility.json), [inventory](materials/source_inventory.json) | Code current-state hashes distinct from historical run hashes; privacy/forensic omissions explicit |

## Interpretation supported by verified results

The frozen analysis reports correct-answer explanation-error counts of **29/134** (GPT-OSS-120B), **12/128** (Qwen3.5-122B) and **1/72** (Qwen3.5-9B). These establish discordant recorded answer/explanation outcomes under the operational reference, not universal causal claims or model superiority. Review coverage differs (140/140, 133/140, 79/140), and broad CAEER includes both major RE coverage deficiencies and explicit scientific errors according to frozen aggregation. Strict CAEER has the same denominator. Use the copied tables for exact intervals and all planned sensitivities.

Judge–human validation uses only the **38 primary responses** on 14 stratified task IDs, not the selectively targeted additional 37. The original independent reviews must be used for judge validation; final partly judge-derived labels are not independent judge truth. The qualitative cases illustrate recorded mechanisms and disagreements without estimating prevalence. Report the mixed prompts, post-observation condition selection, small primary sample, LLM consultation during some human review, no human–human reliability and reference dependence.

## Portability and submission

All local links in this guide point inside the ZIP. The source inventory maps every collected copy/projection to its original path and SHA256 and marks its authority. Copied historical documents retain original internal links and dates: the reference audit distinguishes locally available equivalents from omitted historical/private evidence; do not take an old “pending” status as current. Current acceptance comes from the final freeze and verified analysis.

The package intentionally omits credentials, virtual environments, model weights, personal screenshots and actual private human response mappings. Scientific projections omit personal reviewer fields, with all task/question/answer/explanation/criterion values retained. No original source was edited. The literature collection is available as an independent ZIP and inside materials/literature/Papers_v1.zip; it includes all locally supplied candidates, not an invented final citation list. Once the report is written, retain only the actually cited papers for any submission-specific final bibliography archive.

Use manifest.json and verification/preservation.json to verify source/output checksums and the scope of checks. Full archival experiment replay requires the original frozen repository, model runtime/weights and private evidence; this portable package is complete for scientific writing, not a replacement for that forensic archive. Final report authorship, university template, incomplete APA records and missing execution/contribution details remain explicit in MISSING_INFORMATION.md.
''')
# Record current commit / source correspondence, with no pretend clean commit.
jwrite('materials/source_inventory.json',inventory)
text('materials/README.md','''# Supporting materials

Copies labelled bytes_preserved=true in source_inventory.json are byte-identical to the named source. Other entries are explicit privacy/field/link projections; scientific source values are preserved. The frozen baseline is the original external-binding inventory, not an assertion that all 1,530 artifacts are in this portable writing package. Historical linked paths remain original provenance; use source_inventory.json to locate packaged equivalents or verification/source_references.json for explicit exclusions.

The code tree is a current source snapshot, not a claim that every file equals the historical candidate runner: per-block source_code_sha256 records the executed source versions. Analysis implementation hashes match the existing verified analysis manifest. No model weights, credentials, runtime environments or actual private mappings are bundled.
''')
print(json.dumps({'collected_sources':len(inventory),'configuration_blocks':len(configs),'public_responses':len(original_responses),'current_git_revision':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()},indent=2))

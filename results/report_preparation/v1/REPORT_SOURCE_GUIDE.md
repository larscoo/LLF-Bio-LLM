# Research report source guide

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

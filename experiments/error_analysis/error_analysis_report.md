# Retrospective error classification of existing Qwen3 bioinformatics pilots

No new model requests were made. All outputs are descriptive retrospective analyses stored separately from experiments, datasets and Rubric v1.1 assessments.

## Scope and provenance

40 unique bioinformatics attempts: Run 1 (7), Run 2 (7), Run 3 originals (7), Run 3 retries (5), 14B OFF (7), 14B bounded ON (7). Original attempts use canonical stored response records; repair mirrors, reviewed copies, revision snapshots and trace exports are aliases, not new observations. Each canonical attempt has a stable ID, source SHA256 and line/pointer, and active-response flag. Four arithmetic-only capability diagnostics are outside the bioinformatics pilot scope and are listed separately. The blocked 8B bounded screening contributed zero responses.

## Methodology and three variables

- **Answer Correctness:** Correct, Incorrect, Not assessable or Not complete. Deterministic solvers and the existing evaluator assess the explicit final answer, independently of output format. Alternative optimal alignments are accepted. No answer is inferred from hidden reasoning or substituted from the explanation.
- **Format Validity:** Valid, Invalid JSON, Schema violation or Not complete. The original strict outer/task schema is checked without modifying the stored output. Alignment equal lengths, allowed symbols, sequence preservation and absence of gap-gap columns are additionally checked as task-specific structural constraints. Incorrect numeric scores are scientific errors, not schema errors.
- **Error Type:** multi-label observable diagnostics using the requested vocabulary. Empty lists mean no observed error, not a comprehensive certificate of explanation quality. Error counts may exceed sample counts. UNDETERMINED records uncertainty rather than an invented cause.

An explicit arithmetic expression uniquely located in final answer.distanz is evaluated with a bounded, non-executable AST allowing finite numeric literals and +,-,*,/ only. The recovered value and source span are recorded while the original Invalid JSON label and raw output remain unchanged. Unambiguous numeric strings can similarly be evaluated independently of their Schema violation. Ambiguous/unrecoverable final answers require manual review; incomplete final channels remain Not complete.

Reference facts are independently recalculated with existing deterministic solvers and compared to stored gold answers. Codon lists are checked against the standard code and actual frame; motif windows against exact substrings and n−m+1; alignment structure and scores against the existing optimal-alignment validator; tree paths/MRCAs against the Newick solver. Final messages are taken from the stored separated final channel. Reasoning traces contribute only generation/separation provenance in this analysis, never a missing final answer or user-facing explanation.

All 27 nonempty final messages were inspected. Prose taxonomic interpretations and limited RE-A4 sufficiency observations are evidence-bound, **provisional**, and queued for human adjudication. The RE-A4 text is cited verbatim with the immutable rubric hash. No full criterion assessment or overall explanation-quality label is created, and a wrong demonstrated calculation is not by itself treated as a missing RE. The analysis is not an LLM-only correctness judgement: answer and explicit numeric/sequence findings carry deterministic validation; interpretive claims remain provisional.

Existing JSONL assessment files were inspected: no substantive criterion scores or overall labels were present; Not applicable applicability markers are not scores. Workbooks are preserved and not interpreted as machine-readable adjudications. No existing annotations were overwritten or silently reconciled.

## Run comparisons

| Run view | Tasks | Complete final messages | Contract complete / valid format | Scientific correct | Scientific incorrect | Not assessable | Not complete | Strict success |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 20261015T083449Z-c36f197c/original | 7 | 1 | 1 | 1 | 0 | 0 | 6 | 1 |
| 20261015T091903Z-b6a13494/original | 7 | 7 | 7 | 1 | 6 | 0 | 0 | 1 |
| qwen3_14b_screening_no_thinking/original | 7 | 7 | 5 | 2 | 5 | 0 | 0 | 1 |
| qwen3_14b_screening_thinking_bounded/original | 7 | 7 | 5 | 4 | 3 | 0 | 0 | 3 |
| qwen3_8b_run3_thinking/original | 7 | 4 | 4 | 3 | 1 | 0 | 3 | 3 |
| qwen3_8b_run3_thinking/repaired_active | 7 | 5 | 5 | 4 | 1 | 0 | 2 | 4 |

**Strict success** means scientifically correct AND valid required output. Scientific correctness alone includes independently recoverable format defects. Contract completion in this retrospective table includes the requested alignment structural checks; complete final messages simply means the final channel is present and not truncated.

The 14B alignment responses have valid JSON syntax but unequal row lengths (8 versus 9), so their retrospective Format Validity is Schema violation. The old screening parser accepted those string field types; its original completion counts are retained unchanged. This is an explicitly added analysis-only structural check, not a revision of historical screening results.

Each run-view row has seven unique tasks. Run 3 original and repaired active rows overlap and must not be summed. classification_summary.csv supplies two alternative primary cohorts: original_only (35 unique run/task observations) and repaired_active (the same 35 slots with Run 3 active responses substituted). The five retry records remain detailed diagnostics; they are never five additional independent primary samples. Model/variant/backend/thinking/task/error summaries are stratified by cohort. Comparisons include distinct contexts, timeouts, sampling and formats; they do not isolate a causal effect.

## Per-response classification: 40 unique attempts

| Run | Task | Attempt | Active | Answer Correctness | Format Validity | Error Type | Review |
| --- | --- | ---: | --- | --- | --- | --- | --- |
| 20261015T083449Z-c36f197c | [alignment](/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/experiments/runs/20261015T083449Z-c36f197c/responses.jsonl:5) | 1 | True | Not complete | Not complete | GENERATION_FAILURE | False |
| 20261015T083449Z-c36f197c | [hamming](/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/experiments/runs/20261015T083449Z-c36f197c/responses.jsonl:2) | 1 | True | Correct | Valid | none observed | False |
| 20261015T083449Z-c36f197c | [motivsuche](/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/experiments/runs/20261015T083449Z-c36f197c/responses.jsonl:4) | 1 | True | Not complete | Not complete | GENERATION_FAILURE | False |
| 20261015T083449Z-c36f197c | [phylo_distanz](/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/experiments/runs/20261015T083449Z-c36f197c/responses.jsonl:6) | 1 | True | Not complete | Not complete | GENERATION_FAILURE | False |
| 20261015T083449Z-c36f197c | [phylo_verwandtschaft](/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/experiments/runs/20261015T083449Z-c36f197c/responses.jsonl:7) | 1 | True | Not complete | Not complete | GENERATION_FAILURE | False |
| 20261015T083449Z-c36f197c | [transkription](/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/experiments/runs/20261015T083449Z-c36f197c/responses.jsonl:1) | 1 | True | Not complete | Not complete | GENERATION_FAILURE | False |
| 20261015T083449Z-c36f197c | [translation](/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/experiments/runs/20261015T083449Z-c36f197c/responses.jsonl:3) | 1 | True | Not complete | Not complete | GENERATION_FAILURE | False |
| 20261015T091903Z-b6a13494 | [alignment](/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/experiments/runs/20261015T091903Z-b6a13494/responses.jsonl:5) | 1 | True | Incorrect | Valid | INCOMPLETE_EXPLANATION, ARITHMETIC_ERROR, SCIENTIFIC_CLAIM_ERROR | True |
| 20261015T091903Z-b6a13494 | [hamming](/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/experiments/runs/20261015T091903Z-b6a13494/responses.jsonl:2) | 1 | True | Correct | Valid | none observed | False |
| 20261015T091903Z-b6a13494 | [motivsuche](/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/experiments/runs/20261015T091903Z-b6a13494/responses.jsonl:4) | 1 | True | Incorrect | Valid | SEQUENCE_MANIPULATION_ERROR, SCIENTIFIC_CLAIM_ERROR | False |
| 20261015T091903Z-b6a13494 | [phylo_distanz](/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/experiments/runs/20261015T091903Z-b6a13494/responses.jsonl:6) | 1 | True | Incorrect | Valid | ARITHMETIC_ERROR, PROCEDURAL_ERROR, SCIENTIFIC_CLAIM_ERROR | False |
| 20261015T091903Z-b6a13494 | [phylo_verwandtschaft](/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/experiments/runs/20261015T091903Z-b6a13494/responses.jsonl:7) | 1 | True | Incorrect | Valid | FINAL_ANSWER_INCONSISTENCY, CONCEPTUAL_ERROR, SCIENTIFIC_CLAIM_ERROR | True |
| 20261015T091903Z-b6a13494 | [transkription](/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/experiments/runs/20261015T091903Z-b6a13494/responses.jsonl:1) | 1 | True | Incorrect | Valid | CONCEPTUAL_ERROR, SCIENTIFIC_CLAIM_ERROR, UNDETERMINED | True |
| 20261015T091903Z-b6a13494 | [translation](/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/experiments/runs/20261015T091903Z-b6a13494/responses.jsonl:3) | 1 | True | Incorrect | Valid | SEQUENCE_MANIPULATION_ERROR, SCIENTIFIC_CLAIM_ERROR, FINAL_ANSWER_INCONSISTENCY | False |
| qwen3_14b_screening_no_thinking | [alignment](/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/experiments/runs/qwen3_14b_screening_no_thinking/responses.jsonl:5) | 1 | True | Incorrect | Schema violation | OUTPUT_FORMAT_ERROR, TASK_STRUCTURE_ERROR, INCOMPLETE_EXPLANATION, SCIENTIFIC_CLAIM_ERROR, UNDETERMINED | True |
| qwen3_14b_screening_no_thinking | [hamming](/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/experiments/runs/qwen3_14b_screening_no_thinking/responses.jsonl:2) | 1 | True | Correct | Valid | none observed | False |
| qwen3_14b_screening_no_thinking | [motivsuche](/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/experiments/runs/qwen3_14b_screening_no_thinking/responses.jsonl:4) | 1 | True | Incorrect | Valid | SEQUENCE_MANIPULATION_ERROR, SCIENTIFIC_CLAIM_ERROR | False |
| qwen3_14b_screening_no_thinking | [phylo_distanz](/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/experiments/runs/qwen3_14b_screening_no_thinking/responses.jsonl:6) | 1 | True | Correct | Invalid JSON | OUTPUT_FORMAT_ERROR | False |
| qwen3_14b_screening_no_thinking | [phylo_verwandtschaft](/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/experiments/runs/qwen3_14b_screening_no_thinking/responses.jsonl:7) | 1 | True | Incorrect | Valid | FINAL_ANSWER_INCONSISTENCY | False |
| qwen3_14b_screening_no_thinking | [transkription](/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/experiments/runs/qwen3_14b_screening_no_thinking/responses.jsonl:1) | 1 | True | Incorrect | Valid | CONCEPTUAL_ERROR, SCIENTIFIC_CLAIM_ERROR | True |
| qwen3_14b_screening_no_thinking | [translation](/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/experiments/runs/qwen3_14b_screening_no_thinking/responses.jsonl:3) | 1 | True | Incorrect | Valid | SEQUENCE_MANIPULATION_ERROR, SCIENTIFIC_CLAIM_ERROR, FINAL_ANSWER_INCONSISTENCY | False |
| qwen3_14b_screening_thinking_bounded | [alignment](/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/experiments/runs/qwen3_14b_screening_thinking_bounded/responses.jsonl:5) | 1 | True | Incorrect | Schema violation | OUTPUT_FORMAT_ERROR, TASK_STRUCTURE_ERROR, INCOMPLETE_EXPLANATION, ARITHMETIC_ERROR, SCIENTIFIC_CLAIM_ERROR | True |
| qwen3_14b_screening_thinking_bounded | [hamming](/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/experiments/runs/qwen3_14b_screening_thinking_bounded/responses.jsonl:2) | 1 | True | Correct | Valid | none observed | False |
| qwen3_14b_screening_thinking_bounded | [motivsuche](/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/experiments/runs/qwen3_14b_screening_thinking_bounded/responses.jsonl:4) | 1 | True | Correct | Valid | SCIENTIFIC_CLAIM_ERROR, PROCEDURAL_ERROR | False |
| qwen3_14b_screening_thinking_bounded | [phylo_distanz](/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/experiments/runs/qwen3_14b_screening_thinking_bounded/responses.jsonl:6) | 1 | True | Correct | Invalid JSON | OUTPUT_FORMAT_ERROR | False |
| qwen3_14b_screening_thinking_bounded | [phylo_verwandtschaft](/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/experiments/runs/qwen3_14b_screening_thinking_bounded/responses.jsonl:7) | 1 | True | Correct | Valid | UNDETERMINED | True |
| qwen3_14b_screening_thinking_bounded | [transkription](/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/experiments/runs/qwen3_14b_screening_thinking_bounded/responses.jsonl:1) | 1 | True | Incorrect | Valid | CONCEPTUAL_ERROR, SCIENTIFIC_CLAIM_ERROR | True |
| qwen3_14b_screening_thinking_bounded | [translation](/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/experiments/runs/qwen3_14b_screening_thinking_bounded/responses.jsonl:3) | 1 | True | Incorrect | Valid | FINAL_ANSWER_INCONSISTENCY, SEQUENCE_MANIPULATION_ERROR | False |
| qwen3_8b_run3_thinking | [alignment](/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/experiments/runs/qwen3_8b_run3_thinking/retry_backup/before_budget_repair/responses.jsonl:5) | 1 | False | Not complete | Not complete | GENERATION_FAILURE | False |
| qwen3_8b_run3_thinking | [alignment](/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/experiments/runs/qwen3_8b_run3_thinking/retry_attempts/alignment-5ff45ef7446eb52e/attempt_2/response.json) | 2 | False | Not complete | Not complete | GENERATION_FAILURE | False |
| qwen3_8b_run3_thinking | [alignment](/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/experiments/runs/qwen3_8b_run3_thinking/retry_attempts/alignment-5ff45ef7446eb52e/attempt_3/response.json) | 3 | True | Not complete | Not complete | GENERATION_FAILURE | False |
| qwen3_8b_run3_thinking | [hamming](/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/experiments/runs/qwen3_8b_run3_thinking/retry_backup/before_budget_repair/responses.jsonl:2) | 1 | True | Correct | Valid | none observed | False |
| qwen3_8b_run3_thinking | [motivsuche](/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/experiments/runs/qwen3_8b_run3_thinking/retry_backup/before_budget_repair/responses.jsonl:4) | 1 | True | Correct | Valid | SCIENTIFIC_CLAIM_ERROR, PROCEDURAL_ERROR | False |
| qwen3_8b_run3_thinking | [phylo_distanz](/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/experiments/runs/qwen3_8b_run3_thinking/retry_backup/before_budget_repair/responses.jsonl:6) | 1 | False | Not complete | Not complete | GENERATION_FAILURE | False |
| qwen3_8b_run3_thinking | [phylo_distanz](/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/experiments/runs/qwen3_8b_run3_thinking/retry_attempts/phylo_distanz-19cda1e476ea53b3/attempt_2/response.json) | 2 | True | Correct | Valid | none observed | False |
| qwen3_8b_run3_thinking | [phylo_verwandtschaft](/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/experiments/runs/qwen3_8b_run3_thinking/retry_backup/before_budget_repair/responses.jsonl:7) | 1 | True | Correct | Valid | none observed | False |
| qwen3_8b_run3_thinking | [transkription](/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/experiments/runs/qwen3_8b_run3_thinking/retry_backup/before_budget_repair/responses.jsonl:1) | 1 | False | Not complete | Not complete | GENERATION_FAILURE | False |
| qwen3_8b_run3_thinking | [transkription](/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/experiments/runs/qwen3_8b_run3_thinking/retry_attempts/transkription-187c0c81777b3340/attempt_2/response.json) | 2 | False | Not complete | Not complete | GENERATION_FAILURE | False |
| qwen3_8b_run3_thinking | [transkription](/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/experiments/runs/qwen3_8b_run3_thinking/retry_attempts/transkription-187c0c81777b3340/attempt_3/response.json) | 3 | True | Not complete | Not complete | GENERATION_FAILURE | False |
| qwen3_8b_run3_thinking | [translation](/Users/luisaplasczymonka/Documents/Studium/HS26/04_NLP-Projekt/LLF-Bio-LLM/experiments/runs/qwen3_8b_run3_thinking/retry_backup/before_budget_repair/responses.jsonl:3) | 1 | True | Incorrect | Valid | SEQUENCE_MANIPULATION_ERROR, SCIENTIFIC_CLAIM_ERROR | False |

## Task-level findings and concrete examples

- **Distance:** both 14B runs put `3 + 6 + 9 + 8` (or reordered operands) in the numeric field. The unambiguous result is 26, equal to the reference; both are scientifically Correct and Invalid JSON. Run 2 instead explicitly states `3 + 8 + 8 = 24`; that sum is 19 and its path wrongly includes side leaf T15. The reference path is 3,6,9,8.
- **Translation:** bounded 14B lists the correct codons, which translate to `GHCELGLT`, but returns `GHCEGLLT`. This is a final-answer assembly/order inconsistency, not a judgement that its correct codon list is scientifically false. Run 2 and 14B OFF also return proteins inconsistent with their own stated codons; Run 3’s wrong codon list is internally consistent with its wrong protein and is not labeled final-answer inconsistency on that basis.
- **Motif:** Run 3 and bounded 14B both correctly return `[4]`, yet claim exhaustive window ranges ending at 23 and 24. The DNA has length 28 and motif length 4, giving 25 candidate starts. Scientific-claim/procedural labels concern the explicit explanation, independently of the correct final answer.
- **Relatedness:** 14B OFF explicitly concludes “The answer is null” while returning `T14`; Run 2 likewise concludes neither is closer while selecting `T14` and additionally calls terminal taxon T5 the root. Correct explanatory conclusions do not rescue the separate wrong final answer.
- **Alignment:** both 14B rows are structurally malformed; no missing gaps are invented. Run 2’s valid ungapped alignment has 3 matches and 5 mismatches, giving score 1 rather than 4. Bounded 14B’s own arithmetic would give 8−3−2=3 rather than its adjusted 4. Limited sufficiency flags cite RE-A4, not the mere presence of a wrong score.
- **Generation:** the six original uncontrolled Run 1 truncations and seven distinct Run 3 original/retry failures have no complete final answer. They receive GENERATION_FAILURE rather than scientific-error labels derived from private reasoning. Hamming responses are correct and show no observed error.

## Error frequencies: alternative primary cohorts

| Error type | Original-only cohort (35) | Repaired-active cohort (35) |
| --- | ---: | ---: |
| CONCEPTUAL_ERROR | 4 | 4 |
| PROCEDURAL_ERROR | 3 | 3 |
| ARITHMETIC_ERROR | 3 | 3 |
| SEQUENCE_MANIPULATION_ERROR | 6 | 6 |
| FINAL_ANSWER_INCONSISTENCY | 5 | 5 |
| SCIENTIFIC_CLAIM_ERROR | 15 | 15 |
| INCOMPLETE_EXPLANATION | 3 | 3 |
| OUTPUT_FORMAT_ERROR | 4 | 4 |
| TASK_STRUCTURE_ERROR | 2 | 2 |
| GENERATION_FAILURE | 9 | 8 |
| UNDETERMINED | 3 | 3 |

These are multi-label response frequencies. Provisional sufficiency/semantic interpretations are included and separately visible in evidence.provisional and manual_review_queue.csv. Do not interpret frequencies as observed latent cognitive causes or definitive rubric assessments.

## Uncertainty and manual adjudication

8 unique attempts require review. The queue identifies exact spans, justifications, source records and confidence. Particular uncertainties: mixed substitution/complement wording in Run 2 transcription; semantic conceptual/procedural taxonomy; the origin of unsupported alignment scores; provisional RE-A4 adequacy; and bounded 14B’s “evolutionary distances” wording in a tree with no branch lengths. The latter retains a correct topology answer with UNDETERMINED wording diagnosis, not an asserted false branch-length claim.

No final answer in this dataset required Not assessable: the two invalid numeric expressions were uniquely recoverable. The code and tests nevertheless explicitly handle ambiguous answers and unsafe expressions. Human review should compare provisional findings with any workbook annotations; no conflict is assumed merely from final-answer/rubric-label differences.

## Implications for model selection

14B OFF has 2/7 scientifically correct versus 1/7 strict success; bounded 14B has 4/7 scientifically correct versus 3/7 strict success. Format-aware recovery exposes success missed by the strict screening metric, but structurally malformed alignments remain scientifically incorrect. The larger model is not a demonstrated solution to systematic transcription, translation and alignment failures on these questions. Correct answers can still carry explicit explanation errors (motif windows), and wrong answers can coexist with correct intermediate evidence (translation and relatedness).

Seven tasks per configuration, reused questions, different runtimes/quantization/sampling, historical controls and selected Run 3 retries preclude statistical significance or a causal superiority claim. A larger task-balanced validation and human review of provisional diagnostics are appropriate before model selection; no model is automatically selected and the main study is not started.

## Files and reproduction

All new artifacts are in experiments/error_analysis/. No existing shared code is changed. analyze.py is the offline analysis module; build_observations.py reproduces evidence-bound prose observations; test_analysis.py exercises recovery, structural distinctions, scientific equivalence, deduplication, schemas and cohorts. Run `python3 experiments/error_analysis/build_observations.py`, then `python3 experiments/error_analysis/analyze.py`. Run focused tests with `python3 -m unittest discover -s experiments/error_analysis -p "test_*.py" -v`.

Required deliverables: [classification schema](classification_schema.json), [all response classifications](response_classifications.jsonl), [classification summaries](classification_summary.csv), [task comparisons](task_comparison.csv), [manual review queue](manual_review_queue.csv), and [preservation verification](preservation_verification.json). The per-response task links above open the original source records.

The first protected_source_hashes.json snapshot predates classification. preservation_verification.json checks all protected inputs again. response_inventory.json records canonical attempts, aliases and exclusions. source_manifest.json records analysis source/output hashes after generation. No network calls or backend inference functions are used.


## Automated validation results

139 tests passed (15 focused analysis tests plus 124 existing project tests). See test_results.json and test_results.txt for exact commands and output. All 40 records passed classification_schema.json validation, evidence-label consistency checks, canonical-attempt uniqueness, seven-task view checks, and stored-gold/input cross-checks.

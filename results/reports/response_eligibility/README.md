# Finalized response eligibility implementation report

Date: 2026-11-26, Europe/Zurich. Infrastructure version 1.1; eligibility policy
1.0; scientific rubric 2.0 and review schema 2.1 unchanged.

## Outcome

The new distribution contains only eligible responses: **352 responses, 68
exclusions and 704 expected LLM reviews**. Complete incorrect answers remain
eligible. Excluded responses receive no criterion assessments, unresolved status,
explanation label, scientific quality denominator, agreement slot or disagreement
review assignment. They remain in the private 420-record inventory and in the
attempted-task denominator of Response Completion Rate (RCR).

All 261 automated tests pass. The six variable-size packages and 431 preserved
source files passed verification. The previously issued frozen distribution is
byte-identical. Original responses, historical results, authoritative scientific
prompt, Excel template and three master workbooks were not changed by this task.
No scientific reviews, calibration, inference or main evaluation were performed.

## Eligibility and exclusion counts

Eligibility requires all of: evaluable stored answer, established Boolean final
answer correctness, and a nonempty original public explanation. Existing parsing
flags and stored evaluation metadata determine these facts; no response is
repaired, reparsed, rescored, regenerated or judged for explanation quality.

| Private alias | Model | Attempted | Eligible | Excluded | Expected reviews per judge | Both judges |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| candidate_01 | gpt-oss:120b | 140 | 140 | 0 | 140 | 280 |
| candidate_02 | qwen3.5:122b | 140 | 133 | 7 | 133 | 266 |
| candidate_03 | qwen3.5:9b-q4_K_M | 140 | 79 | 61 | 79 | 158 |
| Total | | 420 | 352 | 68 | 352 | 704 |

All **18 complete responses with incorrect final answers** remain eligible,
including a structurally invalid alignment conclusively evaluated as incorrect.
The evaluator's explanatory diagnostic for that rejection is not treated as
unavailable correctness. A regression test specifically covers this distinction.

Counts by type, expressed as eligible / excluded:

| Task type | gpt-oss-120b | qwen3.5-122b | qwen3.5-9b |
| --- | ---: | ---: | ---: |
| Transcription | 20 / 0 | 18 / 2 | 8 / 12 |
| Hamming distance | 20 / 0 | 20 / 0 | 16 / 4 |
| Translation | 20 / 0 | 19 / 1 | 7 / 13 |
| Motif search | 20 / 0 | 19 / 1 | 11 / 9 |
| Global alignment | 20 / 0 | 18 / 2 | 8 / 12 |
| Phylogenetic distance | 20 / 0 | 19 / 1 | 9 / 11 |
| Phylogenetic relatedness | 20 / 0 | 20 / 0 | 20 / 0 |

Machine-readable table: [eligibility_by_model_and_task_type.csv](eligibility_by_model_and_task_type.csv).

## Exclusion reasons and provenance

The private artifact
`results/reviews/rubric_v2_standalone_v1_1/private/response_eligibility.jsonl`
contains exactly 420 unique candidate/task records. Each records candidate alias,
actual model, original grouped experiment and block run ID, original full task ID
and type, the three availability flags, eligibility Boolean, overlapping exclusion
reasons and original observed response/parsing failure metadata. It does not
assign any scientific assessment or classification to excluded records.

| Availability reason | gpt-oss-120b | qwen3.5-122b | qwen3.5-9b | Total |
| --- | ---: | ---: | ---: | ---: |
| Final answer unavailable or not evaluable | 0 | 7 | 61 | 68 |
| Final-answer correctness unavailable | 0 | 7 | 61 | 68 |
| Public explanation unavailable or empty | 0 | 7 | 61 | 68 |

These three reasons overlap on exactly the same 68 responses; **204 reason
occurrences represent 68 exclusions**, not 204. Every excluded original record
has `status="output_truncated"`, `done_reason="length"` and output usage 32,768
tokens. Stored error records identify token-limit truncation. No separate
formatting-only failure occurs among these selected records; the policy and
tests support formatting failures without inventing one in the data. Missing
failure metadata is preserved as absent, not replaced by a guessed cause.

The selected runs and neutral alias mapping are unchanged from the prior
distribution. All original full IDs are retained in the inventory; original
public explanation strings in eligible inputs match their source exactly.
Candidate model, answer correctness, exclusions and human selections appear only
in private researcher artifacts, never in judge packages.

## Human validation assignments and eligible workloads

The prior frozen sampling manifest remains untouched. Its seed 42, full
randomized order within each of seven categories, 14/21 selected full task IDs,
strata, nested definitions and unselected final workload decision are copied
exactly. The originally assigned IDs remain identical across all models. Only
response eligibility is applied afterward; no task is replaced or redrawn.

| Subset | Unique assigned IDs | Originally assigned records per human | gpt-oss-120b eligible | qwen3.5-122b eligible | qwen3.5-9b eligible | Eligible per human | Excluded |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10% | 14 | 42 | 14 | 14 | 10 | 38 | 4 |
| 15% | 21 | 63 | 21 | 21 | 15 | 57 | 6 |

The two human reviewers would independently review 38 or 57 eligible responses
each, depending on the researchers' later subset choice. Both subsets remain
available; neither is chosen here.

Eligible reviews **per human**, by task type:

| Task type | 10% gpt | 10% 122B | 10% 9B | 15% gpt | 15% 122B | 15% 9B |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Transcription | 2 | 2 | 2 | 3 | 3 | 3 |
| Hamming distance | 2 | 2 | 1 | 3 | 3 | 2 |
| Translation | 2 | 2 | 2 | 3 | 3 | 2 |
| Motif search | 2 | 2 | 1 | 3 | 3 | 1 |
| Global alignment | 2 | 2 | 0 | 3 | 3 | 1 |
| Phylogenetic distance | 2 | 2 | 2 | 3 | 3 | 3 |
| Phylogenetic relatedness | 2 | 2 | 2 | 3 | 3 | 3 |

The 10% assignment consequently contains no eligible 9B alignment explanation;
this is reported without replacement. The nested 15% assignment has one. Private
human inputs contain eligible responses only (38/57 rows); private manifests
retain all assigned/excluded membership. Machine-readable breakdown:
[human_validation_workloads.csv](human_validation_workloads.csv).

No actual human labels or agreement results have been calculated. Scientific
review import/aggregation and disagreement selection are restricted to each
trusted eligible task set. Future subset quality calculations can apply the
same central eligibility filter with the preserved selected IDs. Excluded
responses cannot be converted into incomplete criterion reviews to enter those
calculations. No disagreement sample was selected or adjudicated.

## Metrics and denominator handling

These answer/completion figures use existing stored correctness only. They are
not new model experiments and do not replace any historical benchmark summary.

| Model | RCR numerator / attempted denominator | RCR | Correct / eligible denominator | Scientific Answer Accuracy | Excluded from quality |
| --- | --- | ---: | --- | ---: | ---: |
| gpt-oss-120b | 140 / 140 | 100% | 134 / 140 | 95.7143% | 0 |
| qwen3.5-122b | 133 / 140 | 95% | 128 / 133 | 96.2406% | 7 |
| qwen3.5-9b | 79 / 140 | 56.4286% | 72 / 79 | 91.1392% | 61 |

RCR includes all attempted tasks in its denominator; its metadata explicitly
states zero denominator removals and the response exclusion count separately.
Scientific Answer Accuracy removes excluded responses before counting correct
and incorrect answers. Historical benchmark success/accuracy remains stored
unchanged under its original denominator definitions; those figures must not be
substituted for these completion-conditioned scientific metrics.

Rubric criteria, statuses and blank-first aggregation are unchanged. CAEER and
Strict CAEER reuse the existing helper exactly after filtering eligibility. Their
denominator remains answer-correct responses with a completed four-way
explanation classification. CAEER's numerator includes incorrect/mostly incorrect;
Strict includes only incorrect. Resolved manual flags and out-of-rubric errors
do not change criterion aggregation. Unresolved criteria of eligible responses
remain incomplete and excluded from completed-label denominators; response-level
exclusions never become such unresolved criteria.

No explanation classifications exist yet. Thus all judge-specific CAEER/Strict
CAEER values remain **null with denominator zero**, with explicit pending counts,
not reported as zero-error scientific findings. Future metrics are calculated
from revalidated imported criterion records and the shared deterministic
aggregator, separately by judge. No caller-supplied unchecked overall labels are
accepted by the command. Researcher confirmation/adjudication remains separate.

Every metric records numerator, denominator, excluded-response count, population
description and relevant pending counts. See
[completion_conditioned_metrics.json](completion_conditioned_metrics.json).
Scientific quality is **conditional on successful response completion**. Different
completion rates and eligible task compositions can create selection bias;
interpret quality with RCR, without presenting it as unconditional benchmark
performance or implying a matched eligible task set across models.

## Versioned packages and hashes

New root: `results/reviews/rubric_v2_standalone_v1_1`.

The old `results/reviews/rubric_v2_standalone` is unchanged and superseded for
this experiment. No old package, sampling file, manifest, review record or hash
was rewritten. New package/experiment schema 1.1 records eligibility policy 1.0,
the source previous-manifest and sampling hashes, candidate-specific eligible/
excluded IDs, private inventory hashes, variable task counts/order and current
implementation hashes. The shared 140-record reference artifact is byte-identical
to the previous distribution.

For the same candidate, both judge slots have identical scientific instructions,
rubric, references, inputs, output schema, operational instructions and task order.
Only slot/package identity in the manifest differs. Individual package content
hashes (SHA-256 over canonical frozen-file inventories):

| Package | Expected reviews | Content SHA-256 |
| --- | ---: | --- |
| judge_a/candidate_01 | 140 | `7011f24bb05269dfc2332408661764a006964f7cf4381c9fc442e208fea6b32e` |
| judge_b/candidate_01 | 140 | `7011f24bb05269dfc2332408661764a006964f7cf4381c9fc442e208fea6b32e` |
| judge_a/candidate_02 | 133 | `11299d86f854452e3ac7f1264db4880dd7d16ebe853b5cce28d65a4999774505` |
| judge_b/candidate_02 | 133 | `11299d86f854452e3ac7f1264db4880dd7d16ebe853b5cce28d65a4999774505` |
| judge_a/candidate_03 | 79 | `edbcf23dfce3a15da14a44b08ded3392b581d82de6c940153a0fafc04250de82` |
| judge_b/candidate_03 | 79 | `edbcf23dfce3a15da14a44b08ded3392b581d82de6c940153a0fafc04250de82` |

Exact individual manifest hashes and every file hash are in the new private
experiment manifest and package manifests; the complete verification result is
[distribution_check.json](distribution_check.json). Package sizes may differ
between candidates and must not be forced to 140. Completion, batching,
validation and trusted import count only supplied eligible IDs, even though the
shared reference artifact contains all 140 tasks. Excluded IDs are neither
missing nor incomplete reviews; an attempted submitted review for an unassigned
ID is invalid and retained for inspection, never persisted as a valid assessment.

Judge-facing files retain only the five allowed candidate fields; no correctness,
model identity, exclusion reasons or human selection leaks through JSONL or XLSX.
Clean values-only Excel input correspondence and stored-part checks pass. These
are new `.xlsx` inputs; no `.xlsm` was written. Review outputs are empty.

## Implementation changes

- Added `llm_experiments/judge_eligibility.py`: response availability policy,
  overlapping-reason inventory/summary and existing-sample workload filtering.
- Added `llm_experiments/judge_metrics.py`: response-completion-conditioned
  Answer Accuracy/RCR and eligibility-filtered reuse of existing CAEER helpers.
- Added `llm_experiments/judge_standalone_config.v1.1.json`: explicit policy
  version and immutable prior sampling source; old configuration retained.
- Updated `judge_standalone.py`: private 420-record inventory, eligible-only
  candidate inputs, unchanged sample assignments with filtered human inputs,
  variable package counts/order and new provenance/freeze metadata.
- Updated `judge_review_runtime.py`: shared-reference supersets, strict nonempty
  supplied explanations, schema 1.1 package support and candidate-specific
  expected review inventories. Review schema/status definitions unchanged.
- Updated `judge_import.py`: privately verified eligible task sets, eligibility
  inventory/hash checks, filtering of later disagreement cases and trusted
  `metrics` command. Invalid/excluded attempted reviews remain diagnostic raw
  records, not scientific assessments.
- Updated `scripts/build_blinded_judge_inputs.mjs`: empty JSONL inputs supported
  without fabricated rows; existing values-only authoring preserved.
- Updated operational instructions, standalone/methodology docs, README and
  added [response eligibility documentation](../../../docs/response_eligibility.md).
- Added `tests/test_judge_eligibility.py` and adapted standalone distribution
  integration tests to eligible subsets instead of equal 140-row candidate sets.

The template had been saved by its owner between tasks, changing its binary hash
to `2b72c1adaa35fd87d80490b9c9b67ca9cbe339ccb3b9b43cd5a30ea6c96de729`.
Extraction comparison showed **only derived source metadata changed**: criteria,
descriptions, applicability, statuses, methodology, aggregation and metric
formulas are identical. Only the derived catalog's source hash was synchronized;
the prior catalog is retained as `rubric_before_hash_sync.json`. The authoritative
workbook was not written. The three master criterion sheets currently match that
source; their synchronization was performed outside this implementation. Future
master synchronization remains a manual researcher responsibility.

## Tests and preservation

`python3 -m unittest discover -s tests`: **261 passed**, 44.200 seconds.
This includes the 246 prior tests plus 15 eligibility/metric/distribution tests.
Review-processing decisions are synthetic fixtures only.

Covered behavior includes all three availability requirements, complete incorrect
answers, overlapping reasons, no private-reasoning reconstruction, no invented
failure metadata, conclusive alignment rejection, variable package sizes,
shared-reference supersets, assigned-task completion, rejected excluded reviews,
eligibility before CAEER/Strict CAEER/Answer Accuracy/RCR, unresolved eligible
assessments, preserved human sample selections, filtered per-type workloads,
identical judge inputs and absence of prohibited fields. Existing scientific
solver, rubric, aggregation, raw preservation, import and generation regressions
continue to pass.

Verification checked all six packages and **431 preserved files**, including the
entire previously issued distribution, original run files, dataset artifacts,
scientific prompt, authoritative template and current master workbooks. No
changes were detected. Additional protected-source and old-distribution byte/hash
baselines are retained in this report directory. Original response/history data
remain unchanged. No scientific reviews, calibration, inference, disagreement
sample or model choice was performed.

## Commands

From the repository root; output paths must be fresh:

```sh
# Reproduce without overwriting either issued distribution.
python3 -m llm_experiments.judge_standalone --output results/reviews/rubric_v2_standalone_v1_1_reproduction

# Verify the current distribution and preserved source hashes.
python3 -m llm_experiments.judge_import verify --experiment results/reviews/rubric_v2_standalone_v1_1 --output /NEW/PRIVATE/PATH/distribution_check.json

# Stored-answer/completion metrics now; no invented explanation ratings.
python3 -m llm_experiments.judge_import metrics --experiment results/reviews/rubric_v2_standalone_v1_1 --output /NEW/PRIVATE/PATH/metrics.json

# Later, after authorized reviews and trusted import, add actual validated labels.
python3 -m llm_experiments.judge_import metrics --experiment results/reviews/rubric_v2_standalone_v1_1 --imported /PRIVATE/PATH/IMPORT_A /PRIVATE/PATH/IMPORT_B --output /NEW/PRIVATE/PATH/metrics_after_reviews.json

python3 -m unittest discover -s tests
```

Within exactly one assigned package copy:

```sh
python3 tools/validate_reviews.py verify-package
python3 tools/validate_reviews.py next-batch
python3 tools/validate_reviews.py completion --report review_outputs/completion.json
```

See [the operating guide](../../../docs/standalone_judge_review.md) for batch
submission, validation, persistence/resumption, trusted import, aggregation and
safe Excel-ready export. Each fresh isolated Codex chat receives only its own
individual package, never the parent directory or private manifests.

## Limitations and technical smoke-test readiness

The response eligibility decision is implemented and no longer pending.
Scientific rules and prompt remain unchanged. Structure/hash validation cannot
determine whether scientific judgments are correct. Completion-conditioned
metrics can be biased by differential exclusions, and original matched task
assignments do not imply matched eligible model samples. No sample was redrawn
to compensate. Human validation has 38/57 eligible responses per reviewer rather
than the original nominal 42/63.

The old frozen distribution remains usable as a historical artifact with its
vendored utilities, but is not eligible for this experiment's updated trusted
pipeline: its older implementation hashes and all-record review set are not
silently reinterpreted. Use the new distribution. XLSX archive internals may
differ across rebuilds while scientific values match; hashes freeze each issued
build and both judges receive identical copies within it.

The new infrastructure is ready for the researcher-controlled **technical smoke
test** using eligible responses, once the two different Codex judge models and
isolated chat access are configured. The real Codex smoke test remains pending.
The main evaluation has not begun and is not declared ready until judge
configuration and the smoke test are complete. Native transfer of actual review
records into macro-enabled master copies remains a controlled manual step; only
validated import-ready intermediates are provided, without a new native Excel
compatibility claim.

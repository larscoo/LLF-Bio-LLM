# Response eligibility for scientific explanation evaluation

Eligibility policy v1.0 is the researchers' finalized availability decision.
Standalone infrastructure v1.1 applies it before constructing candidate inputs,
human workloads, scientific assessments and quality calculations.

A response is eligible if its stored final answer is evaluable, its stored
correctness is established, and its public explanation is nonempty. Both correct
and incorrect answers qualify. The implementation uses existing JSON/format/
answer-schema flags and stored Boolean correctness; existing evaluator case
metadata is checked for consistency where present. No new model output parsing,
scientific answer scoring or explanation-quality heuristic is used. In particular,
a scientifically invalid alignment with a conclusive stored `falsch`/false result
is an incorrect **eligible** answer, even when a diagnostic explains the rejection.

Responses failing any requirement are excluded. Multiple reasons may apply to
one record. Exclusion is at response level: it never assigns Incorrect, Missing,
Not applicable, null/unresolved criterion statuses or explanation classifications.
The original task ID and response bytes are preserved in the original experiment;
the private inventory records exclusion separately. Private reasoning is never
used to reconstruct a public explanation.

| Model | Attempted | Eligible | Excluded | Reviews for two judges | RCR | Scientific Answer Accuracy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| gpt-oss-120b | 140 | 140 | 0 | 280 | 100% | 134/140 = 95.7143% |
| qwen3.5-122b | 140 | 133 | 7 | 266 | 95% | 128/133 = 96.2406% |
| qwen3.5-9b | 140 | 79 | 61 | 158 | 56.4286% | 72/79 = 91.1392% |
| Total | 420 | 352 | 68 | 704 | — | — |

All 68 exclusions in these sources record `output_truncated` with `done_reason`
`length`, and all three availability requirements fail. Formatting and other
failures are supported by the policy when present, but no additional unrecorded
failure cause is fabricated. Counts of overlapping reasons are not summed as
response counts.

## Issued distributions and blinding

Use `results/reviews/rubric_v2_standalone_v1_1`. The preceding
`results/reviews/rubric_v2_standalone` remains byte-identical as an immutable
historical preparation artifact; its 140-row packages are superseded for this
experiment. It is not silently migrated or relabelled. New package and experiment
manifests use schema/infrastructure 1.1, eligibility policy 1.0. Review schema 2.1,
Rubric 2.0, all criterion/status definitions and scientific prompt are unchanged.
The shared factual reference file is byte-identical to the previous distribution.

Each candidate's two judge packages have the same eligible IDs and exact public
explanation text. Different models may have different eligible task sets. Only
the private researcher inventory knows answer correctness, exclusion reasons,
model identities and original run IDs. Judge inputs retain the same five-field
allowlist and contain no excluded response records. Shared reference tasks not
present in the supplied candidate input must never be counted as missing reviews.
Both runtime and trusted import enforce the assigned eligible task set.

## Human validation

Seed 42, the original randomized per-type order, full selected IDs, seven strata
and nested 10%/15% assignments are copied from the previous frozen sampling
manifest. No task is replaced or redrawn. The originally assigned IDs remain the
same for every model; availability is applied to candidate responses afterward.

| Assignment | Original unique IDs | Originally assigned records per human | Eligible per model | Eligible total per human | Excluded |
| --- | ---: | ---: | --- | ---: | ---: |
| 10% | 14 | 42 | 14 / 14 / 10 | 38 | 4 |
| 15% | 21 | 63 | 21 / 21 / 15 | 57 | 6 |

Private manifests report the model/type breakdown and retain both included and
excluded sample membership. Only eligible responses appear in human review input
files. No excluded response may enter agreement, validation or later disagreement
review calculations. Neither sample size has been selected as the final workload.

## Metrics and denominators

**Response Completion Rate:** eligible responses / attempted candidate tasks.
All 140 attempted tasks enter each model's RCR denominator, including exclusions.
The metric explicitly reports zero removals from that denominator and the number
of ineligible responses excluded from scientific evaluation.

**Scientific Answer Accuracy:** stored correct answers / eligible responses.
Incorrect eligible answers remain in its denominator. No answer is rescored.
Historical benchmark scores and original summaries are unchanged and remain
separately identified; their all-attempted denominator is not this scientific
complete-response-conditioned denominator.

**CAEER and Strict CAEER:** the existing workbook-compatible helper and four-way
classification rules are unchanged. First remove ineligible responses. Then use
only answer-correct eligible responses with a completed four-way explanation
classification in the denominator. CAEER counts incorrect/mostly incorrect
explanations in its numerator; Strict CAEER counts only incorrect. An unresolved
criterion for an eligible response remains genuinely incomplete (`no status`) and
does not enter this denominator. With no completed reviews the values are null,
not zero-valued scientific findings. Judge-specific deterministic classifications
remain provisional until the researcher's confirmation/adjudication workflow.

Every metric reports its numerator, denominator and excluded-response count.
Pending classification counts remain separate. Future human subset calculations
can use the same eligibility filter with the preserved selected task IDs; no
outcome-based resampling is permitted. Scientific quality is conditional on
successful response completion and may therefore be affected by selection bias.
The eligible task composition can differ substantially across models. Interpret
quality jointly with RCR; do not present it as unconditional benchmark performance.

## Commands and remaining steps

The issued output directory already exists. To reproduce into a new directory:

```sh
python3 -m llm_experiments.judge_standalone --output results/reviews/rubric_v2_standalone_v1_1_reproduction
python3 -m llm_experiments.judge_import verify --experiment results/reviews/rubric_v2_standalone_v1_1 --output /NEW/PRIVATE/PATH/distribution_check.json
python3 -m llm_experiments.judge_import metrics --experiment results/reviews/rubric_v2_standalone_v1_1 --output /NEW/PRIVATE/PATH/metrics.json
python3 -m unittest discover -s tests
```

For completed returned review imports, add `--imported IMPORT_A IMPORT_B ...` to
the metrics command, using one current snapshot per package. It revalidates and
aggregates eligible imported reviews with trusted repository code; it does not
accept unchecked external overall labels or automatically adjudicate them.

Follow [the standalone operating guide](standalone_judge_review.md) for isolated
review, validation, import, aggregation and Excel-ready export. No scientific
reviews, calibration, inference or main evaluation were performed for this change.
Researchers still select two different judge models, set up isolated sessions,
and complete the technical smoke test. Master workbook synchronization remains
manual; the implementation never edits those workbooks. See the
[eligibility implementation report](../results/reports/response_eligibility/README.md)
for exact package hashes, workloads, preservation and test results.

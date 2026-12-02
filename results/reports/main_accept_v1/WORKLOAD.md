# Blinded human-review workload comparison — 2026-12-01

Counts only; no policy has been selected or approved. No human package or actual
private response mapping has been generated. This report contains no individual
response IDs, candidate/model-specific disagreement counts, individual ratings,
classification distributions, disagreement directions or scientific performance
metrics. Do not use technical or execution-evidence reports as blinded reviewer
materials.

The unit is a unique eligible candidate response, not an original task or a judge
record. There are 352 eligible responses reviewed by both judges. All numbers
pool candidates and judge assignments. Criterion rows are the full rubric row
workload for one independent human assessment of each selected response,
including any task-inapplicable rows; they are not counts of demonstrated errors.

## Fixed samples and selection groups

| Group | Unique responses | Human criterion rows |
|---|---|---|
| Predefined 10% validation | 38 | 246 |
| Predefined nested 15% validation | 57 | 370 |
| Binary disagreements | 20 | 161 |
| Ordinal disagreements | 35 | 288 |
| Criterion-level disagreements | 86 | 601 |
| Mandatory manual union | 9 | 58 |
| Criterion manual flags | 3 | 18 |
| Unresolved assessments | 0 | 0 |
| Incomplete scientific reviews | 0 | 0 |
| Additional scientific errors | 6 | 40 |

The immutable 10% sample comprises 14 original tasks (two per category), with
38 eligible responses and 246 criterion rows. The nested 15% sample comprises
21 original tasks (three per category), with 57 eligible responses and 370 rows.
These are the existing predefined samples, not fresh draws or simple percentages
of the 352 eligible response total. The pure sample extension adds 19 responses
and 124 criterion rows before overlap with mandatory/targeted cases.

Criterion disagreement means at least one different criterion status; there are
111 differing paired criterion statuses across the 86 affected responses.
Binary and ordinal comparisons require completed labels. Null statuses are
unresolved/manual cases rather than completed-label disagreements. They remain
supported by the unchanged infrastructure; none is present in these six imports.

There are 12 criterion manual-flag records on three unique responses, and nine
additional-scientific-error records on six unique responses. These two response
groups are disjoint here, so the mandatory manual union is nine responses. Repeated
flags/errors by judges do not become additional human assignments. These are
reviewers' recorded flags/claims awaiting human review, not adjudicated findings.

## Deduplicated policy scenarios

| Disagreement policy | 10% + mandatory: responses / criteria | 15% + mandatory: responses / criteria | Increment: responses / criteria |
|---|---|---|---|
| none | 46 / 298 | 64 / 416 | 18 / 118 |
| binary | 62 / 431 | 79 / 543 | 17 / 112 |
| ordinal | 75 / 542 | 91 / 645 | 16 / 103 |
| criterion | 117 / 801 | 130 / 886 | 13 / 85 |
| binary, ordinal | 75 / 542 | 91 / 645 | 16 / 103 |
| binary, criterion | 117 / 801 | 130 / 886 | 13 / 85 |
| ordinal, criterion | 117 / 801 | 130 / 886 | 13 / 85 |
| binary, ordinal, criterion | 117 / 801 | 130 / 886 | 13 / 85 |

Every scenario includes the applicable predefined validation sample and all
mandatory manual cases, even the `none` comparison baseline. The baseline is
included for planning and does not adopt `none` as the pending study policy.
No overlapping secondary human sample is activated.

In this dataset binary disagreements are a subset of ordinal disagreements,
which are a subset of criterion-level disagreements. Consequently binary+ordinal
has the ordinal workload; every union containing criterion has the criterion
workload. The all-three union adds no cases beyond criterion selection. These
are observed set relations, not a methodological substitution among policies.

## Overlaps

| Intersection | Unique responses |
|---|---|
| binary ∩ ordinal | 20 |
| binary ∩ criterion | 20 |
| binary ∩ manual | 3 |
| binary ∩ sample_10 | 2 |
| binary ∩ sample_15 | 3 |
| ordinal ∩ criterion | 35 |
| ordinal ∩ manual | 4 |
| ordinal ∩ sample_10 | 3 |
| ordinal ∩ sample_15 | 5 |
| criterion ∩ manual | 6 |
| criterion ∩ sample_10 | 10 |
| criterion ∩ sample_15 | 16 |
| manual ∩ sample_10 | 1 |
| manual ∩ sample_15 | 2 |
| sample_10 ∩ sample_15 | 38 |


The three-way binary/ordinal/criterion intersection contains 20 responses.

| Policy | 10% sample ∩ targeted/manual union | 15% sample ∩ targeted/manual union |
|---|---|---|
| none | 1 | 2 |
| binary | 2 | 4 |
| ordinal | 3 | 6 |
| criterion | 10 | 16 |
| binary, ordinal | 3 | 6 |
| binary, criterion | 10 | 16 |
| ordinal, criterion | 10 | 16 |
| binary, ordinal, criterion | 10 | 16 |

## Workload by task category

| Task category | 10% | 15% | Binary | Ordinal | Criterion | Mandatory manual |
|---|---|---|---|---|---|---|
| Transcription | 6 | 9 | 1 | 2 | 3 | 0 |
| Hamming distance | 5 | 8 | 0 | 0 | 2 | 0 |
| Translation | 6 | 8 | 0 | 0 | 0 | 0 |
| Motif search | 5 | 7 | 2 | 3 | 3 | 4 |
| Global alignment | 4 | 7 | 13 | 25 | 28 | 0 |
| Phylogenetic distance | 6 | 9 | 2 | 2 | 43 | 0 |
| Phylogenetic relatedness | 6 | 9 | 2 | 3 | 7 | 5 |

### Initial 10% plus mandatory and disagreement selection

| Task category | None baseline | Binary | Ordinal | Criterion / all-three union |
|---|---|---|---|---|
| Transcription | 6 | 7 | 8 | 8 |
| Hamming distance | 5 | 5 | 5 | 7 |
| Translation | 6 | 6 | 6 | 6 |
| Motif search | 9 | 10 | 10 | 10 |
| Global alignment | 4 | 16 | 27 | 30 |
| Phylogenetic distance | 6 | 8 | 8 | 43 |
| Phylogenetic relatedness | 10 | 10 | 11 | 13 |

### Nested 15% plus mandatory and disagreement selection

| Task category | None baseline | Binary | Ordinal | Criterion / all-three union |
|---|---|---|---|---|
| Transcription | 9 | 9 | 10 | 10 |
| Hamming distance | 8 | 8 | 8 | 10 |
| Translation | 8 | 8 | 8 | 8 |
| Motif search | 11 | 12 | 12 | 12 |
| Global alignment | 7 | 19 | 29 | 32 |
| Phylogenetic distance | 9 | 11 | 11 | 44 |
| Phylogenetic relatedness | 12 | 12 | 13 | 14 |

### Additional responses when extending the same policy to 15%

| Task category | None baseline | Binary | Ordinal | Criterion / all-three union |
|---|---|---|---|---|
| Transcription | 3 | 2 | 2 | 2 |
| Hamming distance | 3 | 3 | 3 | 3 |
| Translation | 2 | 2 | 2 | 2 |
| Motif search | 2 | 2 | 2 | 2 |
| Global alignment | 3 | 3 | 2 | 2 |
| Phylogenetic distance | 3 | 3 | 3 | 1 |
| Phylogenetic relatedness | 2 | 2 | 2 | 1 |

The machine-readable `verified/workload.json` also provides criterion-row totals
and category counts for all eight policy combinations and each extension delta.
No time estimate is inferred from response counts; case complexity and reviewer
work vary. Agree the policy and category-to-reviewer assignments explicitly.

## Extension and analysis preservation

If approved, extend the unchanged initial policy from its 10% package to the
nested 15% package using the existing incremental utility. Issue only responses
not already assigned, including those previously selected through disagreements
or mandatory flags. Preserve all prior ratings, notes, opaque IDs, unfinished
assignments and the append-only chain; do not request reassessment. Incremental
counts above are 15%-scenario minus 10%-scenario, not automatically 19.

Preserve the original 10% validation population as a separate analysis population.
Record the conditional extension reason (available time and disagreement workload),
keep the nested 15% and targeted populations identifiable privately, and do not
treat an operationally extended or targeted population as an independent random
replication. Review sample membership, selection reasons, identity and judge scores
stay out of the future public workbook/reference resources.

## Planning qualification

All six imports were independently technically authenticated before counts were
computed with the existing `sample_audit` and `select_responses` functions. No
production generation gate was overridden. Actual execution confirmation and
native Excel import acceptance remain separate blockers. The disagreement policy
and primary reviewer assignments still require explicit researcher approval.

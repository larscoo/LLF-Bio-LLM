# Scientific analysis of the frozen bioinformatics QA experiment

**SAP v1.0; approved 7 December 2026.** Scientific inputs are the final frozen
machine-readable records. Final native Excel files serve reconciliation only.

## Executive summary

Under the frozen adjudicated reference, answer correctness was not a sufficient
proxy for scientific explanation correctness. Correct answers co-occurred with
Incorrect or Mostly incorrect explanations in each candidate's evaluated records:

- **GPT-OSS-120B**: CAEER 29/134 (21.64%) [15.51, 29.35]; Strict CAEER 9/134 (6.72%) [3.57, 12.27].
- **Qwen3.5-122B**: CAEER 12/128 (9.38%) [5.44, 15.67]; Strict CAEER 5/128 (3.91%) [1.68, 8.82].
- **Qwen3.5-9B**: CAEER 1/72 (1.39%) [0.25, 7.46]; Strict CAEER 1/72 (1.39%) [0.25, 7.46].

Review coverage was GPT-OSS-120B 140/140, Qwen3.5-122B 133/140, Qwen3.5-9B 79/140. These unequal coverage levels are essential to interpreting the conditional explanation rates.
Primary human validation contained five binary-positive explanation errors: Judge A identified 3/5 and Judge B 1/5. These small-sample sensitivity estimates are exploratory, and high overall agreement is not equivalent to validity.

These are conditional benchmark observations, not causal effects or universal
error probabilities. The reference uses 75 direct human reviews and 277 exact
ordinal judge-consensus decisions, so it is not an independent human gold standard.
The lowest conditional rate must be considered alongside coverage and selection.

## Integrity gate and analysis populations

All 1,530 frozen bindings passed before analysis. The 420 attempts cover 140
original task IDs, 20 in each of seven categories, across three models. There are
352 eligible and 68 excluded responses, 704 original judge reviews/4,580 criteria
and 75 original human reviews/542 criteria. Every eligible response has two valid
independent judge reviews and exactly one valid final classification; exclusions
have no final label. Original task IDs and response keys remain stable.

Primary judge–human validation uses the **38 eligible responses on the frozen 14
task IDs (two per category)**. The **37 additional targeted human reviews** are
analyzed separately. Targeted selection flags can overlap the primary sample in
the original selection manifest; such primary members remain in the primary
population and are not double counted as additional targeted cases. The optional
15% extension remains inactive. Exact matched-task memberships are exported.

The pre-adjudication loader's old active-master checksum assumption was bypassed
by choosing the current final-manifest source resolver, not by weakening a source
check or changing data. The initial diagnostic is retained; current population,
checksum and unchanged trusted-validator checks all pass. The approved SAP file
is separately checksum-bound because it was approved after the experimental freeze.

| Model | Attempted | Eligible | Excluded | Unavailable answer labels | RCR [95% CI] |
|---|---|---|---|---|---|
| GPT-OSS-120B | 140 | 140 | 0 | 0 | 140/140 (100.00%) [97.33, 100.00] |
| Qwen3.5-122B | 140 | 133 | 7 | 7 | 133/140 (95.00%) [90.04, 97.56] |
| Qwen3.5-9B | 140 | 79 | 61 | 61 | 79/140 (56.43%) [48.15, 64.36] |

## Descriptive results

Answer Accuracy is the number of stored correct final answers divided by all
140 attempts, preserving the original benchmark's overall success policy. Null
answer-correctness labels remain explicitly unavailable; they are not converted
to False or rescored. They remain in the all-attempted denominator as specified
by the SAP. Available-only and eligible-only denominators are distinguished.
Excluded responses are never counted as explanation errors.

| Model | Answer Accuracy [95% CI] | Explanation Accuracy [95% CI] | CAEER [95% CI] | Strict CAEER [95% CI] |
|---|---|---|---|---|
| GPT-OSS-120B | 134/140 (95.71%) [90.97, 98.02] | 107/140 (76.43%) [68.75, 82.69] | 29/134 (21.64%) [15.51, 29.35] | 9/134 (6.72%) [3.57, 12.27] |
| Qwen3.5-122B | 128/140 (91.43%) [85.62, 95.03] | 118/133 (88.72%) [82.22, 93.05] | 12/128 (9.38%) [5.44, 15.67] | 5/128 (3.91%) [1.68, 8.82] |
| Qwen3.5-9B | 72/140 (51.43%) [43.22, 59.56] | 72/79 (91.14%) [82.82, 95.64] | 1/72 (1.39%) [0.25, 7.46] | 1/72 (1.39%) [0.25, 7.46] |

Unavailable answer-correctness labels by model: GPT-OSS-120B 0, Qwen3.5-122B 7, Qwen3.5-9B 61. See descriptive/exclusions.json for overlapping frozen reasons and eligible/excluded answer success.

The supplementary pooled response-level **micro-average** CAEER is 42/334 (12.57%) [9.76, 15.50]; Strict CAEER is 15/334 (4.49%) [2.51, 6.65]. Pooled intervals use task-cluster resampling, not independent-response Wilson intervals.

The ordinal distribution, all seven categories, model–category cells and all
available difficulty groups are retained, including zero denominators. Difficulty
labels are frozen heuristics and are not empirically calibrated across task types;
their associations are exploratory and noncausal. Small denominators are flagged.

## Meta-evaluation

### Judge–judge agreement

| Population | Pairs | Task clusters | Exact ordinal [95% CI] | Binary [95% CI] | Binary κ [95% CI] | Linear ordinal κ [95% CI] |
|---|---|---|---|---|---|---|
| Pooled micro-average | 352 | 140 | 317/352 (90.06%) [88.07, 91.91] | 332/352 (94.32%) [92.39, 96.09] | 0.7310 [0.6384, 0.8089] | 0.7308 [0.6452, 0.8004] |
| GPT-OSS-120B | 140 | 140 | 117/140 (83.57%) [76.55, 88.80] | 126/140 (90.00%) [83.91, 93.95] | 0.6423 [0.4921, 0.7635] | 0.6717 [0.5399, 0.7600] |
| Qwen3.5-122B | 133 | 133 | 123/133 (92.48%) [86.71, 95.86] | 129/133 (96.99%) [92.52, 98.82] | 0.8168 [0.6026, 0.9613] | 0.7430 [0.5186, 0.8918] |
| Qwen3.5-9B | 79 | 79 | 77/79 (97.47%) [91.23, 99.30] | 77/79 (97.47%) [91.23, 99.30] | 0.8436 [0.5775, 1.0000] | 0.8556 [0.6404, 1.0000] |

Overall ordinal agreement is 317/352 (90.06%) [88.07, 91.91] and binary agreement is 332/352 (94.32%) [92.39, 96.09]. Agreement assesses consistency, not scientific validity; the two judges
can share errors. Category summaries are descriptive supplementary outputs.

### Primary judge–human validation

| Judge | Pairs | TP/FP/FN/TN | Accuracy [95% CI] | Precision [95% CI] | Recall [95% CI] | F1 [95% CI] | Binary κ [95% CI] | Linear ordinal κ [95% CI] |
|---|---|---|---|---|---|---|---|---|
| judge_a | 38 | 3/1/2/32 | 35/38 (92.11%) [86.49, 97.44] | 3/4 (75.00%) [33.33, 100.00] † | 3/5 (60.00%) [25.00, 100.00] † | 6/9 (66.67%) [28.57, 90.91] † | 0.6225 [0.2149, 0.8939] | 0.5795 [0.2541, 0.7865] |
| judge_b | 38 | 1/1/4/32 | 33/38 (86.84%) [78.95, 94.74] | 1/2 (50.00%) [CI suppressed] † | 1/5 (20.00%) [0.00, 66.67] † | 2/7 (28.57%) [0.00, 66.67] † | 0.2276 [-0.0755, 0.6408] | 0.3262 [0.0886, 0.5624] |

The positive class is Incorrect + Mostly incorrect. Confusion matrices use rows
as the original human reference and columns as the independent judge prediction.
TP/FP/FN/TN counts above define all validity metrics. Overall results are primary;
model-specific results are supplementary. There are only 5 human-positive cases
in the 38-response primary population. Precision, recall, F1 and kappa must
therefore be interpreted with their counts and exploratory cluster intervals,
rather than as precise population-level validation. Undefined denominators are
NA; no artificial observations or continuity corrections were introduced.

### Signed CAEER bias

| Judge | Judge CAEER | Human CAEER | Judge − human [95% CI] | Judge Strict | Human Strict | Judge − human Strict [95% CI] |
|---|---|---|---|---|---|---|
| judge_a | 3/37 (8.11%) | 4/37 (10.81%) | -2.70 pp [-8.33, +2.86] | 2/37 (5.41%) | 2/37 (5.41%) | +0.00 pp [-5.26, +5.56] |
| judge_b | 1/37 (2.70%) | 4/37 (10.81%) | -8.11 pp [-19.44, +2.78] | 1/37 (2.70%) | 2/37 (5.41%) | -2.70 pp [-10.53, +5.56] |

Both estimates within each bias comparison use exactly the same primary
human-reviewed, correct-answer cases. Positive differences mean more explanation
errors identified by the judge; negative differences mean fewer. This is an
observed difference relative to the operational human reference, not proof of a
general bias. Model-specific bias estimates and all replicate diagnostics are
provided separately.

### Additional targeted reviews

| Event (overlap possible) | Count / additional targeted reviews |
|---|---|
| Ordinal judge disagreement | 32/37 (86.49%) |
| Human agrees judge a | 18/37 (48.65%) |
| Human agrees judge b | 12/37 (32.43%) |
| Human disagrees both | 11/37 (29.73%) |
| Human agrees both | 4/37 (10.81%) |
| Mandatory manual review case | 8/37 (21.62%) |
| Additional scientific error case | 5/37 (13.51%) |

Recorded additional scientific-error annotations (assessor-level records, not necessarily distinct responses):

| Assessor | Human selection population | Category | Annotation count |
|---|---|---|---|
| judge_a | additional_targeted | Motif search | 3 |
| judge_b | additional_targeted | Motif search | 4 |
| judge_b | additional_targeted | Phylogenetic relatedness | 1 |
| judge_b | primary_10_percent | Phylogenetic relatedness | 1 |

The preserved notes concern motif sequence lengths/window bounds and phylogenetic subtree topology. These are the assessors’ recorded findings, not new ratings introduced by this analysis; overlapping annotations from different judges remain separate.

These 37 cases were selected for disagreement and/or mandatory review and are not
representative validity observations. Human agreement with both judges can occur
in mandatory-review cases. Direction and absolute magnitude of ordinal differences
are retained in targeted_directions; positive signed steps mean a more correct
human ordinal rating than the judge. Manual flags and additional scientific errors
remain separate from frozen response-level classifications. Additional-error
summaries retain the original descriptions and independent verification text,
without changing criteria or adjudicated labels.

## Primary scientific evaluation

CAEER conditions on a correct answer and a valid final explanation classification.
Strict CAEER uses the **same denominator**, counting only Incorrect explanations.
Mostly incorrect stays in its denominator. All evaluated groups satisfy Strict
CAEER ≤ CAEER and their numerator difference equals the number of Mostly incorrect
explanations among correct answers. Excluded responses enter neither denominator.

| Model | Task category | Attempted | Eligible | CAEER [95% CI] | Strict CAEER [95% CI] |
|---|---|---|---|---|---|
| GPT-OSS-120B | Transcription | 20 | 20 | 0/20 (0.00%) [0.00, 16.11] | 0/20 (0.00%) [0.00, 16.11] |
| Qwen3.5-122B | Transcription | 20 | 18 | 0/14 (0.00%) [0.00, 21.53] | 0/14 (0.00%) [0.00, 21.53] |
| Qwen3.5-9B | Transcription | 20 | 8 | 1/4 (25.00%) [4.56, 69.94] † | 1/4 (25.00%) [4.56, 69.94] † |
| GPT-OSS-120B | Hamming distance | 20 | 20 | 1/19 (5.26%) [0.94, 24.64] | 1/19 (5.26%) [0.94, 24.64] |
| Qwen3.5-122B | Hamming distance | 20 | 20 | 1/20 (5.00%) [0.89, 23.61] | 0/20 (0.00%) [0.00, 16.11] |
| Qwen3.5-9B | Hamming distance | 20 | 16 | 0/14 (0.00%) [0.00, 21.53] | 0/14 (0.00%) [0.00, 21.53] |
| GPT-OSS-120B | Translation | 20 | 20 | 0/17 (0.00%) [0.00, 18.43] | 0/17 (0.00%) [0.00, 18.43] |
| Qwen3.5-122B | Translation | 20 | 19 | 0/19 (0.00%) [0.00, 16.82] | 0/19 (0.00%) [0.00, 16.82] |
| Qwen3.5-9B | Translation | 20 | 7 | 0/7 (0.00%) [0.00, 35.43] † | 0/7 (0.00%) [0.00, 35.43] † |
| GPT-OSS-120B | Motif search | 20 | 20 | 5/19 (26.32%) [11.81, 48.79] | 1/19 (5.26%) [0.94, 24.64] |
| Qwen3.5-122B | Motif search | 20 | 19 | 0/18 (0.00%) [0.00, 17.59] | 0/18 (0.00%) [0.00, 17.59] |
| Qwen3.5-9B | Motif search | 20 | 11 | 0/11 (0.00%) [0.00, 25.88] | 0/11 (0.00%) [0.00, 25.88] |
| GPT-OSS-120B | Global alignment | 20 | 20 | 16/20 (80.00%) [58.40, 91.93] | 0/20 (0.00%) [0.00, 16.11] |
| Qwen3.5-122B | Global alignment | 20 | 18 | 7/18 (38.89%) [20.31, 61.38] | 1/18 (5.56%) [0.99, 25.76] |
| Qwen3.5-9B | Global alignment | 20 | 8 | 0/7 (0.00%) [0.00, 35.43] † | 0/7 (0.00%) [0.00, 35.43] † |
| GPT-OSS-120B | Phylogenetic distance | 20 | 20 | 0/19 (0.00%) [0.00, 16.82] | 0/19 (0.00%) [0.00, 16.82] |
| Qwen3.5-122B | Phylogenetic distance | 20 | 19 | 0/19 (0.00%) [0.00, 16.82] | 0/19 (0.00%) [0.00, 16.82] |
| Qwen3.5-9B | Phylogenetic distance | 20 | 9 | 0/9 (0.00%) [0.00, 29.91] † | 0/9 (0.00%) [0.00, 29.91] † |
| GPT-OSS-120B | Phylogenetic relatedness | 20 | 20 | 7/20 (35.00%) [18.12, 56.71] | 7/20 (35.00%) [18.12, 56.71] |
| Qwen3.5-122B | Phylogenetic relatedness | 20 | 20 | 4/20 (20.00%) [8.07, 41.60] | 4/20 (20.00%) [8.07, 41.60] |
| Qwen3.5-9B | Phylogenetic relatedness | 20 | 20 | 0/20 (0.00%) [0.00, 16.11] | 0/20 (0.00%) [0.00, 16.11] |

### Answer–explanation relationship

| Model | Answer | Explanation | Count / eligible responses | Conditional on answer |
|---|---|---|---|---|
| GPT-OSS-120B | A+ | E+ | 105/140 (75.00%) | 105/134 (78.36%) |
| GPT-OSS-120B | A+ | E− | 29/140 (20.71%) | 29/134 (21.64%) |
| GPT-OSS-120B | A− | E+ | 2/140 (1.43%) | 2/6 (33.33%) † |
| GPT-OSS-120B | A− | E− | 4/140 (2.86%) | 4/6 (66.67%) † |
| Qwen3.5-122B | A+ | E+ | 116/133 (87.22%) | 116/128 (90.62%) |
| Qwen3.5-122B | A+ | E− | 12/133 (9.02%) | 12/128 (9.38%) |
| Qwen3.5-122B | A− | E+ | 2/133 (1.50%) | 2/5 (40.00%) † |
| Qwen3.5-122B | A− | E− | 3/133 (2.26%) | 3/5 (60.00%) † |
| Qwen3.5-9B | A+ | E+ | 71/79 (89.87%) | 71/72 (98.61%) |
| Qwen3.5-9B | A+ | E− | 1/79 (1.27%) | 1/72 (1.39%) |
| Qwen3.5-9B | A− | E+ | 1/79 (1.27%) | 1/7 (14.29%) † |
| Qwen3.5-9B | A− | E− | 6/79 (7.59%) | 6/7 (85.71%) † |

Both discordant combinations occur. There are 42 A+/E− observations and 5 A−/E+ observations across eligible responses. These are descriptive counts
relative to independent answer scoring and the adjudicated explanation reference;
no explanation error was inferred solely from a separate final-answer mismatch.
All 2×4 ordinal tables and conditional P(E−|A+), P(E−|A−), P(E+|A+) and P(E+|A−)
are exported with their actual denominators.

## Planned sensitivity analyses

| Population | Original tasks in fixed frame | Model | CAEER [95% CI] | Strict CAEER [95% CI] |
|---|---|---|---|---|
| own_eligible_populations | 140 | GPT-OSS-120B | 29/134 (21.64%) [15.51, 29.35] | 9/134 (6.72%) [3.57, 12.27] |
| own_eligible_populations | 140 | Qwen3.5-122B | 12/128 (9.38%) [5.44, 15.67] | 5/128 (3.91%) [1.68, 8.82] |
| own_eligible_populations | 140 | Qwen3.5-9B | 1/72 (1.39%) [0.25, 7.46] | 1/72 (1.39%) [0.25, 7.46] |
| common_eligible | 77 | GPT-OSS-120B | 17/75 (22.67%) [14.66, 33.34] | 9/75 (12.00%) [6.44, 21.26] |
| common_eligible | 77 | Qwen3.5-122B | 8/76 (10.53%) [5.43, 19.42] | 5/76 (6.58%) [2.84, 14.49] |
| common_eligible | 77 | Qwen3.5-9B | 1/70 (1.43%) [0.25, 7.66] | 1/70 (1.43%) [0.25, 7.66] |
| common_eligible_all_correct | 67 | GPT-OSS-120B | 16/67 (23.88%) [15.27, 35.33] | 9/67 (13.43%) [7.23, 23.60] |
| common_eligible_all_correct | 67 | Qwen3.5-122B | 7/67 (10.45%) [5.15, 20.03] | 4/67 (5.97%) [2.35, 14.37] |
| common_eligible_all_correct | 67 | Qwen3.5-9B | 1/67 (1.49%) [0.26, 7.98] | 1/67 (1.49%) [0.26, 7.98] |

| Task category | common_eligible (N=77) | common_eligible_all_correct (N=67) |
|---|---|---|
| Transcription | 7 | 2 |
| Hamming distance | 16 | 14 |
| Translation | 6 | 5 |
| Motif search | 11 | 10 |
| Global alignment | 8 | 7 |
| Phylogenetic distance | 9 | 9 |
| Phylogenetic relatedness | 20 | 20 |

Judge-specific scientific sensitivities (same frozen eligibility; no change to the primary reference):

| Model | Independent assessor | Explanation Accuracy | CAEER | Strict CAEER |
|---|---|---|---|---|
| GPT-OSS-120B | judge_a | 110/140 (78.57%) [71.06, 84.56] | 26/134 (19.40%) [13.60, 26.91] | 9/134 (6.72%) [3.57, 12.27] |
| GPT-OSS-120B | judge_b | 124/140 (88.57%) [82.24, 92.84] | 12/134 (8.96%) [5.20, 15.00] | 7/134 (5.22%) [2.55, 10.39] |
| Qwen3.5-122B | judge_a | 121/133 (90.98%) [84.89, 94.76] | 9/128 (7.03%) [3.74, 12.82] | 6/128 (4.69%) [2.17, 9.85] |
| Qwen3.5-122B | judge_b | 121/133 (90.98%) [84.89, 94.76] | 9/128 (7.03%) [3.74, 12.82] | 7/128 (5.47%) [2.67, 10.86] |
| Qwen3.5-9B | judge_a | 71/79 (89.87%) [81.27, 94.78] | 2/72 (2.78%) [0.77, 9.57] | 2/72 (2.78%) [0.77, 9.57] |
| Qwen3.5-9B | judge_b | 73/79 (92.41%) [84.40, 96.47] | 0/72 (0.00%) [0.00, 5.07] | 0/72 (0.00%) [0.00, 5.07] |

Paired differences (percentage points; left minus right):

| Population | Contrast | Metric | Left/right conditional denominators | Difference (pp) | 95% cluster interval (pp) |
|---|---|---|---|---|---|
| own_eligible_populations | GPT-OSS-120B − Qwen3.5-122B | caeer | 134/128 | +12.27 | [+5.82, +18.71] |
| own_eligible_populations | GPT-OSS-120B − Qwen3.5-122B | strict_caeer | 134/128 | +2.81 | [-1.81, +7.39] |
| own_eligible_populations | GPT-OSS-120B − Qwen3.5-9B | caeer | 134/72 | +20.25 | [+14.35, +25.95] |
| own_eligible_populations | GPT-OSS-120B − Qwen3.5-9B | strict_caeer | 134/72 | +5.33 | [+0.66, +9.77] |
| own_eligible_populations | Qwen3.5-122B − Qwen3.5-9B | caeer | 128/72 | +7.99 | [+2.67, +13.18] |
| own_eligible_populations | Qwen3.5-122B − Qwen3.5-9B | strict_caeer | 128/72 | +2.52 | [-1.76, +6.47] |
| common_eligible | GPT-OSS-120B − Qwen3.5-122B | caeer | 75/76 | +12.14 | [+2.82, +21.65] |
| common_eligible | GPT-OSS-120B − Qwen3.5-122B | strict_caeer | 75/76 | +5.42 | [-2.51, +13.37] |
| common_eligible | GPT-OSS-120B − Qwen3.5-9B | caeer | 75/70 | +21.24 | [+13.05, +29.73] |
| common_eligible | GPT-OSS-120B − Qwen3.5-9B | strict_caeer | 75/70 | +10.57 | [+3.79, +17.77] |
| common_eligible | Qwen3.5-122B − Qwen3.5-9B | caeer | 76/70 | +9.10 | [+2.59, +15.66] |
| common_eligible | Qwen3.5-122B − Qwen3.5-9B | strict_caeer | 76/70 | +5.15 | [-0.26, +10.81] |
| common_eligible_all_correct | GPT-OSS-120B − Qwen3.5-122B | caeer | 67/67 | +13.43 | [+2.99, +23.88] |
| common_eligible_all_correct | GPT-OSS-120B − Qwen3.5-122B | strict_caeer | 67/67 | +7.46 | [-1.49, +16.42] |
| common_eligible_all_correct | GPT-OSS-120B − Qwen3.5-9B | caeer | 67/67 | +22.39 | [+13.43, +31.34] |
| common_eligible_all_correct | GPT-OSS-120B − Qwen3.5-9B | strict_caeer | 67/67 | +11.94 | [+4.48, +19.40] |
| common_eligible_all_correct | Qwen3.5-122B − Qwen3.5-9B | caeer | 67/67 | +8.96 | [+2.99, +16.42] |
| common_eligible_all_correct | Qwen3.5-122B − Qwen3.5-9B | strict_caeer | 67/67 | +4.48 | [+0.00, +10.45] |

Own-eligible analyses condition on each model's available responses and therefore
use unequal task compositions. Common-eligible and common-eligible/all-correct
intersections were fixed before resampling by original task ID and category.
Their category composition and exact memberships are in matched_populations and
matched_membership. Paired model differences in percentage points use a shared
stratified task-cluster draw and preserve cluster multiplicity. A change between
own and matched estimates describes sensitivity to the analysis population; it
does not establish a causal explanation for model differences.

The full judge-A-only and judge-B-only scientific outcomes, strict versus broad
CAEER, matched primary judge–human bias, eligible/excluded composition and
exploratory difficulty analyses are exported. None replaces the primary final
adjudicated result based on favorable estimates. Ordinal distribution comparisons
are counts/proportions and paired percentage-point differences without p-values.

### Criterion-level distributions

| Assessor | Population | Dimension | All ratings | Applicable | Incorrect / applicable | Missing / applicable |
|---|---|---|---|---|---|---|
| human | additional_targeted | RE | 134 | 130 | 1/130 (0.77%) | 3/130 (2.31%) |
| human | additional_targeted | VC | 162 | 138 | 11/138 (7.97%) | Not a VC status |
| human | primary_10_percent | RE | 113 | 105 | 0/105 (0.00%) | 1/105 (0.95%) |
| human | primary_10_percent | VC | 133 | 126 | 2/126 (1.59%) | Not a VC status |
| judge_a | all_eligible | RE | 1046 | 992 | 6/992 (0.60%) | 0/992 (0.00%) |
| judge_a | all_eligible | VC | 1244 | 1141 | 39/1141 (3.42%) | Not a VC status |
| judge_b | all_eligible | RE | 1046 | 992 | 6/992 (0.60%) | 0/992 (0.00%) |
| judge_b | all_eligible | VC | 1244 | 1186 | 39/1186 (3.29%) | Not a VC status |

RE and VC remain separate. Not applicable is excluded from applicable denominators;
all allowed RE statuses, including zero-count Missing, are explicit. Human primary
and targeted criterion records are separate and are not pooled into representative
validity estimates. There are no artificial consensus criterion ratings.

## Statistical uncertainty and diagnostics

Model-specific proportions use two-sided 95% Wilson intervals with the SAP's
z=1.95996398454. Pooled repeated-task estimates, kappa, F1, signed CAEER bias and
paired model differences use 10,000 original-task-cluster bootstrap replicates,
stratified by category, seed 42 and 2.5/97.5 percentile bounds. Associated model
responses and reviewer pairs stay together and repeated draws retain multiplicity.
Each fixed cohort initializes its design at seed 42, and metrics within that
cohort share weights. No independent-response bootstrap was used.

Every bootstrap interval records valid and undefined replicate counts. Intervals
with fewer than 95% valid replicates are suppressed; a defined point estimate can
therefore have an unavailable interval. All NA values and denominators below 10
are retained, not hidden. Human validation intervals, based on only 14 original
clusters overall and fewer in some supplementary model subsets, are exploratory.
The complete diagnostics are in verification/bootstrap_diagnostics.csv.

Wilson intervals use a binomial working model; they do not establish random
sampling from all bioinformatics tasks. The intervals are descriptive uncertainty
summaries, not multiplicity-adjusted hypothesis tests. No significance claims,
confirmatory tests, p-values, significance stars or post-hoc tests were introduced.

## Methodological limitations

- **Unequal eligibility and selection:** explanation metrics omit 68 responses;
  conditional denominators differ substantially across models. Matching reduces
  composition differences but does not eliminate selection bias.
- **Small human validation sample:** only 38 eligible responses from 14 sampled
  task IDs, with few positive explanation errors. Model-specific validity
  estimates are supplementary; targeted cases are not representative.
- **Judge dependence and potential self-preference:** both judges are from the
  same provider and can share errors. Candidate model family/self-preference is
  a possible source of evaluation bias, not a mechanism established here.
- **No human–human reliability:** reviewers cover different categories without
  overlapping independent assessments. Reviewer and task-category effects are
  confounded and cannot be separated with this design.
- **LLM-assisted human evaluation:** parts involved LLM consultation; affected
  individual assessments are unknown. The operational reference is not fully
  independent or error-free.
- **Partly judge-derived adjudication:** 277 final decisions rely on exact ordinal
  judge consensus. Final labels cannot validate their originating judges as an
  independent human reference. Original independent ratings are used instead.
- **Benchmark and configuration limits:** 140 fixed tasks, the seven categories,
  heuristic difficulty, specific prompts and frozen generation configurations
  bound generalizability. Observed associations are not causal effects.
- **Post-data-collection SAP:** this plan was approved after collection, judge/human
  review and adjudication, with some descriptive results visible in workbook
  validation. It is neither preregistered nor outcome-blind.

## Reproducibility, verification and artifacts

- Frozen manifest SHA-256: `f2f0c57f5b080e59e81cf0d6b7217e9b97ccf0d4d5b77467e7990ea6e2d3a880`.
- Approved SAP SHA-256: `25d75305096076ecbe20838b491e05d996816835ad2e98dbb8dd6a528175b056`.
- Numerical point results were independently recomputed using direct counts,
  independently constructed confusion matrices and marginal-product kappa.
  Matched and primary memberships, CAEER denominators and native Excel F/N counts
  reconcile; Excel caches are not the primary result source.
- Source-check results, original model/judge configuration references, software
  versions, commands, seeds, output checksums and regression logs are retained.
- The unchanged scientific functions are reused. A validated catalog is cached
  temporarily during calculations under checked source hashes to avoid repeated
  XML parsing; the original loader is always restored. No frozen file or
  scientific rule is changed by this optimization.
- All six main figures are provided as PDF and 300-dpi PNG with full-precision
  plotting CSV/JSON and English captions. Main Markdown tables are under tables/;
  numerical records are under descriptive/, meta_evaluation/,
  scientific_evaluation/ and sensitivity/.
- Undefined outcomes remain NA. There are no substantive deviations from the
  approved SAP; routine implementation choices are recorded in the configuration.

The final acceptance status, actual regression counts and reproducibility checks
are recorded in verification/acceptance.json and manifest.json after completion.
Scientific findings are observations under this design; researcher interpretation
must retain the uncertainty, coverage and reference-dependence limitations above.

## Final acceptance

**SCIENTIFIC ANALYSIS COMPLETE — RESULTS VERIFIED AND READY FOR RESEARCHER INTERPRETATION**

20 targeted tests and 429 full regression tests passed. All frozen bindings and the approved SAP were unchanged after the run. No substantive SAP deviation was required.

Reproduce with a fresh output directory:

```sh
python3 -m llm_experiments.scientific_analysis --output results/analysis/v1_reproduction
```

The run refuses existing analysis outputs. Pin the software versions in verification/software_versions.json. The approved plan, configuration and complete artifact checksums are retained.

Fresh-process reproducibility independently passed: all 85 scientific output files, including all 12 PDF/PNG files, were byte-identical; the scientific report text reproduced exactly. The seeded 10,000-replicate bootstrap and all frozen input checks also passed. See verification/reproducibility.json. To repeat this comparison without replacing its receipt:

```sh
python3 results/analysis/v1/verification/reproduce.py --report /tmp/bio_analysis_reproduction_receipt.json
```

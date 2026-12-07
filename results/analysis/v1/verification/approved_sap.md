# Statistical Analysis Plan

**Project:** Explanation Correctness in LLM-Based Bioinformatics Question Answering\
**Version:** 1.0 --- Approved\
**Approval date:** 7 December 2026\
**Frozen baseline:** `results/reviews/consolidated/freeze_v1/dataset.v1.json`

## 1. Research objective

Does answer correctness imply scientific explanation correctness in LLM-based bioinformatics question answering?

The study assesses candidate answer performance, the reliability and validity of LLM-based explanation evaluation, and the relationship between answer correctness and scientific explanation correctness. CAEER is the primary outcome; Strict CAEER is a secondary sensitivity outcome.

## 2. Analysis populations

  Candidate        Attempted   Eligible   Excluded
  -------------- ----------- ---------- ----------
  GPT-OSS-120B           140        140          0
  Qwen3.5-122B           140        133          7
  Qwen3.5-9B             140         79         61
  Total                  420        352         68

The benchmark comprises 140 original task IDs, 20 in each of seven categories. The full population supports answer accuracy, coverage and exclusion analysis. Explanation outcomes are conditional on eligibility: a deterministically assessed final answer, public explanation and valid final explanation classification. Exclusions are not explanation errors.

The primary human validation sample comprises 14 original task IDs (two per category), selected by the frozen stratified 10% sampling procedure, yielding 42 attempted and 38 eligible responses. Use these 38 for primary judge--human validation. Analyze the remaining 37 targeted human reviews separately; do not pool them into representative validity estimates. The optional 15% extension was not activated. Verify membership against frozen manifests, not reconstructed sampling.

For secondary matched comparisons, intersect eligible original task IDs across all three models. For an additional CAEER sensitivity analysis, restrict that intersection to tasks correctly answered by all three models. Report actual sample sizes and category composition.

## 3. Classification and adjudication

Use frozen Rubric v2.0 and its deterministic aggregation rules. The ordered categories are Incorrect, Mostly incorrect, Mostly correct, Correct. The first two map to binary incorrect (positive class for judge validation); the latter two map to binary correct. Missing, unresolved and excluded response-level classifications are not binary classes.

Valid complete human assessments take precedence; otherwise exact ordinal agreement between the two judges determines the final classification. Unresolved disagreements without a valid human assessment require manual resolution. Excluded responses receive no final classification.

The frozen population contains 75 human-derived and 277 judge-consensus classifications, zero unresolved cases and 68 exclusions. Use final adjudicated classifications for scientific evaluation and original independent classifications for meta-evaluation. Do not treat the adjudicated reference as independent human ground truth.

## 4. Descriptive evaluation

-   **Answer Accuracy:** correct final answers / attempted tasks, preserving the original benchmark scoring policy for missing, malformed or unavailable answers. Report unavailable labels and their treatment explicitly; do not silently recode them. Report eligible-only answer accuracy separately.
-   **Review Coverage Rate (RCR):** eligible responses / attempted responses.
-   **Explanation Accuracy:** (Correct + Mostly correct final explanations) / valid final explanation classifications, irrespective of answer correctness.
-   **Ordinal distribution:** counts and proportions of all four final explanation categories.
-   **Exclusions:** counts by model, category, difficulty (where available) and frozen reason.

Report performance by model, task category and model--category combination. Do not regenerate excluded responses.

## 5. Meta-evaluation

### 5.1 Judge--judge agreement

Compare the original independent assessments on all 352 eligible responses. Report exact ordinal agreement, binary agreement, binary Cohen's kappa, linear weighted ordinal Cohen's kappa, and binary and ordinal confusion matrices. Report overall and per model; category summaries are descriptive. Agreement measures consistency, not validity.

### 5.2 Judge--human validity

Compare each judge separately against original human ratings on the primary 38-response sample. Report exact ordinal agreement, binary agreement, binary and linear weighted ordinal Cohen's kappa, binary accuracy, precision, recall, F1, and binary and ordinal confusion matrices. Overall results are primary; model-specific results are supplementary.

Incorrect and Mostly incorrect constitute the positive class. TP: both judge and human positive; FP: judge positive, human negative; FN: judge negative, human positive; TN: both negative.

-   Accuracy = (TP + TN) / N
-   Precision = TP / (TP + FP)
-   Recall = TP / (TP + FN)
-   F1 = 2TP / (2TP + FP + FN)

Undefined denominators yield NA, not zero.

### 5.3 Kappa

Use unweighted Cohen's kappa for binary ratings and linear agreement weights w(i,j) = 1 − \|i−j\|/3 for ordinal indices 0--3. Kappa = (observed weighted agreement − expected weighted agreement) / (1 − expected weighted agreement), using the respective marginal distributions. Interpret alongside observed agreement, prevalence and confusion matrices; do not rely solely on qualitative thresholds. Undefined kappa is NA.

### 5.4 CAEER bias

For each judge, compute CAEER(judge) − CAEER(human) in percentage points on exactly the same primary human-reviewed responses with correct final answers. Repeat for Strict CAEER. Positive differences indicate more errors identified by the judge; negative differences indicate fewer. This is an observed signed difference relative to the operational human reference, not proof of population-level bias.

### 5.5 Targeted reviews

Analyze the 37 additional targeted reviews separately: resolution of ordinal disagreements, agreement with each judge or neither, direction and magnitude of ordinal differences, manual flags and additional scientific errors. These results are conditional on selection and are not representative validity estimates.

## 6. Scientific evaluation

### 6.1 Primary outcome: CAEER

CAEER = P(E− \| A+) = number of correct final answers with Incorrect or Mostly incorrect explanations / number of correct final answers with any of the four valid final explanation classifications.

Use the adjudicated reference. Report by model, category and model--category combination. A pooled response-level estimate is supplementary and must be labeled a micro-average, not an equally weighted model average.

### 6.2 Secondary outcome: Strict CAEER

Strict CAEER = number of correct final answers with Incorrect explanations / number of correct final answers with any of the four valid final explanation classifications.

The denominator is identical to CAEER. Mostly incorrect remains in the denominator but not the numerator. Strict CAEER must be no greater than CAEER; their difference equals the proportion of correct answers with Mostly incorrect explanations.

### 6.3 Answer--explanation relationship

Report the 2 × 2 binary contingency table (A+/E+, A+/E−, A−/E+, A−/E−) with counts and proportions of eligible responses, and the 2 × 4 ordinal contingency table. Report P(E−\|A+), P(E−\|A−), P(E+\|A+) and P(E+\|A−) where estimable. A+/E− is the primary combination of interest; A−/E+ is also scientifically relevant.

### 6.4 Model comparisons

Compare Answer Accuracy, RCR, Explanation Accuracy, CAEER, Strict CAEER and ordinal distributions. Primary estimates use each model's own eligible population for explanation outcomes. Secondary comparisons use common eligible task IDs; additionally compare CAEER on common eligible tasks correctly answered by all models. Report CAEER and Strict CAEER differences in percentage points. Do not interpret lower conditional CAEER as automatically superior explanation ability when coverage differs.

### 6.5 Task categories and difficulty

Categories: transcription, Hamming distance, translation, motif search, global alignment, phylogenetic distance, phylogenetic relatedness. Report attempted and eligible counts, correct-answer denominators and explanation error counts. Do not exclude categories based on observed results. Difficulty analysis is exploratory and noncausal.

### 6.6 Criterion-level analysis

Analyze Required Explanation (RE) and Validity Check (VC) separately. For RE, report applicable coverage rating distributions including Missing; for VC, report Incorrect among applicable assessments. Exclude Not applicable from applicable denominators. Keep Judge A, Judge B and human ratings separate; distinguish primary and targeted human samples. Do not manufacture consensus criterion ratings from response-level adjudication. Summarize additional scientific errors qualitatively without altering frozen classifications.

## 7. Statistical methods

### 7.1 Reporting

Report integer numerators and denominators for all proportions, percentages generally to two decimal places, and full precision internally. Do not average rounded percentages. Report undefined metrics as NA. Flag estimates with fewer than 10 observations; for conditional rates use the actual conditional denominator.

### 7.2 Confidence intervals

Use two-sided 95% Wilson score intervals for model-specific Answer Accuracy, RCR, Explanation Accuracy, CAEER, Strict CAEER and observed agreement proportions where appropriate. With p = x/n and z = 1.95996398454, the interval is:

(p + z²/(2n) ± z sqrt\[p(1−p)/n + z²/(4n²)\]) / (1 + z²/n).

For n = 0 report NA. Zero observed errors do not imply zero underlying error probability. These intervals use a binomial working model and do not establish random sampling of all bioinformatics tasks. Do not use ordinary independent-observation Wilson intervals as primary uncertainty estimates for pooled repeated-task observations.

### 7.3 Task-cluster bootstrap

For pooled estimates, kappa, F1, CAEER bias and paired model differences where uncertainty intervals are calculated, use a stratified task-cluster bootstrap: 10,000 replicates, seed 42, two-sided 95% percentile intervals. Resample original task IDs with replacement within task category, preserving all associated model responses and paired reviewer ratings together, including multiplicities. Establish eligibility and matched populations before resampling; preserve the analysis-specific denominator definition. Report valid and undefined replicate counts; suppress intervals if fewer than 95% of replicates are valid. Human validation intervals based on 14 original task clusters are exploratory.

### 7.4 Undefined estimates and inference

No artificial observations or continuity corrections to force defined metrics. Report NA for zero CAEER denominator, undefined precision, recall, F1 or kappa. No confirmatory null-hypothesis significance tests. Emphasize descriptive estimates, effect sizes and uncertainty. Intervals are not multiplicity-adjusted significance tests.

## 8. Sensitivity analyses

1.  CAEER versus Strict CAEER.
2.  Explanation outcomes using Judge A alone.
3.  Explanation outcomes using Judge B alone.
4.  Judge-specific versus human-reference CAEER on matched primary human sample.
5.  Common eligible task comparisons.
6.  Common eligible and correctly answered task comparisons.
7.  Answer accuracy and task composition of eligible versus excluded responses.

Do not replace the primary adjudicated analysis based on favorable results.

## 9. Planned outputs

Main tables: (1) population and coverage; (2) model performance; (3) judge--judge agreement; (4) primary judge--human validity; (5) category-specific error rates.

Main figures: (1) Answer Accuracy and RCR by model; (2) stacked ordinal explanation distributions; (3) CAEER and Strict CAEER with 95% intervals; (4) answer--explanation contingency distributions; (5) CAEER by model and category; (6) judge--human confusion matrices.

Supplementary outputs: matched comparisons, targeted reviews, criterion-level distributions and sensitivity analyses. Show or reference sample sizes. Undefined estimates must not appear as zero. Generate all tables and figures reproducibly from frozen inputs.

## 10. Methodological limitations

-   Eligibility and selection bias: unequal coverage creates different analyzed task populations; matching reduces composition differences but does not eliminate selection bias.
-   Judge dependence: both judges originate from the same provider and may have correlated errors; potential self-preference or model-family bias must be considered.
-   Human reference: reviewers assessed different task categories without overlapping independent ratings; human--human reliability cannot be estimated and reviewer effects are confounded with category. Parts of human evaluation involved LLM consultation, limiting independence. Do not describe the reference as an error-free independent gold standard.
-   Adjudication: 75 responses received direct human assessment and 277 rely on judge consensus. Scientific outcomes are relative to this adjudicated reference.
-   Generalizability: results concern the evaluated benchmark, candidate configurations, prompts and generation settings.
-   Timing: this plan was developed after data collection, independent assessment, human review and adjudication. Some descriptive results were visible during workbook validation. It is a documented post-data-collection plan, not a preregistered or outcome-blind protocol.

## 11. Reproducibility and integrity

Verify frozen manifest checksums, stable task and response identifiers, and all population counts. Preserve original responses, eligibility, rubric, independent ratings and adjudicated classifications. Record software versions, seeds, analysis-specific denominators, undefined estimates and small samples. Produce machine-readable results and reproducible figures with a complete audit trail. Document and justify deviations separately; do not retrospectively modify frozen ratings or choose a more favorable primary metric.

## 12. Approval

Approved by the researcher on 7 December 2026, including CAEER as primary and Strict CAEER as sensitivity outcome, no confirmatory significance tests, Wilson and task-cluster bootstrap intervals, primary validation restricted to the 38 eligible sampled responses, and matched eligible and correct-answer comparisons.

Implementation settings retained from the proposed plan: linear ordinal kappa weights, 10,000 bootstrap replicates, seed 42, 95% valid-replicate threshold and small-sample flag below 10 observations. Amendments must be versioned and documented before affected analyses are executed.

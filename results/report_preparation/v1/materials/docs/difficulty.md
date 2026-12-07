# Difficulty v1.0, Rubric v1.1 and dataset schema v2

This document describes the preserved v1.1 dataset contract. New explanation
review preparation uses [Rubric v2.0](rubric_v2_judge_preparation.md), independently
of historical inference metadata. Dataset-generation defaults remain v1.1; v2.0
is explicitly selectable and is not an automatic migration of existing datasets.

The enriched dataset adds deterministic difficulty metadata and a shared
explanation rubric. These are transparent heuristic rules and evaluation
definitions, **not empirically validated measures**. No explanation evaluator,
LLM judgement, model-performance criterion, annotation pilot, or natural-language
reference explanation is introduced. The reference solvers are unchanged.

## Exact difficulty rules

`dataset_pipeline/properties.py` computes factual features through public solver
APIs. `dataset_pipeline/difficulty.py` sums integer components and assigns a
task-specific level. Every record has `difficulty` with `version: "1.0"`, `level`,
`score`, `components` and `features`, separate from the question and gold answer.

Below, **B(x; a, b)** is 0 when x <= a, 1 when a < x <= b, and 2 when x > b.
**I(condition)** is 1 when true, otherwise 0. Add all listed components once.
There is no randomness, percentile ranking, forced balance or model-performance
input in classification.

| Question type | Score components | Level thresholds |
| --- | --- | --- |
| `transkription` | B(sequence length; 18, 27) + I(template strand) + I(reversal required) | easy 0–1; medium 2; hard >=3 |
| `hamming` | B(sequence length; 18, 27) + B(mismatch count; 3, 10) + I(partially different) | easy 0–1; medium 2–3; hard >=4 |
| `translation` | B(processed codons; 4, 7) + I(frame >1) + I(first stop present) + I(early termination) + I(incomplete codon reached before termination) | easy 0–1; medium 2–3; hard >=4 |
| `motivsuche` | B(candidate windows; 16, 25) + I(motif length >=4) + I(occurrences >=3) + I(overlap present) + I(motif absent) | easy 0–1; medium 2–3; hard >=4 |
| `alignment` | B(n*m; 25, 49) + I(abs(n-m) >=2) + I(representative gaps >=2) + I(representative mismatches >=2) + I(multiple optima) + I(mismatch score < 2*gap score) | easy 0–2; medium 3–5; hard >=6 |
| `phylo_distanz` | I(taxa >=6) + B(path edges; 2, 4) + I(tree depth >=4) + I(internal path nodes >=3) | easy 0–2; medium 3–4; hard >=5 |
| `phylo_verwandtschaft` | I(taxa >=6) + I(tree depth >=4) + I(relevant internal nodes >=3) + I(MRCA depth separation >=2) + I(tie) | easy 0–1; medium 2–3; hard >=4 |

Feature definitions and limitations:

- Transcription: reversal is required for coding DNA written 3->5 or template
  DNA written 5->3. Reverse-complement transformation is required only for the
  latter, producing complementary RNA. Strand and orientation are retained as
  features, without extra scoring beyond the components above.
- Hamming: mismatch proportion is mismatch count divided by length, omitted
  for an empty input where it is undefined. Identical takes priority for empty
  sequences. Completely different means every position differs; partially
  different means strictly between zero and all positions. Proportion is
  descriptive, not another score term. All positions still require checking,
  including identical pairs; zero mismatches does not imply zero effort.
- Translation: `complete_codons_in_frame` counts all complete triplets from
  the specified start, including those after a stop. `processed_codons` counts
  codons visited by the solver, including its first stop. Stop positions are
  1-based nucleotide positions, with a separate 1-based codon index; null means
  no first stop. Early termination means a stop leaves any unprocessed RNA,
  even a partial codon. Terminal incomplete length is the full frame suffix's
  remainder modulo three. A tail is relevant to decoding only if reached before
  any stop. The score uses the relevant-tail feature, not unused RNA after a stop.
- Motifs: candidate windows = max(0, DNA length - motif length + 1). Overlap
  means consecutive sorted match positions differ by less than motif length.
  Establishing absence requires checking the sequence; absent is not
  automatically classified as easy.
- Alignment: n*m excludes initialized boundaries. Gaps count individual gap
  characters, not runs. Mismatches exclude gap columns. These counts describe
  the existing deterministic representative optimum, not minimum counts across
  all optima. They can depend on its tie rule, so solver source is hashed.
  Multiplicity is reliably counted through score-preserving DP paths, saturated
  at two; 2 means **at least two**, not an exact count. Every valid alignment
  corresponds to one monotone path. Tests compare with exhaustive small cases.
  The scoring-tradeoff component records when two gaps score better than a
  mismatch; the raw scores are also retained. Equally optimal alternatives
  remain acceptable regardless of the representative's counts.
- Trees: depth is maximum root-to-leaf edge count, not branch-length distance.
  Internal nodes have children; path internal nodes lie on the queried path,
  including its MRCA. `max_children` records branching structure descriptively.
  Relatedness relevant internal nodes are on the union of paths from A, B and C
  to their joint MRCA. MRCA separation is the absolute difference in root-based
  depths of MRCA(A,B) and MRCA(A,C); both lie on A's ancestor chain. A tie means
  the same MRCA, including ties in resolved binary trees. These features do not
  equate branch length with time or biological realism with difficulty.

Weights and cutoffs approximate operation/interpretation burden; they are
explicit methodological choices, not natural constants. Some features are
descriptive to avoid redundant contributions. Scores are not calibrated across
task categories. Report observed distributions, including zero-count levels,
without rebalancing. Their usefulness is an open question for the subsequent pilot.

## Shared machine-readable rubric

The active catalog is `dataset_pipeline/rubrics.v1.1.json`, with **46 criteria:
21 RE and 25 VC**. The reviewed corrected Markdown table is authoritative for
verbatim descriptions and applicability. RE coverage/verifiability and VC
scientific validity are independent. Final-answer evaluation is also independent.
No automatic scientific explanation assessment is implemented.

The full [v1.1 annotation guidelines and migration report](rubric_v1.1_migration.md)
cover the criterion counts, statuses, classification precedence, adjudication,
conditional applicability and old-to-new scope mapping. A wrong calculation can
satisfy a coverage RE while failing the corresponding VC. Alternative scientifically
valid reasoning is accepted; no canonical reference trace is mandatory.

The original `rubrics.v1.json` remains unchanged and explicitly selectable through
`load_catalog("1.0")`. Existing `datasets/pilot_v2` and experimental results retain
their original bindings. Fresh exports default to v1.1 and `datasets/pilot_v3`.

```sh
python3 -m dataset_pipeline.migrate_rubric --source datasets/pilot_v2 --output datasets/pilot_v3 --new-assessments
python3 -m dataset_pipeline.validate --dataset datasets/pilot_v3
```

The migration creates a new directory and refuses overwrites. It changes only
rubric bindings, preserving questions, answers, difficulty and reference evidence.
Criterion scores are never transferred. New applicable criterion statuses are
null until independently reviewed. See the linked report for repeated migration
commands using a fresh output directory and historical source-hash handling.

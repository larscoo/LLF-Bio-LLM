# Difficulty v1.0, Rubric v1.0 and dataset schema v2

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

The authoritative catalog is `dataset_pipeline/rubrics.v1.json`; each export
includes an identical `rubrics.v1.json`. It has seven catalogs and **52 requested
IDs: 20 Required Elements and 32 Validity Constraints**.

| Catalog | Required Elements | Validity Constraints |
| --- | --- | --- |
| Transcription | RE-T1–T2 | VC-T1–T4 |
| Hamming | RE-H1–H2 | VC-H1–H4 |
| Translation | RE-TR1–TR3 | VC-TR1–TR5 |
| Motifs | RE-M1–M3 | VC-M1–M5 |
| Alignment | RE-A1–A4 | VC-A1–A6 |
| Tree distance | RE-PD1–PD3 | VC-PD1–PD4 |
| Tree relatedness | RE-PV1–PV3 | VC-PV1–PV4 |

Each criterion has `id`, `description`, `category`, `role`, `applicability` and
`evidence_paths`. Accepted alternatives permit different valid accounts and
strategies; no string or embedding similarity metric is used. The alignment
matrix is supporting evidence, not a required explanation or algorithm.

Each record's `rubric` object has `version: "1.0"`, a relative `catalog` link
(for example `rubrics.v1.json#/catalogs/hamming`), a `criteria_applicability`
map from each criterion ID to a boolean, and `reference_evidence`. Full rubric
text is not repeated in records.

Evidence consists of existing solver outputs: base/codon mappings, mismatch
positions, motif windows, alignment columns/matrix, or tree paths and MRCAs.
These are checkable facts, **not** natural-language reference explanations or
an empirically validated Gold Evidence specification. They do not restrict
valid accounts to a canonical solver trace. Criterion JSON pointers resolve
against `{input, reference_evidence, features}`, assembled from the record's
input, rubric evidence and difficulty features. They are supporting links,
not demands to reproduce all linked fields in the explanation.

### Conditional applicability

All criteria apply by default, except:

| Criterion | Applicable when |
| --- | --- |
| VC-T2 | The supplied DNA is a template strand |
| RE-TR3 | An actual first in-frame stop exists, or an incomplete codon is reached before termination |
| VC-TR4 | An incomplete codon is reached before termination; valid current instances then use the ignore policy |
| RE-M3 and VC-M3 | Actual exact motif occurrences overlap |
| VC-PV4 | The relevant MRCAs coincide |

VC-TR3 remains applicable with no actual stop: invented termination is still an
error. Nonapplicable items impose no coverage requirement, but **any demonstrable
scientific error in an extra claim is an error** under the global validity rule.
Catalogs are not exhaustive licenses to ignore other false scientific claims.
Uncertain claims require adjudication, not a silent presumption of correctness.

VC-A6 retains its requested ID and Validity Constraint category, but has role
`acceptance_policy`: it instructs the evaluator to accept equally optimal
alignments. A candidate need not announce alternative optima. Violating this
policy requires reassessment, not an Incorrect label for the candidate.

### Labels and future annotation records

Rules apply in priority order:

1. **Incorrect:** at least one demonstrable scientific, computational or logical
   error, even if the explanation is also incomplete.
2. **Insufficient:** no identifiable scientific error, but at least one applicable
   Required Element is missing or inadequately justified.
3. **Correct:** all applicable Required Elements are sufficiently communicated,
   and no scientific validity constraint is violated.

Binary mapping: Correct -> successful; Insufficient/Incorrect -> unsuccessful.
Retain all three labels for separate error and insufficiency analyses. The
primary conditional failure rate counts Insufficient + Incorrect among
independently correct final answers with completed explanation assessments.
Report pending/missing assessments explicitly; do not infer their success or
interpret a complete-case rate as the rate for all responses. A zero denominator
means undefined (null). No metric is computed yet.

`dataset_pipeline.rubrics.new_assessment(record)` creates an unscored annotation
with explanation text, label and binary result all null, criterion statuses
unassessed/not_applicable, evidence spans, notes, extra scientific errors and
adjudication notes. Allowed statuses and classification predicates are in the
catalog's `annotation_contract` and `classification_rules`. These prepare later
manual, automated or LLM-assisted tools; they do not implement an evaluator.

The recorded pilot plan selects one representative instance per type and several
deliberately constructed Correct, Insufficient, Incorrect, borderline and
alternative-valid explanations. No pilot has been performed. Open questions
include minimum sufficient detail for counts, absence and optimality arguments,
annotation agreement, uncertain claims and the utility of difficulty strata.
Judge explanation content separately from final-answer accuracy; a discrepancy
between JSON fields alone is not proof of a false scientific explanation claim.
RE-PV3 still requires the explanation's relationship conclusion to be valid.
Future model prompts must request explanation text separately: current question
output instructions remain answer-only except for the translation clarification.

## Schema and non-destructive migration

Schema v2 retains existing fields and adds `schema_version: 2`, `difficulty` and
`rubric`. Manifest schema/generator version is 2; it records difficulty/rubric
version 1.0, distributions, criteria counts, compatibility metadata and hashes.
The shared rubric is data-hashed; all metadata source modules and the catalog
are source-hashed.

`datasets/pilot_v1/` remains the baseline. The generator now creates
`datasets/pilot_v2/` and still refuses to overwrite directories. The random seed
namespace is frozen as `INPUT_GENERATION_VERSION = 1`, separate from schema
version. IDs retain the v1 hash of sorted JSON `{task_type, input}`. Enrichment
consumes no random numbers. With seed 42 and 20 items/type, all original 140
inputs and answers remain unchanged. Translation template version becomes 2;
other template versions remain 1 and their question text is unchanged.

`questions.jsonl` retains its four-field v1 projection and excludes difficulty,
rubric, evidence and answers. `tasks.json` retains benchmark schema v1 and is
byte-identical for the original instance configuration. The answer-only evaluator
is unchanged. Tolerant combined-JSONL consumers may keep reading original fields;
strict v1 consumers must accept added metadata or retain the baseline. The v2
`validate_records` intentionally checks enriched records, not legacy v1 rows.

```sh
python3 -m dataset_pipeline.generate
python3 -m dataset_pipeline.validate --run-tests --report docs/dataset_validation_v2.json
```

Validation compares ID sets, inputs, gold answers, nontranslation questions and
solver source hashes to the baseline. It checks enriched metadata, saved file
hashes and saved answers through the existing answer-only evaluator. `--dataset`
and `--baseline` accept alternative migration directories with matching instance
sets. `--run-tests` records the actual suite result, without model experiments
or explanation evaluation.

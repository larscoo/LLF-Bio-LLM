# Dataset v2 validation report

Configuration: seed **42**, **20 questions per type**, **140 total**. Baseline: `datasets/pilot_v1/`; enriched output: `datasets/pilot_v2/`.

| Task type | Questions | Easy | Medium | Hard |
| --- | ---: | ---: | ---: | ---: |
| Transcription | 20 | 6 | 8 | 6 |
| Hamming distance | 20 | 5 | 11 | 4 |
| Translation | 20 | 3 | 7 | 10 |
| Motif search | 20 | 1 | 16 | 3 |
| Global alignment | 20 | 12 | 7 | 1 |
| Tree distance | 20 | 6 | 9 | 5 |
| Tree relatedness | 20 | 3 | 13 | 4 |
| **Total** | **140** | **36** | **71** | **33** |

## Validation results

- All **140 original IDs, task inputs and gold answers are unchanged**.
- All 140 saved answers were recomputed with the existing solvers and accepted by the existing answer-only evaluator. This is not a new independent implementation check.
- All reference-solver source hashes match the original manifest.
- All 120 nontranslation questions are unchanged; only the 20 translation questions received the computational codon-decoding clarification.
- Every record has a verified deterministic difficulty classification and the correct rubric catalog, applicability map and solver evidence.
- All **seven catalogs** are complete: **52 unique criteria**, comprising 20 Required Elements and 32 Validity Constraints.
- `tasks.json` is byte-identical to the baseline; question-only exports exclude answers, difficulty and rubric evidence.
- Original v1 dataset files were preserved. New data/source hashes are recorded in the v2 manifest.
- **50 tests passed** (including existing tests, metadata/threshold checks, independent small-case alignment multiplicity checks, rubric/applicability checks, migration regression and saved-file corruption detection).
- `git diff --check` passed.
- No natural-language reference explanations, explanation assessments or pilot evaluations were created.

## Methodological questions left open

- Difficulty weights/cutoffs are transparent heuristics, not validated cognitive difficulty. Their usefulness requires future assessment; scores are not comparable across task categories.
- Minimum sufficient detail for counts, absence proofs and alignment optimality arguments, plus annotation agreement and borderline cases, require the planned seven-category pilot.
- Uncertain claims and missing assessments need explicit adjudication/missingness reporting before conditional failure-rate analysis.
- VC-A6 is an evaluator acceptance policy. Solver evidence is not a unique required solution trace or empirically validated Gold Evidence.

See [exact rules, rubric definitions and schema migration](difficulty_and_rubric.md), [shared Rubric v1.0](../datasets/pilot_v2/rubrics.v1.json), and [machine-readable validation results with test output](../results/provenance/validation/dataset_validation_v2.json).

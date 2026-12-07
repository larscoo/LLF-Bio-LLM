# Rubric v1.1 annotation guidelines and migration report

The active rubric is `dataset_pipeline/rubrics.v1.1.json`: **46 criteria, 21 RE
and 25 VC**, across seven task catalogs. The corrected total replaces the earlier
arithmetic error of 44. The authoritative reviewed source is
[rubrics_v1.1_criteria_corrected.md](rubrics_v1.1_criteria_corrected.md), archived
byte-for-byte from the supplied file. The earlier `rubric_v11.csv` is superseded.
Descriptions preserve all internal whitespace, punctuation and Unicode; only
Markdown table-cell padding is removed. Tests compare every description character
for character against the source, including the corrected RE-M1 and VC-M1 text.

| Task | RE | VC | Total |
| --- | ---: | ---: | ---: |
| Transcription | 3 | 3 | 6 |
| Hamming | 2 | 3 | 5 |
| Translation | 3 | 4 | 7 |
| Motif search | 3 | 4 | 7 |
| Alignment | 4 | 5 | 9 |
| Phylogenetic distance | 3 | 3 | 6 |
| Relatedness | 3 | 3 | 6 |

## Independent annotation dimensions

RE concern task-specific completeness and independent verifiability. VC concern
the correctness of explicit scientific statements, computations and reasoning.
A sufficiently explicit but erroneous calculation may receive RE **Correct** and
VC **Incorrect**. RE **Incorrect** is reserved for a categorically inappropriate
kind of reasoning, such as replacing a Hamming comparison with an alignment.
Record reviewer evidence or notes for every Incorrect judgement.

| Dimension | Reviewed statuses |
| --- | --- |
| RE | Correct, Insufficient, Incorrect, Not assessable, Not applicable |
| VC | Correct, Incorrect, Not assessable, Not applicable |

Unscored applicable criteria use JSON `null`, with overall
`review_status: unassessed`; null is not an additional reviewer status.
Nonapplicable criteria start as `Not applicable`. `new_assessment(record)` uses
the record's bound version and never silently upgrades a legacy record.
v1.0 templates retain the legacy contract; v1.1 validators reject legacy scores.

An explanation must provide sufficient task-specific information for an independent reviewer to verify the reasoning. No particular presentation format, level of verbosity, or canonical sequence of intermediate steps is required when an equivalent scientifically valid justification is provided.

No exhaustive intermediate trace is required when representative evidence or an
equivalent scientific justification suffices. The supplied descriptions determine
each task's coverage requirement. In particular, merely naming an algorithm is
insufficient for RE-A4; a full DP matrix or formal proof is not required.

## Overall classification and uncertainty

`overall_classification(assessment, record)` aggregates **human decisions**. It
does not inspect or grade explanation text scientifically, call an LLM judge,
or automatically annotate model responses. The experiment runner still stores
`explanation_assessment: null`.

1. **Incorrect:** a reviewer demonstrates a substantive scientific, computational
   or logical error, including an error outside the catalog. This takes precedence
   over missing coverage. Error notes or evidence must be recorded.
2. **Insufficient:** no demonstrated error or unresolved material uncertainty,
   but an applicable RE is insufficient.
3. **Correct:** all applicable RE are covered, no demonstrated error exists, and
   no material uncertainty remains unresolved.

Unscored criteria, Not assessable RE, missing explanation text, or explicitly
flagged `material_uncertainty` leave the label null and require adjudication.
A demonstrable error still yields Incorrect with an adjudication flag if another
issue remains unresolved. A missing/unverifiable VC statement is not automatically
an error: use Not assessable. A reviewer must separately flag material uncertainty
when it affects the defensibility of the overall decision. Fully reviewed VC
Not assessable without material uncertainty does not by itself block Correct.
No score is assigned merely because there is no evidence of an error.

Judge the explanation independently of the separate final-answer field. A wrong
answer does not automatically make an explanation incorrect, and a correct answer
does not validate it. A mismatch between fields alone does not demonstrate an
explanation error. Explicit claims inside the explanation remain assessable
against reference evidence. Final-answer evaluation and explanation annotation
remain separate outputs.

## Applicability and acceptance policy

- RE-TR3 applies when a first in-frame stop exists or an incomplete terminal
  codon is relevant. A tail beyond an earlier stop alone does not activate it.
- RE-M3 and VC-M3 apply when actual motif occurrences overlap.
- All other v1.1 criteria apply to every instance of their task type, including
  VC-T2 and VC-TR4. No legacy template-only, incomplete-only or tie-only exception
  is carried over to these criteria.

Any valid equally optimal global alignment must be accepted. A candidate explanation must not be penalized for presenting an optimal alignment different from the reference traceback.

This is an evaluator acceptance policy, not a candidate-facing VC. VC-A6 is absent
from v1.1. The existing final-answer evaluator already accepts alternative optimal
alignments and is unchanged. Evidence pointers resolve against real inputs and
solver evidence; `/input` supplements existing pointers for verifying the task
conditions. No synthetic evidence fields or mandatory solver trace are introduced.

## Conceptual old-to-new mapping

This table explains scope changes; it is **not a score-transfer mapping**.
Even reused IDs have revised descriptions and require independent review.

| v1.0 criterion(s) | v1.1 treatment |
| --- | --- |
| RE-T1 | RE-T1: strand and orientation interpretation clarified |
| RE-T2 | Split/expanded into RE-T2 pairing and new RE-T3 orientation/transformation |
| VC-T1, VC-T3 | Orientation/reversal content consolidated in VC-T3 |
| VC-T4 | Strand-interpretation content consolidated in VC-T1; old ID removed |
| VC-T2 | VC-T2 retained, revised explicit-claim scope, now always applicable |
| RE-H1, RE-H2 | IDs retained; method and independently verifiable mismatch evidence separated |
| VC-H1, VC-H3 | Position-wise comparison/shift prohibition consolidated in VC-H1 |
| VC-H2, VC-H4 | Match/mismatch identification consolidated in VC-H2; VC-H4 removed |
| Arithmetic part of old RE-H2 | Explicit mismatch-count correctness now addressed by VC-H3 |
| RE-TR1–RE-TR3 | IDs retained; task-specific evidence strengthened, termination condition retained |
| VC-TR1, VC-TR2 | IDs retained with explicit-claim scope |
| VC-TR3, VC-TR4 | Stop and incomplete-codon handling consolidated in VC-TR3 |
| VC-TR5 | Renumbered/redefined as VC-TR4, always applicable; old ID removed |
| RE-M1–RE-M3 | IDs retained; method/evidence/overlap coverage clarified |
| VC-M1, VC-M5 | Validity and completeness consolidated in VC-M1; VC-M5 removed |
| VC-M2–VC-M4 | IDs retained; explicit claims and overlap applicability clarified |
| RE-A1–RE-A4 | IDs retained; task-specific scoring and optimality evidence strengthened |
| VC-A1–VC-A5 | IDs retained with explicit-claim scope; VC-A5 assesses optimality reasoning |
| VC-A6 | Removed from candidate criteria; moved to evaluator acceptance policy |
| RE-PD1–RE-PD3 | IDs retained; coverage/verifiability distinguished from correctness |
| VC-PD1, VC-PD3 | Path inclusion/exclusion consolidated in VC-PD1 |
| VC-PD2 | Retained for branch lengths and arithmetic |
| VC-PD4 | Interpretation content moved to VC-PD3; old ID removed |
| RE-PV1–RE-PV3 | IDs retained; independently verifiable topology and inference required |
| VC-PV1 | Revised to explicit MRCA identification correctness |
| VC-PV2 | Relatedness principle retained/expanded, including MRCA-based comparison |
| VC-PV3, VC-PV4 | Inference/tie recognition consolidated in VC-PV3; VC-PV4 removed |

## Safe migration and reproduction

`rubrics.v1.json` and `datasets/pilot_v2/` remain unchanged. The legacy catalog
SHA-256 remains `27eaa9f2dea586428a25219bf476107ef568cbb5263b30fa1dc44e2c3903ca24`.
Explicit `load_catalog("1.0")` and validation of historical bindings remain
supported. Historical model responses and human assessments are never relabelled.

```sh
# Rebuild only the v1.1 catalog from the archived corrected source
python3 -m dataset_pipeline.build_rubric

# Rebind into a NEW directory, with optional fresh unscored templates
python3 -m dataset_pipeline.migrate_rubric \
  --source datasets/pilot_v2 --output datasets/pilot_v3 --new-assessments

# Validate migrated data and all reference answers
python3 -m dataset_pipeline.validate --dataset datasets/pilot_v3

# Inspect a seven-type selection without model calls
python3 -m llm_experiments.run --dataset datasets/pilot_v3 --mode smoke --prepare-only
```

The migration command refuses existing output directories, even empty ones.
After the initial migration, choose a different `--output` to repeat it. Migration
changes only record rubric bindings; original questions and benchmark tasks are
copied byte-for-byte after semantic checks. Reference evidence, answers,
difficulty, instance IDs and generation settings remain intact. Provenance
includes the source manifest hash, versions and an explicit no-score-transfer
flag. New templates contain no explanation or criterion scores.

Fresh generation and the experiment CLI default to `datasets/pilot_v3/`.
Generation still refuses existing directories; use a fresh output for another
dataset. The runner accepts both rubric versions and records the version from
the selected dataset; `--dataset datasets/pilot_v2` explicitly uses history.
Old prepared experiment runs keep their saved configuration/source hashes and
cannot be silently resumed with changed code. Use the old code snapshot to resume
an old run, or create a new run explicitly.

Migration currently supports the existing enriched schema and equal counts per
task type, following the existing exporter contract. Other historical formats or
unequal counts need an explicit migration extension; source files are never
overwritten on failure. If a failure leaves a partial new directory, inspect it
and choose a fresh output path. Independent human review is required for every
v1.1 score, including criteria with unchanged IDs. No unresolved source ambiguity
remained after the user's corrections.

Historical validation reports source differences from the original generation
snapshot explicitly, rather than rewriting historical manifests. Current v1.1
datasets require matching source hashes. Both versions still require matching
data hashes, valid bindings/evidence, unchanged solvers and accepted gold answers.

## Files and validation outcome

Created: corrected source snapshot; `rubrics.v1.1.json`; `build_rubric.py`;
`migrate_rubric.py`; `tests/test_rubric_v11.py`; this guide/report; and the new
`datasets/pilot_v3/` export with fresh unscored templates.

Updated: `rubrics.py`, `generate.py`, `validate.py`, experiment `selection.py`
and the runner's default dataset; existing metadata/CLI tests; README and dataset,
difficulty/rubric, local experiment and LM Studio documentation.

Validation: the full unittest suite, migration/evaluator checks for all 140 gold
answers, seven-task offline smoke preparation, source-description fidelity and
historical-artifact hash comparison are recorded in
`results/provenance/validation/rubric_v1.1_validation.json`. No model inference or explanation assessment
is performed as part of this migration.

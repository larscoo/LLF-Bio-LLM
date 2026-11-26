# Standalone scientific review implementation report

Date: 2026-11-26 (Europe/Zurich).

## Executive summary

Implemented six self-contained offline Codex review packages, portable and trusted
validation, durable review persistence/resumption, deterministic import and
aggregation, a safe Excel import-ready handoff, and matched nested human
validation samples. All 246 automated tests pass. Distribution verification
checked six packages and 281 preserved source files without detecting a changed
source. No LLM inference, scientific criterion ratings, calibration, disagreement
sample, or main evaluation was performed. All six delivered `review_outputs/`
directories are empty.

There are 420 selected candidate **task records**, but only 352 stored public
explanations. The remaining 68 are preserved as null/unavailable, never reconstructed
from private reasoning or automatically rated. The design's nominal 840 reviews
therefore includes 136 review opportunities without a public explanation; at most
704 reviews currently have public explanation text. Their scientific treatment
remains a researcher decision. This distinction also applies to nominal human
validation workload counts.

The owner saved revised transcription criteria during implementation. The
derived catalog was synchronized to the saved workbook, preserving all 46
criterion IDs, dimensions, exact source descriptions, statuses and aggregation.
No master workbook or scientific prompt was edited by this implementation.

## Repository audit and reused components

| Existing component | Treatment and reason |
| --- | --- |
| `dataset_pipeline/rubric_v20.py` | Reused extraction, authoritative status lists, applicability and saved-formula aggregation. Extended read support for clean XLSX without sharedStrings. No scientific algorithms or aggregation rules changed. |
| `dataset_pipeline/rubrics.v2.0.json` | Rebuilt from the owner's current saved template. Previous derived artifact retained in `rubric_before_sync.json`. |
| `dataset_pipeline/rubrics.py` and v1 catalogs | Unchanged; historical/default inference bindings remain v1.1 and existing v1.0/v1.1 assessments remain separate. |
| `llm_experiments/judge.py` | Reused methodology allowlist and exposed the extended portable schema/validator. Earlier prompt/preparation CLI retained as a historical workflow, not silently replaced. |
| Final Scientific Evaluation Prompt | Authoritative source copied byte-for-byte; earlier draft prompt not used by final packages. |
| `scripts/build_results.py` catalogue via `review_workbooks.discover/source_pairs` | Reused verified full-experiment grouping, settings/task uniqueness checks and exact source response joins. No full run selected solely by directory name. |
| `llm_experiments/selection.load_dataset` | Reused manifest/hash and dataset/question/task consistency validation. |
| `dataset_pipeline/properties.py`, `reference_solvers/`, `benchmark.evaluate._reference` | Reused existing deterministic facts, applicability features and reference answers. All 140 records recomputed for reference verification only. No candidate answer was rescored. |
| Recreated master workbooks | Read A:F/O to verify source correspondence; read-only. All stored run files and master files hashed for preservation. |
| Previous workbook generation/migration utilities | Only read-only discovery/source joins reused. Rejected OOXML `.xlsm` authoring and prior migration were not rerun. |
| Existing tests/documentation | Retained and extended. Older preparation documentation explicitly marked historical; new final-study commands documented separately. |

No `AGENTS.md` was present in the inspected repository scope. No unrelated
refactoring, package installation, model selection or API executor was added.

## Selected candidate sources and provenance

Each selected full experiment contains 140 unique tasks and fourteen ten-task
blocks. Candidate selection found exactly one eligible active full experiment
for each required recorded model; no model-selection ambiguity remained.

| Private alias | Stored model identity | Verified experiment ID | Source directory | Available / unavailable public explanations |
| --- | --- | --- | --- | --- |
| candidate_01 | gpt-oss:120b | prompt2-full-20261122:full:gptoss120-medium | `results/runs/gpt-oss-120b/full/prompt2` | 140 / 0 |
| candidate_02 | qwen3.5:122b | qwen35-20261119-r2:full:qwen35-122b-on | `results/runs/qwen3.5-122b/full` | 133 / 7 |
| candidate_03 | qwen3.5:9b-q4_K_M | prompt2-full-20261122:full:qwen35-9b-on | `results/runs/qwen3.5-9b/full/prompt2` | 79 / 61 |

This table is private researcher documentation, never included in judge packages.
The private experiment manifest records each original block run ID, original
parameters, dataset metadata, resolved model metadata and source hashes, not just
the aggregate experiment label. The historical dataset file is unchanged:
SHA-256 `c2bf048ff7db8dfb1565afb18076bef2198ac63923f991298bc2fcd3a852937e`.

Every task ID/type/question/input and applicability feature was matched to the
verified standard dataset and corresponding selected response. The task ID sets
are identical across all three candidates. Master question/explanation/correctness/
model fields match stored original records, with no scientific rescoring.

## Authoritative prompt, rubric and methodology

Scientific prompt source:
`llm_experiments/prompts/Scientific Evaluation Prompt — Rubric v2.txt`.

SHA-256: `f10a4520425048e7de84d8998316a50bfc47805fa1aee8c92d838e0cba5898d3`.

Final saved authoritative workbook SHA-256:
`8717042876c8740152f294a5bc5ca8e538e549fce21840a5085a0c26c2a72c73`.

The owner-supplied revision is extracted verbatim. RE-T2/RE-T3 and VC-T2 now
explicitly cover template and coding strands; all three conditions are `always`.
RE-T1/VC-T1/VC-T3 remain unchanged. All four dataset combinations contain five
tasks and are already supported by the unchanged transcription solver and
orientation/complement/reversal features. No new transformation algorithm was
needed. Scientifically equivalent transformations remain acceptable under the
unchanged prompt and verifiability principle.

Relative to the prior machine-readable snapshot, source-derived changes also
include the owner's updated VC-M1 completeness/absence wording and Methodik
B23/B24. RE-M1 remains coverage of the exact-window search procedure; VC-M1 now
explicitly covers invalid occurrences and false completeness/absence claims.
VC-TR4 is always. Explanation-dependent VC Not applicable and null-first
aggregation remain established in both methodology and prompt.

There are exactly seven catalogs and 46 criteria: 21 RE and 25 VC. The standalone
rubric contains the exact criteria, statuses, condition definitions, selected
verbatim scientific methodology and source hash. The standalone methodology
document preserves those scientific cells; historical Run-2 provenance and
analysis-only metric text are excluded from judge inputs. Full source metadata,
metric definitions and stored formulas remain in the private authoritative
extraction. No interpretation requires the original Excel file.

The existing template verifier still reports `FULL_RUN_DROPDOWNS` (column N) and
`LEGACY_CONDITIONAL_FORMATTING`. These are inherited Excel interface findings,
not changes to scientific statuses or standalone inputs. They were recorded
without repeating migration or editing the workbook. The masters intentionally
remain unchanged and contain the preceding criterion wording; all three are
marked as differing from the current source in the private manifest. This
requires explicit reconciliation before future Excel transfer, not silent
rewriting. No remaining transcription scientific ambiguity was detected after
the owner's saved revision.

## Scientific reference evidence

`private/reference_information.jsonl` contains 140 unique records, 20 per task
type; schema version 1.0. Its SHA-256 is
`3ce53bf7eed9f739e3673844a580f8159bb3a8780c4e7f2c57cb0d529a99e67c`.
An identical copy is included in every package.

Every record includes full ID/type/input, explicit conventions, deterministic
reference answer, existing detailed solver evidence, applicability features and
v2 task applicability map, canonical input SHA-256 and source solver hashes.
Evidence and features are compared to both the stored dataset and recalculated
existing solvers; reference answers are independently retrieved through the
existing benchmark reference contract and checked against stored gold answers.
No reference explanations, scientific ratings or candidate-specific conclusions
are generated.

| Type | Exported evidence |
| --- | --- |
| Transcription | DNA/type/orientation, required orientation, reversal, oriented sequence, position/base mappings, expected RNA. |
| Hamming | Original sequences/lengths, every position's nucleotide comparison, mismatch positions/pairs/count. |
| Translation | RNA/frame/policy, skipped prefix, codon start positions and segmentation, full standard genetic code, stops, post-stop remainder and incomplete terminal handling, protein. |
| Motif | DNA/motif, every candidate window, complete exact positions, overlapping pairs and explicit no-match fact. |
| Alignment | Sequences/scoring, optimal score, DP matrix, representative traceback/alignment, column contributions and capped alternative-optimum count; unchanged arbitrary-alignment verifier. |
| Tree distance | Newick, parsed rooted nodes/topology, taxa, connecting path, edge list/lengths and distance. |
| Relatedness | Rooted Newick, parsed nodes/topology, taxa, MRCA pairs and ancestor relationships, expected relationship. |

Alternative equally optimal global alignments are explicitly accepted. Capped
path count 2 means at least two, not an exhaustive enumeration. The local verifier
uses existing solver code and never assigns RE/VC ratings. No model identity,
candidate correctness, expected criterion status or review result appears in the
reference artifact.

## Schema and validation

Review schema version **2.1**, rubric version **2.0**. Existing scientific field
names remain. Criterion records now include exact dimension, description,
task-condition text, task applicability, separate VC claim applicability, manual
flag/reasons and completion indicator. Task-level arrays document additional
scientific errors and actually executed deterministic calculations.

Permitted RE statuses remain Correct / Mostly correct / Mostly incorrect /
Incorrect / Missing / Not applicable. VC permits Correct / Incorrect /
Not applicable. Null is technical unassigned, never a new scientific status.
Null requires a specific justification, incomplete indicator and manual flag;
unresolved applicability has its own reason. RE Incorrect needs manual review.
Resolved manual flags do not erase or change a status. Additional scientific
errors require literal candidate evidence and independent verification, and do
not alter criterion-based aggregation.

The portable validator and trusted importer share the same reviewed implementation
file. They reject malformed/duplicate-key/nonfinite JSON, wrong task/category,
missing/duplicate/unknown criteria, altered metadata/description/conditions,
dimension-incompatible statuses, inconsistent applicability/completion, missing
justifications/required flags, fabricated quotations, prohibited overall/score/
identity fields and detected reviewer identity statements. They distinguish
structurally valid complete reviews, structurally valid incomplete reviews and
invalid records. They do not infer the scientific truth of an assessment.

Raw submitted bytes are archived. Accepted records use exclusive task-keyed
files; prior completed reviews cannot be overwritten. An explicitly authorized
incomplete revision requires the previous hash and retains immutable history.
Duplicate submissions and imports are reported; the latter are detected even
under another output directory. Invalid submissions and rejected attempts remain
available for inspection. Session completion reports contain technical counts,
not scientific aggregate labels or cross-candidate comparisons.

## Packages and blinding verification

Delivered root: `results/reviews/rubric_v2_standalone/`.

```text
judge_review_packages/{judge_a,judge_b}/candidate_{01,02,03}/
  README.md
  judge_prompt.txt
  review_instructions.md
  rubric.v2.0.json
  methodology.md
  output_schema.json
  package_manifest.json
  references/reference_information.jsonl
  review_inputs/candidate_NN.jsonl
  review_inputs/candidate_NN.xlsx
  tools/validate_reviews.py
  tools/scientific_verification/verify.py
  tools/scientific_verification/reference_properties.py
  tools/scientific_verification/reference_solvers/...
  review_outputs/                      empty
```

Both slots receive byte-identical frozen scientific/operational material for the
same candidate, including identical XLSX files. Only the slot/package identifier
in its separate package manifest differs. References are identical across all
candidates as well. No package depends on a parent directory, repository import,
symlink, network or external LLM. The supplied tools work with Python 3.10+ and
the standard library. A representative package was exercised after copying it
into a temporary isolated directory; validator and completion/batch tools worked,
and deterministic reference verification succeeded for all seven task types.
All six packages separately passed frozen inventory/hash validation.

JSONL fields are limited to full task ID, type, question, full input and exact
public explanation. Separate candidate answers, correctness, model/run identity,
difficulty, human selections/ratings, reviewer comments and aggregate labels are
absent. XLSX inputs were generated cleanly, not from macro-enabled masters. All
stored parts were checked: one visible values-only sheet, exact rows, no hidden
worksheets, formulas/caches, comments, VBA, external links or document properties.
The three generated sheets were visually checked. Source correspondence and
Excel/JSON equivalence passed. No possible explicit model-identity phrase was
found by the private conservative explanation-text scan; its result is retained
in `blinding_limitations.json`. Style-based model inference cannot be ruled out.

The private manifest records aliases, original model/run metadata, candidate input
hashes, all material versions/hashes, six separate session metadata templates,
configuration fields, package hashes, sampling and software versions. Judge
identities/versions/configurations remain unselected/null. The private freeze file
authenticates issued artifacts against a trusted researcher-controlled copy.
Hash checks detect accidental modification and package mix-ups, not cryptographic
authorship or proof of an unseen model identity. Researchers must enforce actual
workspace access isolation when handing over each individual package.

JSONL scientific content/order and sampling reproduce exactly. Separate artifact
runtime XLSX builds can have different archive internals despite exact equivalent
cell values; each issued build records its own hashes, and within that build both
judges receive byte-identical copies. No cross-build bitwise XLSX reproducibility
is claimed. Bundled authoring software: Node as recorded in the manifest,
`@oai/artifact-tool` 2.8.194; all review utilities are independent of it.

## Human validation samples

Seed 42, version `matched-stratified-nested-1.0`. Iterate seven fixed categories;
sort each category's 20 full IDs, shuffle once using one seeded Python RNG, then
take prefixes of two and three IDs. The same IDs are used for all three models
and both human reviewers. No correctness/ratings/outcomes enter selection. The
10% set is contained in the 15% set. Neither is selected as the final workload.

| Subset | Unique IDs | IDs per task type | Nominal candidate records / reviews per human | Available explanations |
| --- | --- | --- | --- | --- |
| 10% | 14 | 2 | 42 | 38 |
| 15% | 21 | 3 | 63 | 57 |

Descriptive **stored** final-answer correctness after sampling:

| Subset | Candidate | Correct | Incorrect | Unavailable correctness |
| --- | --- | --- | --- | --- |
| 10% | candidate_01 | 14 | 0 | 0 |
| 10% | candidate_02 | 14 | 0 | 0 |
| 10% | candidate_03 | 9 | 1 | 4 |
| 15% | candidate_01 | 21 | 0 | 0 |
| 15% | candidate_02 | 21 | 0 | 0 |
| 15% | candidate_03 | 13 | 2 | 6 |

Eight repository-stored historical review/development artifacts were inspected.
Seven unique current task IDs appear in that material; neither random subset
contains any of those seven. Nothing was excluded or redrawn. A stored rating
does not establish independent human review, and off-repository/unrecorded
exposure cannot be ruled out. The private overlap inventory identifies sources
and IDs without exposing them to judges. Future disagreement cases are exported
separately; none was generated or adjudicated during implementation.

## Trusted import, aggregation and Excel handoff

Trusted import verifies the privately assigned package/hash, revalidates current
accepted scientific records using repository code, retains all raw outputs and
invalid attempts, restores identity only from the private manifest, and stores
scientific assessments separately from execution metadata. Repeated imports of
the same assessment snapshot are detected with immutable private receipts.
Later changed snapshots are separate versions, never silently merged.

The existing workbook-compatible `rubric_v20.aggregate` calculates classifications
externally, with null-first precedence and existing binary mapping. Additional
errors/flags remain separate. Aggregations are explicitly provisional, not
researcher-confirmed. Import/aggregation refuses silent reinterpretation after
scientific material/implementation drift.

Excel export writes validated `worksheet_rows.json`, `worksheet_rows.tsv`,
manual/error/calculation sidecars and an export manifest. Existing A:K conventions
are preserved, with null status left unassigned. This is the requested safe
fallback: **no native Excel writing/compatibility claim** is made for this new
review importer. There is no automatic assignment of an LLM slot to a human A/B
sheet. Production transfer requires an explicitly approved empty destination,
full ID/criterion matching, text-safe import and verification in a disposable
native Excel copy, including the known transcription metadata difference. The
master workbooks are never overwritten during infrastructure preparation.

## Files created or modified

New implementation/configuration:

- `llm_experiments/judge_standalone.py`
- `llm_experiments/judge_review_runtime.py`
- `llm_experiments/judge_reference.py`
- `llm_experiments/judge_scientific_verification.py`
- `llm_experiments/judge_import.py`
- `llm_experiments/judge_standalone_config.v1.json`
- `llm_experiments/prompts/standalone_review_instructions.md`
- `scripts/build_blinded_judge_inputs.mjs`
- `tests/test_judge_standalone.py`
- `docs/standalone_judge_review.md`

Modified integration/docs:

- `dataset_pipeline/rubric_v20.py`: read-only XLSX shared-string compatibility.
- `dataset_pipeline/rubrics.v2.0.json`: synchronized derived source extraction.
- `llm_experiments/judge.py`: extended-contract exports, historical draft preserved.
- `tests/test_rubric_v20.py`: current source conditions and resolved source issues.
- `README.md`, `docs/methodology.md`, `docs/rubric_v2_judge_preparation.md`: final workflow/version distinction.

Generated deliverables are the six packages, three unique blinded datasets (each
copied to both slots), shared reference export, private manifests/samples and
this report directory. The preexisting authoritative scientific prompt was only
read/copied. The authoritative workbook's saved modification was performed by
the owner, not by implementation code. Master workbooks, run results, original
datasets, historical annotations and reference solvers are unchanged.

## Tests and verification results

| Check | Result |
| --- | --- |
| `python3 -m unittest discover -s tests` | 246 passed, 42.882 seconds on final run. No live model calls. |
| Standalone tests | 21 passed, including synthetic complete/negative/unresolved/error records, invalid statuses/quotes/IDs/duplicates, raw preservation, resumption, explicit revisions, duplicate import, aggregation, nested samples and distribution integration. |
| Existing rubric/judge regression tests | 33 passed in the targeted run; included in full suite. |
| Six package inventories/hashes | All passed; scientific/operational file hashes identical between judge slots. |
| Reference evidence | 140 unique records, seven categories, solver/gold/features/applicability checks passed. |
| Candidate datasets | 140 unique IDs per model, identical ID sets, exact source questions/public explanations, Excel/JSON correspondence passed. |
| Isolation | Standalone utilities worked in copied isolated directories; scientific verifier exercised all seven task types. |
| Read-only preservation | 281 source file hashes checked, zero changes. |
| Blinded Excel parts and visual checks | Three unique values-only workbooks passed; no native master edit. |
| Random sampling | Deterministic, matched, stratified, nested and independent of outcome metadata. |
| Scientific prompt | Exact SHA verified in all six packages. |
| New native `.xlsm` review import | Not implemented/verified; validated intermediate provided instead. |
| Real Codex scientific technical smoke test | Pending researcher model selection and authorization; not executed. |

Synthetic decisions exist only inside test fixtures/temporary directories, not as
real experiment assessments. Invalid scientific assertions cannot be detected
from format validation alone; scientific adequacy and genuine verification remain
reviewer/adjudicator responsibilities.

## Reproducible commands and manual steps

See [the operating guide](../../../docs/standalone_judge_review.md) for full
commands and field semantics. From the repository root:

```sh
# Rebuild derived catalog only after an authorized saved template change.
python3 -m dataset_pipeline.rubric_v20

# Generate a new distribution; never overwrite the delivered frozen directory.
python3 -m llm_experiments.judge_standalone --output results/reviews/rubric_v2_standalone_reproduction

# Verify the delivered distribution; choose a fresh report path on repetition.
python3 -m llm_experiments.judge_import verify --experiment results/reviews/rubric_v2_standalone --output /tmp/distribution_check_new.json

# Offline regression checks.
python3 -m unittest discover -s tests
```

Within exactly one isolated assigned package:

```sh
python3 tools/validate_reviews.py verify-package
python3 tools/validate_reviews.py next-batch
python3 tools/validate_reviews.py validate --reviews review_outputs/submission_001.jsonl --report review_outputs/check_001.json
python3 tools/validate_reviews.py ingest --reviews review_outputs/submission_001.jsonl
python3 tools/validate_reviews.py completion --report review_outputs/completion.json
```

After an authorized review, within the trusted main repository:

```sh
python3 -m llm_experiments.judge_import import --experiment results/reviews/rubric_v2_standalone --package-id judge_a_candidate_01 --returned-package /PATH/TO/RETURNED/INDIVIDUAL_PACKAGE --execution-metadata /PRIVATE/PATH/SESSION.json --output /NEW/PRIVATE/PATH/import_a01
python3 -m llm_experiments.judge_import aggregate --experiment results/reviews/rubric_v2_standalone --imported /PRIVATE/PATH/import_a01 --output /NEW/PRIVATE/PATH/aggregations_a01.jsonl
python3 -m llm_experiments.judge_import export-excel --experiment results/reviews/rubric_v2_standalone --imported /PRIVATE/PATH/import_a01 --output /NEW/PRIVATE/PATH/excel_ready_a01
python3 -m llm_experiments.judge_import disagreements --experiment results/reviews/rubric_v2_standalone --imported /PRIVATE/PATH/import_a01 /PRIVATE/PATH/import_b01 --output /NEW/PRIVATE/PATH/disagreements_01.jsonl
```

Pending researcher decisions/actions:

1. Select two different Codex judge models and record available metadata for each
   of six separate chats; unknown version/configuration values must remain null.
2. Decide treatment of 68 unavailable public explanations. No decision was
   inferred from the duplicated transcription clarification.
3. Choose the 10% or 15% nested human validation workload; neither is selected.
4. Provide each chat only its individual package and enforce isolation.
5. Perform a technical Codex smoke test on the frozen scientific contract and
   validate returned structure/persistence/import; no calibration against humans.
6. Resolve any actual scientific uncertainties through manual review. Reconcile
   older master criteria and inherited Excel interface issues before a controlled
   production workbook handoff.

## Readiness assessment

Implemented and tested: standalone material preparation; factual reference
verification; frozen blinding/provenance; schema/structural validation; durable
batch handling; trusted import; null-aware deterministic aggregation; matched
human samples; validated Excel intermediate. No scientific methodology was
chosen to resolve missing-input cases. No native `.xlsm` review writer or actual
reviewer model execution is claimed.

The infrastructure is ready for researcher-controlled **technical smoke testing
with available explanations**, once judge models and isolated chat access are
configured. The main evaluation is **not ready to begin** until judge
configuration, technical smoke-test requirements and missing-explanation handling
are resolved. The prompt and source rubric are frozen by hashes; subsequent
scientific changes require a new reviewed distribution.

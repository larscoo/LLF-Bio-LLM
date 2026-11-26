# Final technical smoke-test acceptance report

Date: 2026-11-26 (Europe/Zurich).

**READY FOR EXPERIMENTAL FREEZE WITH DOCUMENTED LIMITATIONS**

Both returned reviews have passed structural revalidation and the trusted
import/aggregation/Excel-ready export workflow. All six main packages have passed
revalidation. No new scientific reviews, inference, calibration, scientific
agreement/CAEER computation or adjudication was performed. The researchers retain
the experimental-freeze decision; no main evaluation was started or configuration
declared experimentally frozen by this verification.

## Updated private judge configuration

| Slot | Final researcher-assigned model | Reasoning | Environment |
| --- | --- | --- | --- |
| A | GPT-6.2 Sol | High | Codex |
| B | GPT-6.2 Astra | High | Codex |

The source is the researcher's final verification instruction, corroborated by
the existing researcher-authored `LLM-as-a-Judge Configuration.md` and `Technical
Smoke-Test Configuration.md`. Those documents already contain the correct swapped
assignment and did not need rewriting. These are reported settings: no model UI,
version/session telemetry, start/end timestamps or enforceable access-control logs
were available. Unknown version/session/timestamp fields remain null and actual
configuration verification remains false. No unavailable information was fabricated.

Private configuration amendment v1.1 is recorded in
`verification/acceptance_experiment/private/configuration_amendment.v1.1.json`.
The current private index is `results/reviews/current_judge_configuration.v1_1.json`.
Trusted imports use the amended derivative experiment manifest, so identity and
source provenance are assigned from private metadata, never judge-written content.
The original issued private manifests/configurations are untouched and archived
under `private/historical_issuance/`, retaining the earlier opposite assignment.
The derived `freeze.json` is an integrity inventory for the acceptance evidence,
not the researchers' formal experimental-freeze decision.

## Independent result verification

The following counts were recomputed from `review_outputs/accepted/*.json`,
using trusted repository code against the issued task inputs/reference/rubric:

| Check | Judge A | Judge B |
| --- | ---: | ---: |
| Expected tasks | 7 | 7 |
| Structurally valid reviews | 7 | 7 |
| Complete reviews | 6 | 6 |
| Incomplete reviews | 1 | 1 |
| Invalid reviews | 0 | 0 |
| Missing assigned task IDs | 0 | 0 |
| Duplicate accepted task IDs | 0 | 0 |
| Criterion assessments | 46 | 46 |
| Manual-review indications under existing validator contract | 1 | 4 |
| Additional scientific errors | 0 | 2 |

The reported cumulative and completion summaries agree with these independent
counts. The manual-indication total is **five**, comprising three criterion-level
manual flags (A: one; B: two) and two manual flags attached to B's additional
scientific errors. These are the existing validator semantics; this report does
not mislabel the total as five criterion-level flags.

Both incomplete task reviews are `alignment-5ff45ef7446eb52e`. A leaves VC-A1
unassigned; B leaves VC-A1 and VC-A4 unassigned. All original justifications,
quotes, completion indicators, notes, reason codes and error/verification arrays
are preserved. Those unresolved scientific assessments were not interpreted,
resolved or substituted with Missing/Not applicable/Incorrect.

## Returned-package and output integrity

Both package manifests match their trusted private issuance hashes. All 22
manifest-listed files per package match their recorded hashes, including prompts,
rubric, methodology, schema, candidate JSONL/XLSX, frozen inspection artifact,
reference records and tools. Judge-facing scientific/data/tool inventories are
identical between judges; package identity and slot metadata are the only manifest
differences. Assigned task IDs and exact candidate explanations are identical.

At first inspection the returned directories contained six unlisted root files each: copies of
submission_001, submission_002, check_001, check_002, check_cumulative and completion.
The unchanged strict validator rejects these extra files in the frozen package
root. No frozen-file corruption was found. This was handled explicitly:

1. Archive the **entire** original returned distribution, including root copies,
   resume snapshots, ZIP archive, reports and all original private metadata.
2. Copy only exact manifest-listed files and unchanged manifest bytes into clean
   issued/returned projections, with the original `review_outputs` tree copied
   byte-for-byte into the returned projection.
3. Keep unlisted transport files in the full original evidence archive and list
   them in `technical_acceptance.json`; do not delete, move or repair originals.
4. Run the existing unrelaxed strict validator and trusted importer on those
   projections. No new statuses, criteria, parser, grading algorithm or permissive
   validation mode was introduced.

This transport projection is a documented limitation of the original return
layout, not a claim that the original extra-bearing directory passes strict
inventory validation. The full evidence archive contains all 129 original smoke
files; before/after inventories establish that the originals were not changed.

**Subsequent working-folder change:** while verification and regression testing
were active, those twelve duplicate root files were removed and two `.DS_Store`
files appeared. This verifier did not delete, restore or modify them. All twelve
removed copies are retained with their original hashes in the full evidence
archive. No frozen file, canonical submission, raw batch, accepted scientific
record, main package or master workbook changed. See
[postverification_source_recheck.json](postverification_source_recheck.json).
The existing `technical_acceptance.json` describes the earlier as-of audit
snapshot; this additional recheck records the later working-folder state rather
than rewriting history. The researcher subsequently confirmed that the accidental
root-copy placement and removal were their own actions, **not actions by either
judge model**. See [source_change_confirmation.json](source_change_confirmation.json).
The earlier unconfirmed recheck is retained, with this clarification as an
addendum. This is a researcher transport/cleanup event, not a model compliance
failure or altered scientific assessment. Finder metadata also
counts as an extra under the strict inventory rule, so a cleaned scientific
directory is not silently declared a byte-exact inventory match.

## Batch order and resumption evidence

For both judges, original submissions contain the issued deterministic sequence:

| Batch | Count | Task types in order |
| --- | ---: | --- |
| 1 | 3 | Transcription, Hamming, Translation |
| 2 | 3 | Motif search, Global alignment, Phylogenetic distance |
| 3 | 1 | Phylogenetic relatedness |

Every submission's SHA-256 matches its content-addressed raw archive filename
and bytes. Batch persistence receipts list exactly those IDs without overwrite
conflicts, and their counts match independently revalidated per-batch records.
Each accepted scientific record equals the corresponding original submitted JSON
object, with its text/status fields preserved character-for-character. Root
duplicate submissions for batches 1/2 are byte-identical to canonical submissions.
A's two explicit resume-preserved submission snapshots also match exactly.
A's exported ZIP contains matching copies of all seven accepted files and three
submissions. Cumulative validation and final completion reports are consistent.

These artifacts establish correct membership/order and current content
preservation. They do **not** establish authenticated timing of pauses, actual
session continuity/context isolation, or unchanged accepted-file bytes at every
intermediate instant. No complete authenticated session transcript or pause-time
accepted-file hash log was supplied; B has no equivalent explicit resume-named
snapshot beyond retained root copies and raw receipts. These limitations are
reported rather than inferred from filenames or filesystem modification times.

## Trusted import and duplicate safety

The existing `llm_experiments.judge_import` implementation imported all **14**
structurally valid reviews into separate smoke-only locations. All **92** expected
criterion records remain present, with two incomplete reviews and all five manual
indications/two additional errors preserved. Each import archives the unchanged
returned `review_outputs` bytes and records every original file hash. Complete
original returns, including extras outside that directory, are independently
retained in the evidence archive.

The amended private manifests assign A=Sol and B=Astra, both reported High. Source
candidate provenance remains historical Qwen3-8B Run 2; it is not inferred from
the review text. Execution metadata is explicitly incomplete because actual
session IDs/timestamps/version information was unavailable. Duplicate imports
were attempted into fresh destinations and rejected with `Duplicate import`;
no second import directory or overwritten record was created. Receipts and the
first imports remain intact.

## Deterministic aggregation

The unchanged Rubric v2.0 helper processed the 12 complete reviews and preserved
`no status`/null binary labels for the two incomplete reviews. Its results were
checked against the authoritative precedence from the assigned criterion statuses:
unrated first, Incorrect/RE Missing, Mostly incorrect, Mostly correct, Correct,
otherwise no status. Binary mapping was checked independently.

Manual flags and additional errors are not inputs to criterion aggregation; they
remain separately retained and do not override a result. No scientific judgment
was reconsidered. No agreement, CAEER, judge ranking, quality rate or prompt/
threshold optimization was calculated from these smoke classifications. Derived
labels remain provisional (`confirmed_by_researcher=false`), not adjudicated.

## Excel-ready export

Both existing exporters produced 46 rows each. Every A:K row was compared to the
validated task/criterion key and exact original status, description/condition,
justification, evidence quote, checked indicator and reviewer note. JSON null
unresolved statuses remain unassigned (blank in TSV), without a new rubric status.
Manual reason codes, additional scientific errors and deterministic verification
logs match structured sidecars exactly. No fields or assessments were lost.

The verified export is `worksheet_rows.json`, convenience `worksheet_rows.tsv`,
`manual_review_and_verification.jsonl` and `export_manifest.json`. All assessment
text must be imported as text if used in Excel. There is no main master target
for smoke exports, and no native Excel compatibility/import success is claimed.
The three macro-enabled master review workbooks, their VBA/formulas/formatting
and their existing reviews were not opened or modified.

## Six main evaluation packages

All six packages in `results/reviews/rubric_v2_standalone_v1_1` were revalidated
without modification:

| Candidate alias | Eligible responses per judge | Excluded | Batch size | Slots |
| --- | ---: | ---: | ---: | --- |
| candidate_01 (gpt-oss-120b, private mapping) | 140 | 0 | 10 | A and B |
| candidate_02 (qwen3.5-122b, private mapping) | 133 | 7 | 10 | A and B |
| candidate_03 (qwen3.5-9b, private mapping) | 79 | 61 | 10 | A and B |

All 420 response eligibility decisions were checked against original stored
parsing/evaluation/availability metadata. Complete incorrect answers remain
eligible. Original full task IDs/questions/inputs/public explanations match,
canonical type/ID order is preserved, and both slots have identical candidate
inventories. Scientific prompts, rubric, methodology, schema, operational
instructions and complete reference evidence are identical across packages.
All 140 factual references were reverified against existing deterministic solvers;
this does not re-score candidate answers or explanations.

Strict inventories, values-only Excel correspondence, allowed five-field input
schemas, absence of private/human/smoke-result files and identity scans passed.
All main `review_outputs` directories remain empty, and standalone utility
regression tests still operate from isolated copies. No smoke results were
inserted into the 704 main review assignments, human samples or scientific metrics.

The neutral A/B package slots do not encode a model identity, so they are
compatible with the updated mapping without a scientific/technical package
change. The immutable main private manifest still contains its original null
model fields, not conflicting older model names. **Required researcher action
before freeze:** retain the approved external configuration amendment with that
manifest and populate actual per-session metadata for the six main sessions.
If the researchers want those assignments embedded in a new issued main
manifest, they must explicitly authorize a versioned metadata change; the current
distribution was not rewritten. No human validation selections were redrawn.

## Automated tests and source preservation

The final regression result is recorded in [automated_test_results.json](automated_test_results.json).
Final run: **278 tests passed**, 46.160 seconds; zero failures/errors. A final
targeted preservation check also passed. Run command:
`python3 -m unittest discover -s tests`. Tests cover the unchanged
pipeline plus final-record retention, amendment/history, transport projections,
duplicate imports, deterministic aggregation/export and original main/smoke
preservation. Package-preparation tests now use empty issued-file views in
temporary directories; they do not assume completed source review directories
are empty or alter actual returned reviews. Synthetic exceptional-case fixtures
remain separate from real scientific outputs.

The complete [source baseline](source_baseline.json) covers **722 original files**.
After the concurrent working-folder cleanup, all **710 remaining original files**
are byte-identical and the **12 removed noncanonical transport copies** are
byte-identical in the evidence archive. The acceptance pipeline's earlier as-of
preservation check covered 721 source files; the broader baseline additionally
covers the global configuration document. Main/older issued distributions,
dataset/raw experiments, scientific prompt, authoritative template, master
workbooks, canonical smoke results and researcher configuration documents remain
unchanged. New acceptance artifacts and current metadata are outside issued
distributions. No model inference or scientific reassessment was performed.

## Artifact index

All paths below are under `results/reports/smoke_final_acceptance/` unless noted.

| Artifact | Exact location |
| --- | --- |
| Machine-readable acceptance and all audit findings | `verification/technical_acceptance.json` |
| Complete original returned distribution | `verification/evidence/original_smoke_distribution/` |
| Original full file hashes | `verification/original_smoke_file_hashes.json` |
| Versioned current private experiment | `verification/acceptance_experiment/private/experiment_manifest.json` |
| Configuration amendment and historical originals | `verification/acceptance_experiment/private/configuration_amendment.v1.1.json`, `private/historical_issuance/` |
| Manifest-exact issued copies | `verification/acceptance_experiment/judge_a/smoke_test/`, `judge_b/smoke_test/` |
| Returned projections (all canonical original outputs) | `verification/returned_projection/judge_a/`, `judge_b/` |
| Trusted import A | `verification/imports/judge_a/` |
| Trusted import B | `verification/imports/judge_b/` |
| Deterministic aggregations | `verification/imports/{judge_a,judge_b}/aggregation.jsonl` |
| Validated Excel-ready rows and sidecars | `verification/imports/{judge_a,judge_b}/excel_ready/` |
| Duplicate rejection evidence | `verification/technical_acceptance.json` → `duplicate_import_checks` |
| Current global private configuration index | `results/reviews/current_judge_configuration.v1_1.json` |
| Documentation of current state | `docs/judge_smoke_acceptance.md` |

## Reproducible commands

From the repository root, a fresh output path is required:

```sh
python3 -m llm_experiments.judge_smoke_acceptance --output results/reports/smoke_final_acceptance_recheck
python3 -m unittest discover -s tests
```

The acceptance command archives originals, documents projection, applies the
versioned private assignment amendment, and executes the existing import,
aggregation and Excel-ready export functions. It never generates new reviews.
For a fresh explicit replay of the underlying unchanged commands, substitute
fresh output names; exact existing verification inputs are:

```sh
ACCEPTANCE=results/reports/smoke_final_acceptance/verification
python3 -m llm_experiments.judge_import import --experiment "$ACCEPTANCE/acceptance_experiment" --package-id judge_a_smoke_test --returned-package "$ACCEPTANCE/returned_projection/judge_a" --output "$ACCEPTANCE/imports/judge_a"
python3 -m llm_experiments.judge_import import --experiment "$ACCEPTANCE/acceptance_experiment" --package-id judge_b_smoke_test --returned-package "$ACCEPTANCE/returned_projection/judge_b" --output "$ACCEPTANCE/imports/judge_b"
python3 -m llm_experiments.judge_import aggregate --experiment "$ACCEPTANCE/acceptance_experiment" --imported "$ACCEPTANCE/imports/judge_a" --output "$ACCEPTANCE/imports/judge_a/aggregation.jsonl"
python3 -m llm_experiments.judge_import aggregate --experiment "$ACCEPTANCE/acceptance_experiment" --imported "$ACCEPTANCE/imports/judge_b" --output "$ACCEPTANCE/imports/judge_b/aggregation.jsonl"
python3 -m llm_experiments.judge_import export-excel --experiment "$ACCEPTANCE/acceptance_experiment" --imported "$ACCEPTANCE/imports/judge_a" --output "$ACCEPTANCE/imports/judge_a/excel_ready"
python3 -m llm_experiments.judge_import export-excel --experiment "$ACCEPTANCE/acceptance_experiment" --imported "$ACCEPTANCE/imports/judge_b" --output "$ACCEPTANCE/imports/judge_b/excel_ready"
```

These commands describe the workflow already completed here. Re-importing the
same returned snapshot is deliberately rejected even under another destination;
use a fresh acceptance replay directory for a full replay. Preserve original
records and do not bypass duplicate protection.

## Final technical acceptance checklist

| Area | Result |
| --- | --- |
| Updated A=Sol, B=Astra, High mapping | Recorded in versioned private amendment; original provenance retained |
| Actual UI models/versions/High settings | Researcher-reported; not independently verified |
| Actual filesystem/network/memory/custom-instruction isolation | Researcher-reported; no enforcement/session telemetry supplied |
| Frozen package files and scientific material | Verified; identical between judges |
| Strict original return-root layout | Initially contained duplicate transport files; later cleanup/Finder metadata documented; no silent inventory exemption |
| Strict validation after transparent projection | Passed with original manifests/scientific/raw bytes unchanged |
| Seven assigned tasks and all criteria per judge | Verified: 14 reviews, 92 assessments |
| Batch order 3/3/1 and receipts | Verified from submissions, raw hashes and receipts |
| Preservation through resumption | Current copies/snapshots agree; authenticated interval/chronology proof unavailable |
| Complete/incomplete distinction | Verified: 12 complete, 2 incomplete; unresolved criteria preserved |
| Five manual indications/two additional errors | Preserved exactly under existing counting contract |
| Trusted import/provenance/candidate attribution | Passed for both, assigned through amended private metadata |
| Duplicate import protection | Passed; second imports rejected, originals retained |
| Aggregation and binary mapping | Passed; incomplete → no status; flags/errors do not override |
| Excel-ready intermediate | Exact A:K rows and structured sidecars verified; native import not claimed |
| Six main packages and eligibility/batch/order/blinding | Passed, unchanged, no smoke/human/private data in judge inputs |
| Scientific review/calibration/metrics/adjudication | None newly performed |
| Experimental freeze/main execution | Researcher decision remains pending; not declared or started here |

No unresolved implementation blocker remains for the verified workflow. The
documented limitations concern return-folder hygiene, absent independent execution/
chronology evidence, researcher adoption of the current private assignment at
freeze, and native Excel handoff. The two scientific incomplete reviews and all
manual flags remain legitimate unadjudicated scientific outcomes, not technical
failures. The readiness assessment is a technical recommendation, not formal
researcher approval to freeze or begin the main evaluation.

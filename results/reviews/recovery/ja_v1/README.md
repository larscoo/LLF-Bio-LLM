# Judge A technical recovery — 2026-12-01

All three returns have been technically recovered, independently validated,
trusted-imported, aggregated and exported with the unchanged frozen validator
and importer. **Actual execution configuration and final experimental acceptance
remain pending.** No inference, scientific adjudication or final human review
workbook/mapping was produced.

Paths below are repository-relative unless explicitly local to this report.
This recovery directory and the imports contain researcher-side provenance and
candidate identities; do not distribute them to blinded judges.

## Verified results

| Candidate | Candidate model assignment | Reviews expected / valid / complete | Criteria expected / validated | Incomplete / invalid / missing / duplicate | Manual flags / additional errors |
|---|---|---|---|---|---|
| 01 | GPT-OSS-120B | 140 / 140 / 140 | 920 / 920 | 0 / 0 / 0 / 0 | 8 / 2 |
| 02 | Qwen3.5-122B | 133 / 133 / 133 | 870 / 870 | 0 / 0 / 0 / 0 | 1 / 1 |
| 03 | Qwen3.5-9B | 79 / 79 / 79 | 500 / 500 | 0 / 0 / 0 / 0 | 0 / 0 |
| Total | | 352 / 352 / 352 | 2290 / 2290 | 0 / 0 / 0 / 0 | 9 / 3 |

Manual flags include criterion and additional-error flags. They are preserved
scientific review data, not technical validation failures or adjudicated facts.
All first-seen task orders match issued task order; batch sizes are 14 x 10,
13 x 10 + 3, and 7 x 10 + 9. Accepted records, submissions, hash-authenticated raw
archives, checks, persistence receipts and completion reports agree in the clean
views. Every exported criterion row was compared field-by-field with canonical
accepted records; JSON and parsed TSV agree. Ordinal and binary records are
provisional (`confirmed_by_researcher: false`), not final scientific metrics.

## Preservation and canonical evidence

`original_returns.zip` contains all 642 original returned files, including ZIPs,
nested extracted copies, configuration, competing consolidated records and errata.
SHA256: `370b600fcaca3e40c57afda057728cb8641be12eff47c9ad5a64082c8def6364`.
`preservation.json` records every original file hash, size, mode and modification
time, and the original Git state. `baseline.json` records the 5514 pre-existing
repository files. Unrelated `results/tests/` already existed and was preserved.

The 66 missing issued files were restored byte-for-byte from Git commit
`ddd24147a809796619a5663e5dfc57a195a1b956` to:
`results/reviews/rubric_v2_standalone_v1_1/judge_review_packages/judge_a/candidate_01`,
`candidate_02`, and `candidate_03`. All three match private frozen assignment
hashes. `issued_restoration.json` records file and manifest verification.
Original returned trees, existing master workbooks, frozen rubric, prompts,
reference evidence, private configuration and Judge B packages were not changed.
The sole changed retained pre-existing repository file is `.gitattributes`, scoped
to new recovery/import artifacts. An ephemeral Excel owner/lock file under the
unrelated synthetic test directory existed at baseline and is now absent; this
task did not remove or recreate it, and its actor is unverified. The synthetic
workbook and all other pre-existing artifacts remain byte-identical. See
`preservation_check.json` for the final comparison.

### Candidate 01

The canonical `VC-H2` justification for `hamming-c6de69a3bf1e0834` is the accepted
record corroborated by submissions, parsed raw archives and successful receipts.
Its text is:

> Positions 26, 27 and 28 match (C, T and A, respectively), and position 29 differs (T versus G). The input therefore has 19 mismatches.

The competing `reviews.jsonl` uses `(A, C and T, respectively)` and
`(A versus G)` instead. This is the only differing field; ratings agree. Both
original versions and hashes are in `discrepancies/c01_justification.json`,
`c01_reviews.jsonl` and `c01_accepted.json`. Selection follows the persistence
protocol; neither statement was scientifically corrected or endorsed.

All 14 hash-named raw archives have exact CRLF reconstructions matching their
pre-existing filename SHA256 values. Their 14 corresponding submissions were
restored to identical authenticated bytes in the clean view only. Parsed JSONL
records are identical before/after. Original LF files remain untouched.

### Candidate 02

The ZIP manifest SHA256 is
`fb605e4b4aa4d1fb8896f713860fd9b56f6f1f7a993411650bfd6d22a8bcfc68` (CRLF);
the authenticated issued manifest is
`aec52c32220cd326f8324052112fc2e805cadb986bf370e8d9ccf9ca3e7e27d1` (LF).
Only physical line endings differ and parsed manifests agree. All 21 ZIP frozen
content files match issued hashes. The clean view uses the exact issued manifest.
ZIP/output copies were compared without normalizing the preserved source.

### Candidate 03

ZIP, nested extracted package and top-level copies were reconciled as transport
copies of one review set, never independent reviews. See `recovery.json` for
exact byte/EOL comparisons and excluded-file inventories.

`errata.json` proposes a scientific/computational correction to reviewer
verification prose for `motivsuche-ad0be391f6effce6`, `VC-M1`: the windows starting
at 4, 12, 13 and 16 are stated as ACTC, AAGC, AGCA and AGCG; the earlier prose
omitted position 13 and miscopied position 12. Only position 4 matches ACTC.
The proposed status remains Correct. **The errata was not applied**; researcher
review is required. The accepted assessment and original manual flags remain
unchanged. `discrepancies/c03_errata_relationship.json` records the relationship.

## Outputs and exact locations

| Candidate | Clean authenticated return | Trusted import (includes validation/aggregation) | Excel-ready JSON and TSV | Disposable metadata-only master copy |
|---|---|---|---|---|
| 01 | `results/reviews/recovery/ja_v1/r/c01` | `results/reviews/imports/ja_01` | `results/reviews/imports/ja_01/excel_ready/worksheet_rows.json` and `worksheet_rows.tsv` | `results/reviews/recovery/ja_v1/xlsm/c01_Metadata_Synced.xlsm` |
| 02 | `results/reviews/recovery/ja_v1/r/c02` | `results/reviews/imports/ja_02` | `results/reviews/imports/ja_02/excel_ready/worksheet_rows.json` and `worksheet_rows.tsv` | `results/reviews/recovery/ja_v1/xlsm/c02_Metadata_Synced.xlsm` |
| 03 | `results/reviews/recovery/ja_v1/r/c03` | `results/reviews/imports/ja_03` | `results/reviews/imports/ja_03/excel_ready/worksheet_rows.json` and `worksheet_rows.tsv` | `results/reviews/recovery/ja_v1/xlsm/c03_Metadata_Synced.xlsm` |

Each import contains `validated_reviews.jsonl`, empty `invalid_records.jsonl`,
`validation_report.json`, `import_manifest.json`, `aggregations.jsonl`, preserved
`raw_returned_outputs/`, and Excel sidecars. Immutable duplicate-protection
receipts were created under
`results/reviews/rubric_v2_standalone_v1_1/import_history/`.
`postprocessing.json` records comparison results. `c01_preflight.json` through
`c03_preflight.json` record independent frozen/package/persistence validation.

## Workbook reconciliation and exact manual transfer

All 46 criterion IDs, dimensions, descriptions and applicability fields, and the
status lists, agree between the current authoritative template, frozen catalog
and issued judge rubric. The source masters have stale transcription metadata.

Original masters (unchanged):

- 01: `results/runs/gpt-oss-120b/full/prompt2/Review_gptoss-120_Rubric_v2.0.xlsm`
- 02: `results/runs/qwen3.5-122b/full/Review_qwen35-122b_Rubric_v2.0.xlsm`
- 03: `results/runs/qwen3.5-9b/full/prompt2/Review_qwen35-9b_Rubric_v2.0.xlsm`

Each disposable copy updates 152 metadata cells: on each A and B criterion sheet,
57 descriptions (RE-T2, RE-T3, VC-T2) and 19 VC-T2 applicability cells to `always`.
The first transcription task and hidden criterion template were already current.
Exact before/after cells are in `c01_master_reconciliation.json` through c03.

Only metadata E/F was changed. Reviewer G:K fields, candidate inputs, answer
correctness, human-confirmed fields, formulas, validation, conditional formatting,
sheet states, VBA, names, navigation relationships and all other native ZIP parts
were verified preserved. XML schema ordering checks pass on all six sheets in
each copy. **No Judge A ratings have been transferred to these XLSM files.**
Programmatic checks do not establish native Excel compatibility. This task uses
the authorized native-transfer fallback, not a claim of completed scored masters.

1. Open the matching disposable metadata-synced copy in native Microsoft Excel.
   Confirm no repair warning; save to a new scored-copy name. Preserve originals.
2. Import the candidate's `worksheet_rows.tsv` into a separate staging workbook
   using UTF-8, tab separator, quoted multiline fields, **all 11 columns as TEXT**.
   Check exactly 920/870/500 data rows and 11 columns. Preserve blanks, Unicode
   and embedded line breaks; never execute scientific text as formulas. The JSON
   is the lossless primary source if the TSV import does not retain these values.
3. For this explicitly authorized Judge A transfer, use **Kriterienbewertung A**
   in the disposable copy. Match the full tuple `(Aufgabentyp, Task-ID,
   Kriterium-ID)` (A/B/C), not row order, row number or shortened IDs. Require
   exactly one source and destination per key and identical A:F metadata. Stop
   on duplicates, missing destinations, nonblank target G:K or metadata mismatch.
4. Copy values for G:K only: Status, Begründung, Evidenz (Zitat), Geprüft,
   Reviewer-Notiz. Export order is accepted-file order, not master worksheet
   order. Leave excluded/unmatched master tasks blank: candidate 02 has 50
   unmatched criterion placeholders and candidate 03 has 420 (masters each have
   920 rows). Do not call excluded responses Incorrect, Missing or reviewed.
5. Preserve `manual_review_and_verification.jsonl` beside the scored workbook,
   and retain original accepted records and c03 errata separately. A:K does not
   carry all manual flag, additional-error and verification fields; do not merge
   or invent reviewer notes to simulate lossless transfer. Keep B G:K and existing
   confirmed explanation classifications untouched. If recording reviewer
   identity, explicitly state execution confirmation pending rather than claiming
   verified Sol/High.
6. Verify 140/133/79 represented tasks, 920/870/500 populated keyed criterion
   rows and field-for-field equality to the export. Recalculate native formulas,
   test navigation, dropdowns, formatting and save/close/reopen with macros
   preserved. Formula results are provisional; no human-confirmed classification
   should be populated. Retain technical/manual flags outside the main labels.

## Actual execution metadata and pending decisions

`metadata/c01.json` through c03 record intended GPT-6.2 Sol/High separately from
actual settings. Actual model, effort, version, environment, session and times
remain null; researcher confirmation and supporting evidence are pending. Local
configuration hashes are evidence of saved files only, not proof of execution.
All imports explicitly record `execution_metadata_complete: false`.
The existing importer permits this state; no requirement was bypassed.

Obtain a per-run researcher statement about actual model/effort/environment,
available session/time evidence and isolation. Record unavailable evidence as
unavailable; do not reconstruct it from filenames. Preserve each statement as a
new dated, hash-bound provenance amendment referencing the original import and
receipt. The frozen importer has **no metadata amendment interface**. Reimporting
the same review snapshot with changed metadata is correctly refused. Do not edit
the original import/ledger or bypass duplicate protection.

The later human-review loader currently requires model/High confirmation in the
original import metadata and will refuse these pending imports. Consuming a
subsequent confirmation amendment therefore requires an explicitly approved
follow-up with versioned provenance handling; it was not silently implemented.
No final experimental acceptance can be given now. C03's proposed scientific
errata and all manual flags also remain researcher decisions, not transport fixes.

## Implementation, repeatable checks and regression

New implementation: `llm_experiments/judge_handoff.py` (archive, explicit clean
projection, preflight, exact hash-proven CRLF reconstruction and metadata-only
master copies), with eight targeted tests in `tests/test_judge_handoff.py`.
`recover_returns.py` records the specific A reconstruction and checks existing
stages rather than overwriting conflicting evidence. It is not an import rerun.

Read-only authenticated revalidation (use a fresh output filename):

```sh
python3 -B -m llm_experiments.judge_handoff preflight \
  --experiment results/reviews/rubric_v2_standalone_v1_1 \
  --package-id judge_a_candidate_01 \
  --package results/reviews/recovery/ja_v1/r/c01 \
  --output /tmp/ja_c01_recheck.json
```

For c02/c03 substitute both package ID and directory. Imports, aggregations and
exports already exist; no processing rerun is required. See
`docs/judge_return_handoff.md` for the existing first-return B import commands.

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_judge_handoff -v
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

Targeted: **8/8 pass**. Full regression: **315 tests; 313 pass, 1 failure,
1 error**. Restoring missing issued A material resolves eight of the ten prior
artifact-test issues. The remaining two concern pre-existing historical smoke
evidence, outside this recovery; those sources were preserved:

- `test_actual_persisted_results_and_all_criterion_records_retained`: historical
  smoke raw batch/receipt inconsistency (`Missing or inconsistent raw batch/receipt`).
- `test_exact_projection_and_transport_extras_are_explicit_not_silently_repaired`:
  historical archived inventory differs from its snapshot (including `.DS_Store`
  and previously renamed paths). No silent repair or baseline update was made.

The complete output is preserved in `regression.txt`; targeted output in
`targeted_tests.txt`. `git diff --check` and new-path portability checks are
recorded in `preservation_check.json`. All new generated paths are Windows-safe
and <=150 repository-relative characters. Original restored frozen paths retain
their authenticated names; use short external workspaces/ZIP transport.

`python3 -B results/reviews/recovery/ja_v1/verify_recovery.py` repeats the read-only
source/archive, trusted-preflight/import, aggregation, exact export and path
checks without overwriting the saved evidence.

## Readiness decisions

- Scientific review coverage: **COMPLETE**, structurally; scientific claims and
  manual flags are not adjudicated.
- Technical recovery: **COMPLETE** for all three A returns.
- Trusted import: **COMPLETE**, with actual execution metadata explicitly pending.
- Excel delivery: **VALIDATED JSON/TSV READY**; metadata-only XLSM copies ready for
  the native manual procedure; scored master transfer/native acceptance pending.
- Execution configuration confirmation: **PENDING for all three runs**.
- Judge B: **ISSUED PACKAGES VERIFIED; TECHNICALLY READY TO START** with the
  standardized handoff, actual session configuration checks and first-return
  acceptance checkpoint. A's unknown execution configuration remains a separate
  final experimental-acceptance limitation.

No final experimental acceptance is declared.

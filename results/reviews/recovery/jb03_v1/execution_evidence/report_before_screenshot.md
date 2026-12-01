# Judge B candidate_03 — technical acceptance passed

**The remaining Judge B runs, candidate_02 and candidate_01, can proceed under
the documented per-session configuration and handoff procedure.** The first
return passes technical authentication, persistence validation, trusted import
and export. Actual execution-setting confirmation for candidate_03 remains
pending; this is not final experimental acceptance.

All paths below are repository-relative. No individual scientific ratings,
explanation classifications, classification distributions or scientific metrics
are disclosed or interpreted in this report. Scientific records remain in their
required preserved/import/export artifacts.

## Verified technical coverage

| Requirement | Expected | Independently verified |
|---|---:|---:|
| Review coverage | 79 | 79 structurally valid reviews |
| Complete reviews | Preserve actual state | 79 |
| Legitimately incomplete reviews | Preserve actual state | 0 |
| Criterion assessments | 500 | 500, with unique task/criterion bindings |
| Missing tasks | 0 | 0 |
| Invalid reviews | 0 | 0 |
| Duplicate tasks | 0 | 0 |
| Batches | 8 | 8: 10, 10, 10, 10, 10, 10, 10, 9 |
| Frozen content hashes | Exact issued assignment | 21/21 content files plus manifest authenticate |
| Issued task order | Exact order | Pass |
| Accepted/submission/raw/receipt/check consistency | Exact persistence protocol | Pass |
| Completion report consistency | Match independent validation | Pass |
| Trusted import | Validated original assessments | Pass, 79 reviews / 500 criteria |
| Deterministic ordinal/binary aggregation | Shared unchanged Rubric v2.0 | 79 records, independently reproduced |
| Excel-ready export | Original criterion fields | JSON and TSV contain all 500 rows; exact field equality |
| Actual snapshot duplicate-import protection | Refuse repeat without ledger mutation | Pass |

Manual-review flags, additional-error records and verification calculations are
preserved exactly in canonical records and export sidecars. They were not
adjudicated or treated as technical corruption. The regression tests also verify
that legitimate unresolved/incomplete scientific assessments remain incomplete.

## Authorized relocation and byte preservation

Original transport path:
`results/reviews/rubric_v2_standalone_v1_1/judge_review_packages/judge_b/candidate_03/judge_b_candidate_03.zip`

Approved destination:
`results/reviews/recovery/jb03_v1/judge_b_candidate_03.zip`

SHA256, identical before and after relocation:
`7a38abfd97af1191c8539a0f5246f82df1ee77aff8ff10f2a07ec597e6d7acb9`

The researcher explicitly authorized this single non-frozen file relocation in
the conversation on 2026-12-01. `relocation.json` records authorization, both
paths, both hashes and preservation checks. No other original file was moved or
rewritten. All remaining 134 original package files are byte-identical to the
original archive. The previously blocking extra-file condition is resolved
without modifying a validator or frozen file.

The original 135-file preservation archive remains:
`results/reviews/recovery/jb03_v1/original_return.zip`

Its SHA256 remains:
`997c8eb521b97955fcf36b2daf72b0ac6c05bdfcb656dcf6bdc8c64d1d30655e`.
It includes the transport ZIP at its original relative path, preserving original
provenance. `preservation.json` remains the original stopped-state snapshot;
`REPORT_before_relocation.md` preserves the earlier blocked report.

The handoff utility separately archives the post-relocation 134-file package in
`h/original.zip`, SHA256
`d34ba33e1b1627b95f3cf64ea38cde7863c160052d015c269b9da2f61065d24d`.
Every source, raw, submission, accepted, receipt and completion byte agrees with
the clean working view. No EOL reconstruction or normalization was necessary.

Issued manifest SHA256:
`bfe018bd0ca5396c43c2ba0d672afcac3dc2d1d0b7d3ba4d20dc2eb7ea49c4e0`.
The unchanged strict authenticator verifies the original frozen assignment path
and the clean return against its private assignment and scientific freeze.

## Execution metadata: explicit remaining limitation

- **Intended assignment:** GPT-6.2 Astra, High reasoning effort, Codex, from the
  existing researcher-approved configuration.
- **Researcher-reported actual information:** the completed run used Astra.
- **Independently established:** frozen assignment, complete task coverage and
  byte/persistence consistency. These do not prove model or reasoning settings.
- **Unavailable:** independently verified actual model/version, actual reasoning
  effort, session ID, start/end times and isolation evidence. The return and its
  completion report provide no execution metadata fields or separate evidence.

Actual model, effort, environment, session and timestamps remain null in
`execution_metadata.json`; researcher-reported model family is stored separately.
The import explicitly records `execution_metadata_complete: false` and pending
confirmation. The existing importer permits this state, as exercised by its
unchanged tests. No requirement was bypassed and no missing settings fabricated.

Obtain a per-session researcher confirmation and supporting evidence where
available. Preserve later confirmation as separate provenance; do not overwrite
the pending import/receipt or bypass duplicate protection to change metadata.
The existing importer has no metadata-amendment interface, and the final human
generation gate still requires approved model/effort metadata in all six imports.
A separately approved versioned confirmation workflow will be needed before
that downstream gate can consume subsequent amendments. No final human
generation or scientific experimental acceptance is declared here.

## Exact artifacts

| Artifact | Path |
|---|---|
| Active original return / frozen assignment | `results/reviews/rubric_v2_standalone_v1_1/judge_review_packages/judge_b/candidate_03/` |
| Original complete archive | `results/reviews/recovery/jb03_v1/original_return.zip` |
| Relocated original transport ZIP | `results/reviews/recovery/jb03_v1/judge_b_candidate_03.zip` |
| Relocation authorization/checksums | `results/reviews/recovery/jb03_v1/relocation.json` |
| Strict issued authentication | `results/reviews/recovery/jb03_v1/authentication.json` |
| Clean handoff package | `results/reviews/recovery/jb03_v1/h/package/` |
| Handoff archive / report | `results/reviews/recovery/jb03_v1/h/original.zip` and `h/handoff.json` |
| Private-authenticated preflight | `results/reviews/recovery/jb03_v1/preflight.json` |
| Private execution metadata / evidence inventory | `results/reviews/recovery/jb03_v1/execution_metadata.json` and `execution_evidence.json` |
| Trusted import, validation and preserved raw outputs | `results/reviews/imports/jb_03/` |
| Canonical imported records | `results/reviews/imports/jb_03/validated_reviews.jsonl` |
| Deterministic aggregation records | `results/reviews/imports/jb_03/aggregations.jsonl` |
| Excel-ready JSON | `results/reviews/imports/jb_03/excel_ready/worksheet_rows.json` |
| Excel-ready TSV | `results/reviews/imports/jb_03/excel_ready/worksheet_rows.tsv` |
| Manual-review and verification sidecars | `results/reviews/imports/jb_03/excel_ready/manual_review_and_verification.jsonl` |
| Export provenance | `results/reviews/imports/jb_03/excel_ready/export_manifest.json` |
| Actual duplicate rejection and ledger preservation | `results/reviews/recovery/jb03_v1/duplicate_check.json` |
| Independent source/import/export checks | `results/reviews/recovery/jb03_v1/verification.json` |
| Regression output | `results/reviews/recovery/jb03_v1/tests.txt` |
| Final source/path preservation checks | `results/reviews/recovery/jb03_v1/final_checks.json` |

The one newly appended import receipt is:
`results/reviews/rubric_v2_standalone_v1_1/import_history/775c64b49c725119d7aa182f7a957037cabb1474bc948e5f7ff022dd66517c59.json`.
All pre-existing receipts are unchanged. Attempting to import the identical
actual snapshot into a fresh output directory was rejected before creating that
directory or altering any ledger entry. No master workbook was populated.

## Regression and reproducible verification

**45 relevant tests passed; no new failures or skips.** Coverage includes the
handoff/archive/EOL/provenance checks, portable criterion validation, scientific
incompleteness, persistence/revision behavior, trusted import/tampering/duplicates,
aggregation precedence, safe Excel export and frozen six-package integration.
No validator, importer, rubric, scientific prompt or test was modified.

Executed from the repository root:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest \
  tests.test_judge_handoff \
  tests.test_judge_standalone.PortableReviewContractTests \
  tests.test_judge_standalone.PersistenceImportTests \
  tests.test_judge_standalone.GeneratedPackageTests.test_six_packages_identical_scientific_files_and_exact_blinded_inputs \
  tests.test_judge_standalone.GeneratedPackageTests.test_standalone_utilities_run_in_isolated_directory_without_repository \
  tests.test_judge_v20 \
  tests.test_rubric_v20.RubricV20Tests.test_aggregation_matches_workbook_precedence \
  tests.test_rubric_v20.RubricV20Tests.test_explicit_aggregation_regression_matrix -v
```

The previously documented historical smoke raw/receipt and archived-inventory
issues were not repaired or rerun as this candidate's acceptance checks. The
initial-distribution lifecycle assertion that every review_outputs directory must
be empty is no longer applicable after a run and remains unchanged. Those tests
are not relabelled passing. This is a scoped regression result, not a claim that
the full repository suite passes. No CAEER/agreement or scientific-result metric
command/test was executed.

Read-only verification can be repeated without importing again:

```sh
python3 -B results/reviews/recovery/jb03_v1/verify_acceptance.py
```

It authenticates frozen sources, checks archives and every original byte,
reproduces aggregation internally without displaying classifications, compares
all 500 JSON/TSV criterion rows and scientific sidecars exactly, and verifies
existing ledger/tracked-file preservation. The helper writes nothing.

## Proceed decision

**YES — candidate_02 and candidate_01 can proceed.** This first-return technical
handoff/import/export checkpoint passed. Before each new session, verify and
record the intended Astra/High settings and available session/environment evidence
as required by `docs/judge_return_handoff.md`. Return complete packages with ZIPs
outside frozen package roots, preserving raw bytes and receipts.

Candidate_03 actual execution confirmation remains pending for final scientific
acceptance and downstream human generation; it is not silently inferred from
successful structural validation. Existing Judge A metadata and human native
import issues remain separate downstream limitations. No further model run was
initiated here.

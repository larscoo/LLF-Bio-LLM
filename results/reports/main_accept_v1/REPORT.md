# Consolidated main-evaluation technical acceptance — 2026-12-01

**All six trusted main assignments pass technical acceptance:** 704 reviews and
4,580 criterion assessments, with zero missing, invalid, duplicate or scientifically
incomplete reviews. This establishes structural/persistence/provenance integrity,
not scientific truth or final experimental acceptance. Final human generation
remains blocked by execution-evidence, native import and research-decision gates.

The blinded workload comparison is in `WORKLOAD.md`; execution status is in
`EXECUTION.md`. The latter and this technical report contain package provenance
and must stay researcher-side. No individual response identities, scientific
ratings, classification distributions, disagreement directions or model-specific
disagreement counts are reported.

## Independently verified assignments

| Assignment | Expected reviews | Valid / complete | Incomplete | Criteria | Missing / invalid / duplicate | Preflight / receipt / aggregation / exports |
|---|---|---|---|---|---|---|
| judge_a_candidate_01 | 140 | 140 / 140 | 0 | 920 | 0 / 0 / 0 | Pass |
| judge_a_candidate_02 | 133 | 133 / 133 | 0 | 870 | 0 / 0 / 0 | Pass |
| judge_a_candidate_03 | 79 | 79 / 79 | 0 | 500 | 0 / 0 / 0 | Pass |
| judge_b_candidate_01 | 140 | 140 / 140 | 0 | 920 | 0 / 0 / 0 | Pass |
| judge_b_candidate_02 | 133 | 133 / 133 | 0 | 870 | 0 / 0 / 0 | Pass |
| judge_b_candidate_03 | 79 | 79 / 79 | 0 | 500 | 0 / 0 / 0 | Pass |

Per judge totals are 352 reviews and 2,290 criteria. For each candidate, both
judges have identical eligible task sets and input/reference objects. Issued task
order and persistence are complete: candidate_01 has 14 batches of 10,
candidate_02 has 13 batches of 10 plus 3, and candidate_03 has 7 batches of 10 plus 9.
Candidate-specific eligibility differences remain intentional; excluded responses
were not replaced or treated as missing evaluations.

Checks used the unchanged private freeze, package authenticator, preflight,
structural validator and verified-import utility. Every accepted review equals
its canonical clean return; every raw/submission/check/receipt/completion file
matches its archived imported counterpart. Assessment snapshot fingerprints,
import-manifest hashes, ledger receipts and destination identities match.
No successful import was repeated and no ledger entry was created or changed.

Stored ordinal/binary aggregations were independently reproduced in memory with
the frozen Rubric v2.0 implementation. Every JSON/TSV A:K row and manual/error/check
sidecar equals the imported assessment fields; all 4,580 criterion keys are unique
within their assignment. Export manifests match the validated review source
hashes. Aggregated results remain unconfirmed scientific judgments; their labels
and distributions are not disclosed here.

The authoritative template, derived rubric, scientific prompt, operational
instructions, output schema and frozen tools authenticate against issued hashes.
The two judge packages for each candidate contain identical frozen scientific
files. All 431 original read-only scientific source files and all three original
master workbook/source hashes match frozen provenance. No source workbook,
reference evidence, rubric, instruction, assessment or scientific flag was changed.
Manual flags and additional errors remain exactly as recorded, with no adjudication.

## Blinded workload planning

| Disagreement policy | 10% + mandatory: responses / criteria | 15% + mandatory: responses / criteria | Increment: responses / criteria |
|---|---|---|---|
| none | 46 / 298 | 64 / 416 | 18 / 118 |
| binary | 62 / 431 | 79 / 543 | 17 / 112 |
| ordinal | 75 / 542 | 91 / 645 | 16 / 103 |
| criterion | 117 / 801 | 130 / 886 | 13 / 85 |
| binary, ordinal | 75 / 542 | 91 / 645 | 16 / 103 |
| binary, criterion | 117 / 801 | 130 / 886 | 13 / 85 |
| ordinal, criterion | 117 / 801 | 130 / 886 | 13 / 85 |
| binary, ordinal, criterion | 117 / 801 | 130 / 886 | 13 / 85 |

The no-disagreement scenario is a comparison baseline, not a policy decision.
All cases are deduplicated across sample, disagreement and mandatory groups.
The full report includes per-category response counts, criterion-row workloads,
selection overlaps and incremental extension details. The immutable samples
remain 38/57 responses; optional overlapping human review stays disabled.
The original 10% validation population remains separately identifiable.

The planning audit uses existing selectors only after strict six-import technical
verification. It does not invoke pseudonymization, generate a human mapping, or
change the production loader. Its generation gates remain in force.

## Execution evidence and acceptance boundary

All three Judge A actual configurations remain unconfirmed. All three Judge B
sessions have researcher-provided post-completion Astra High screenshots, qualified
as selector/UI observations only. No session has independent full-execution
configuration proof or authenticated start/end/session evidence. The displayed
ChatGPT branding versus intended Codex environment remains unconfirmed, not silently
resolved. The new hash-bound `execution.v1.json` index is supplementary only.
See `EXECUTION.md` and `docs/execution_evidence.md`; no original metadata or receipt
was changed and no final experimental acceptance is declared.

## Human-review readiness

| Area | Current verified status |
|---|---|
| Native opening, layout, navigation, saving/reopening | Researcher previously accepted native usability; no new GUI session was performed |
| Issued VBA retention | Generator preserves original VBA; synthetic regression passes |
| Native-saved VBA integrity | Blocked: native-saved binary differs; strict gate reports Human workbook VBA changed; semantic equivalence unverified |
| RE and VC dropdowns | Issued lists pass tests. Native-saved Kriterienbewertung A!G5:G7 has RE options on VC-T1/VC-T2/VC-T3; three functional differences persist |
| Native formulas and immutable inputs | All six sheets retain formulas; no immutable question/explanation/ID/assignment difference in the rechecked synthetic workbook |
| Native conditional formatting | Three VC cells also carry RE rules; preserved shared styles do not excuse wrong dropdowns. Other effective formatting agrees |
| Trusted native-saved import | Not passed; strict VBA gate remains. Manual supporting fields are incomplete; none invented |
| Programmatic synthetic import / finalization / unblinding | Existing isolated controls and current regression pass; they do not establish native acceptance |
| Blinding | Opaque IDs, explicit field projection, private mappings, separated references and explicit unblinding gates covered by synthetic tests; organizational self-blinding limits remain |
| Incremental 10%-to-15% extension | Synthetic tests pass for deduplicated supplements, retained ratings/notes/IDs and distinct 10%/15% analysis populations |
| Shared editing | No new simultaneous multi-user native Excel/OneDrive test; supported behavior must remain independently acceptance-tested |
| Final distribution | Not generated; six technical imports alone do not satisfy all gates |

The native recheck used the unchanged synthetic manual submission and pinned
layout 2.0 private fixture, not real scientific human data. The complete diagnostic
is `native/staging_report.json`; raw staging rows are synthetic only. It preserves
unassessed/partial records without creating a trusted import or ledger receipt.
Binary inequality alone does not prove that VBA source changed. No semantic
exception, macro replacement, dropdown repair or validation bypass was applied.

## Tests and remaining regressions

**71 relevant tests pass** in `regression_final.txt`: selection, workbook/import
safeguards, notes, six-import gates, incremental extension, native staging,
handoff, portable criterion validation, persistence, import/tamper/duplicate,
frozen package integration, aggregation and five new supplemental-evidence tests.
No scientific performance metric module was run.

Three separately targeted, pre-existing artifact/lifecycle checks still fail
(`known_failures.txt`; two failures and one error):

1. `test_actual_persisted_results_and_all_criterion_records_retained`: historical
   smoke raw batch/receipt inconsistency.
2. `test_exact_projection_and_transport_extras_are_explicit_not_silently_repaired`:
   historical smoke inventory/archive divergence, including .DS_Store/renamed paths.
3. `test_preserved_sources_unchanged_and_no_reviews_generated`: the initial issuance
   assertion expects empty review_outputs despite now-completed main evaluations;
   its preserved-source hash checks pass before that lifecycle assertion fails.

No baseline, scientific validator or assertion was weakened to obtain passing
tests. These are separate from six-assignment current preflight, which passes.
The repository as a whole is not claimed fully green. The initial new-test fixture
mistakenly used the production exclusive-write helper for repeated disposable
fixture updates; that fixture-only issue was corrected, and all 71 tests then
passed. The initial log remains in `regression.txt`.

## New artifacts and reproducibility

All paths in this report are repository-relative.

- `verified/acceptance.json`: exact technical checks and hash-bound import/receipt,
  aggregation, frozen source and export references for all six assignments.
- `verified/workload.json`: blinded, counts-only groups, overlaps and all eight policies.
- `source_check.json`: original scientific source and master hash verification.
- `execution.v1.json` / `execution_check.json`: supplementary evidence index and validation.
- `native/staging_report.json`: independently repeated native synthetic diagnostic.
- `regression_final.txt`, `evidence_tests.txt`, `known_failures.txt`: current test evidence.
- `preservation.json`: final comparison against the pre-task file inventory.
- `artifact_manifest.json`: hash-bound deliverable inventory, not an import ledger.

New implementation is additive: the read-only audit helper in this directory,
`llm_experiments/execution_evidence.py`, `tests/test_execution_evidence.py`, and
`docs/execution_evidence.md`. Existing scientific implementations, generation/import
logic, frozen artifacts and prior reports are untouched. The final preservation
check records all protected baseline files and new Windows-safe path lengths.

Reproduce technical/count verification with a fresh output destination:

```sh
python3 -B results/reports/main_accept_v1/audit.py \
  --output /NEW/REPOSITORY/REPORT_DIRECTORY
python3 -B -m llm_experiments.execution_evidence \
  --index results/reports/main_accept_v1/execution.v1.json
```

Do not rerun imports or overwrite these reports. The exact scoped test invocation
is retained in `test_commands.txt`.

## Remaining blockers and approval boundary

1. Obtain the missing per-session actual-execution confirmations/evidence, retain
   screenshot limitations and investigate the unconfirmed execution environment.
   Approve/test a versioned downstream supplement consumer before it can satisfy
   the existing production metadata gate; this task has not enabled one.
2. Resolve native VBA integrity under an approved compatibility policy, restore
   VC-only dropdowns in a new disposable test copy, and pass trusted import of
   properly supported native-entered assessments. Preserve original native bytes.
3. Explicitly approve the disagreement selection policy and assign primary human
   reviewers to the seven task categories. Optional reviewer overlap remains off.
4. Historical smoke evidence inconsistencies and the issuance-only lifecycle test
   remain unresolved regression issues; preserve them for separate investigation.

No final human workbook, actual private response mapping, scored master workbook,
scientific adjudication, performance metric or new LLM evaluation was produced.
**Technical acceptance: passed for all six assignments. Final experimental
acceptance and final human-package generation: not granted.** Await explicit
researcher approval of policy and reviewer assignments; do not generate a package
merely because workload counts have been calculated.

# Main evaluation acceptance update — execution revision 2 — 2026-12-01

**All six reported configurations are now recognized by the versioned human-review
configuration gate.** Judge A has three provided completed-run configuration
records matching GPT-6.2 Sol / High. Judge B has explicit researcher confirmation
of GPT-6.2 Astra / High with settings unchanged throughout all three runs,
supported by the previously archived screenshots.

This is not independent full-execution verification or final experimental
acceptance. The original six trusted imports, 704 reviews, 4,580 criterion records,
aggregations, exports, execution metadata and ledger receipts remain unchanged.
No successful import was repeated and no scientific rating, classification or
performance metric is disclosed or computed.

## Configuration acceptance and evidence scope

| Assignment | Settings matching intended assignment | Evidence class | Settings unchanged throughout run | Independent full-run verification | Configuration gate |
|---|---|---|---|---|---|
| judge_a_candidate_01 | GPT-6.2 Sol / High | Provided completed-run TOML record | Not stated | No | Satisfied as recorded settings |
| judge_a_candidate_02 | GPT-6.2 Sol / High | Provided completed-run TOML record | Not stated | No | Satisfied as recorded settings |
| judge_a_candidate_03 | GPT-6.2 Sol / High | Provided completed-run TOML record | Not stated | No | Satisfied as recorded settings |
| judge_b_candidate_01 | GPT-6.2 Astra / High | Explicit researcher confirmation + supporting post-completion screenshot | Explicitly confirmed | No | Satisfied as researcher-confirmed settings |
| judge_b_candidate_02 | GPT-6.2 Astra / High | Explicit researcher confirmation + supporting post-completion screenshot | Explicitly confirmed | No | Satisfied as researcher-confirmed settings |
| judge_b_candidate_03 | GPT-6.2 Astra / High | Explicit researcher confirmation + supporting post-completion screenshot | Explicitly confirmed | No | Satisfied as researcher-confirmed settings |

The read-only production context check passes for all six assignments and 352
eligible responses. It reuses the existing authenticated package/import, freeze,
scientific prompt, assessment, receipt, sample, source and master-association
checks, resolving only the qualified per-session settings through the new
hash-bound index. Original import `execution_metadata_complete` values remain
historical; no fabricated identifiers or timestamps were inserted to make them
true. Original import metadata is not replaced by the effective in-memory view.

The earlier consolidated audit omitted existing Judge A `*_review_run.toml`
files. `EXECUTION.md` corrects that finding and lists every original/archive
path and SHA256, the candidate association, supplied identifiers and limitations.
The original audit, index and supporting evidence remain byte-identical.

## Downstream safeguards and compatibility

The pinned `human_review.py`, `human_extension.py`, workbook implementation and
native test metadata remain unchanged. The new additive modules are
`llm_experiments/execution_confirmations.py` and
`llm_experiments/human_review_v2.py`. A new context loader is versioned explicitly
instead of changing implementation files already pinned by historical workbooks.

The supplement-aware route accepts the three supplied Judge A run records and
three explicit Judge B confirmations. Screenshot-only/pending evidence remains
pending; wrong sessions/imports, tampered sources, changed coverage, conflicting
models/effort, unbound statements and unsupported scope fail closed. Without
researcher approval the versioned generation API refuses before any context,
workbook or mapping is created. No generation CLI was added and no actual
creation API was invoked.

The original loader still rejects the original pending metadata, as expected;
the new consumer is explicit rather than an implicit fallback or override. A
future approved generation must use the versioned route. Incremental extension
can reuse the same qualified context through existing `extend_context`; the
legacy extension CLI was not redirected or weakened.

## Remaining missing/conflicting evidence and blockers

1. **Execution evidence limitations:** no independently authenticated full-run
   runtime logs or model build versions for any session. No start/end timestamps
   for any session. Judge A candidate_01 supplies chat/turn IDs and an environment
   descriptor as reported assertions; other identifiers remain absent. Judge B
   environment remains unspecified despite ChatGPT screenshot branding and the
   intended Codex environment. Underlying logs referenced by Judge A are not supplied.
2. **Reported ancillary configuration:** candidate_01 records an effective approval
   policy differing from its project policy and unverified effective memory status.
   These are preserved without adjudication; the model/High values are consistent.
   Reported package-level isolation is not independent proof of blinding or per-task
   isolation. Judge A does not explicitly assert unchanged settings throughout runs.
3. **Native human acceptance:** the previously verified VBA byte mismatch and three
   VC dropdown errors remain unresolved. This metadata update neither modifies the
   native workbook nor creates a new compatibility exception or acceptance pass.
4. **Research decisions:** disagreement policy and human reviewer assignments still
   require explicit approval; optional reviewer overlap remains disabled. Researchers
   retain the final decision about evidence sufficiency and experimental acceptance.
5. **Historical regressions:** three previously documented smoke-evidence/lifecycle
   failures remain unresolved and were not repaired or rerun as metadata fixes.

No conflict with the intended Sol/High versus Astra/High assignment was found.
These limitations distinguish reported/researcher-confirmed settings from
independent verification; they are not silently converted into scientific errors
or used to alter assessments. Final experimental acceptance is not declared.

## Tests and preservation

**77 relevant tests pass** (`regression.txt`): the previous 71 tests plus six
new synthetic supplement-consumption/generation-gate tests. They cover valid
reported settings, explicit statements, unchanged-setting scope, alias/task-count
association, original/import hash binding, unknown-field preservation, pending/
screenshot-only evidence, tampering, wrong imports and approval requirements.
No scientific performance-metric tests were run.

The actual six-import context check is in `human_gate_check.json`; a repeated
check against the finalized revision-2 index plus unchanged v1 behavior is bound
in `gate_verification.json`. Three TOML original/archive comparisons are in
`archive_integrity.json`. Existing technical acceptance and prior blinded workload
counts remain unchanged; no selection policy was silently adopted.

`preservation.json` records final comparison with the pre-task repository file
inventory, including all prior uncommitted work, original evidence, code, imports,
ledger entries and version-1 reports. `artifact_manifest.json` pins the new report/
source outputs. New paths use Windows-compatible names and short nesting.

## Exact outputs

All paths below are relative to the repository root.

- `results/reports/main_exec_v2/execution.v2.json`: finalized supplementary index;
  previous version remains `results/reports/main_accept_v1/execution.v1.json`.
- `results/reports/main_exec_v2/evidence/a01.toml`, `a02.toml`, `a03.toml`:
  exact archived Judge A source bytes; matching JSON files carry source extraction
  and original assignment/import/receipt/snapshot bindings.
- `results/reports/main_exec_v2/evidence/researcher_b.txt`: verbatim current Judge B
  confirmation; `b01.json`, `b02.json`, `b03.json` bind it per session.
- `results/reports/main_exec_v2/EXECUTION.md`: consolidated evidence/status audit.
- `results/reports/main_exec_v2/gate_verification.json`: current-index and legacy-gate proof.
- `results/reports/main_exec_v2/archive_integrity.json`: byte identity/checksums.
- `results/reports/main_exec_v2/regression.txt`: 77-test passing log.
- `docs/execution_confirmations.md`: supported versioned consumer and reproduction.

Original technical acceptance remains documented in
`results/reports/main_accept_v1/REPORT.md`; its blinded workload report is unchanged.
This new report supersedes its missing-Judge-A-evidence finding and pending
configuration-recognition conclusion, while preserving its historical bytes.

## Acceptance boundary

**Six-assignment technical acceptance: retained. Supplement-aware reported
configuration gate: satisfied for all six. Independent full-execution proof: not
established. Final experimental acceptance and final human-package generation:
not granted.** No human workbook, actual private response mapping, master workbook
population, scientific adjudication, new LLM evaluation or performance metric was
produced. Await remaining native acceptance and explicit research approvals.

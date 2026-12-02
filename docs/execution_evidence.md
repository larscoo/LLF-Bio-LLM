# Supplementary execution evidence for immutable judge imports

The main-import manifests and ledger receipts remain immutable, including their
historical pending execution metadata. Do not reimport identical scientific
records to replace those fields. Supplementary evidence is separate from
scientific assessment validation, human-generation authorization and final
experimental acceptance.

`llm_experiments.execution_evidence` validates a repository-relative, hash-bound
index. The initial six-session index is
`results/reports/main_accept_v1/execution.v1.json`. It records schema version
`1.0`, revision `1`, an explicit null predecessor, the approved intended
assignment, and exactly one record for each issued judge/candidate session.

Each session binds the original import manifest, original import receipt, issued
package manifest, assessment snapshot, current private execution metadata and
any screenshot amendment and related evidence. Existing screenshot amendments
also bind their original metadata/report and archived PNG. All referenced files
are SHA256-checked. Their scientific contents are neither rewritten nor output by
the verifier.

Keep these distinct:

1. **Intended configuration:** researcher-approved slot assignment. It is not
   evidence of actual execution.
2. **Researcher-confirmed actual execution:** a separate, explicitly supplied,
   session-bound researcher statement. The current index has none; the
   `researcher_full_run_confirmation` fields are null. Do not infer these
   statements from a completion report or prepare a filled confirmation on the
   researcher's behalf.
3. **Researcher-provided post-completion screenshot:** a statement about the
   visible selector/project/completed-session UI at capture. Its reported worked
   duration is not independently measured total runtime. Filename dates are not
   authenticated timestamps. It does not establish settings throughout a run,
   model version, isolation or image authenticity.
4. **Independent full-execution verification:** currently unavailable for all
   six sessions. Schema 1.0 deliberately permits only false for this claim. A
   future independently verified claim needs an explicitly reviewed contract
   revision and supporting evidence, not a changed Boolean in this index.

Integrity validation does not itself authenticate the researcher or prove the
truth of a statement or screenshot. Preserve conflicting evidence and investigate
it; do not overwrite earlier evidence to make it agree with intended settings.

## Append-only revisions and verification

Preserve `execution.v1.json` and every referenced artifact unchanged. For a later
amendment, preserve the new evidence under short Windows-compatible names, create
a fresh `execution.v2.json`, increment `revision`, and set `previous_version` to
the unchanged predecessor's repository-relative `path` and SHA256. The verifier
requires consecutive revisions and validates the predecessor recursively. Never
reuse a previous filename or silently replace an earlier index. This includes
the metadata and verifier source paths referenced by older indexes: keep those
bytes unchanged. New metadata belongs in a new versioned file, and a revised
verifier belongs in a separately named versioned implementation. Changing a
referenced live path invalidates historical verification even if a backup exists
elsewhere; a backup does not redirect an immutable binding.

When a researcher supplies an actual-execution statement, its separate JSON
evidence must identify the exact `package_id` and explicitly declare
`assertion_scope: researcher_reported_full_execution`; retain the original dated
statement and its author/source, known settings, uncertainties and limitations.
Reference it via `researcher_full_run_confirmation`. This is supplemental
provenance, not an independent confirmation or permission to generate human
packages. Unavailable facts remain unavailable. A statement with only a
post-completion screenshot scope must remain screenshot evidence.

```sh
python3 -B -m llm_experiments.execution_evidence \
  --index results/reports/main_accept_v1/execution.v1.json
```

The index grants neither final experimental acceptance nor generation
authorization. The verifier rejects attempts to grant either, wrong-session
bindings, duplicate/missing sessions, checksum changes, predecessor gaps and
promotion of screenshot evidence to independent full-run verification.

The human-review production loader has **not** been modified to consume these
indexes. It still requires approved per-session configuration in original import
metadata. Supporting a future qualified amendment requires explicit consumer
integration with tests and approval; do not patch or bypass the loader, edit
original metadata, or skip other native-Excel and research-decision gates.

## Counts-only planning

The consolidated audit at `results/reports/main_accept_v1/audit.py` independently
uses the existing trusted package/import/preflight validators, compares canonical
records, checks receipts, replays deterministic aggregation in memory and checks
stored JSON/TSV/sidecars. It authenticates all six technical assignments before
calling existing `human_review.sample_audit` and `select_responses` primitives.

This deliberately does not call generation, pseudonymization, private mapping,
metrics, or unblinding routines. It stores only aggregate workloads and technical
provenance. No production gate is overridden. It can calculate the authorized
planning counts while final-generation execution confirmation remains pending.

Reproduce into a fresh destination (existing destinations are refused):

```sh
python3 -B results/reports/main_accept_v1/audit.py \
  --output /NEW/REPOSITORY/REPORT_DIRECTORY
```

Keep supplemental execution records and technical logs researcher-side. The
separate `WORKLOAD.md` and `verified/workload.json` contain no response identities,
candidate/model breakdowns, judge ratings, label distributions, disagreement
directions or performance metrics. Workload groups are deduplicated by eligible
candidate response; scientific incompleteness and flags are preserved, never
adjudicated by the planner.

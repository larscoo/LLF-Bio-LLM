# Main execution confirmations — versioned consumer

This procedure supplements `execution_evidence.md`; it does not rewrite that
historical contract or its pinned implementation. Revision 2 is at
`results/reports/main_exec_v2/execution.v2.json`, with a SHA256 binding to revision
1. Original private execution metadata, imports, assessment snapshots and ledger
receipts remain unchanged. After publication keep both indexes and every bound
source/implementation file immutable; use fresh versions for later amendments.

## Evidence now available

The three `candidate_0N_review_run.toml` files are in the returned
`judge_a_sol_6_2` candidate directories. The previous consolidated audit
overlooked them and incorrectly reported that no session-specific configuration
record was available. Their presence is now recorded as a correction in fresh
reports; the original reports and pending import metadata are preserved.

All three explicitly record `gpt-6.2-sol` and `high`. Association uses their
candidate alias, explicit package ID where supplied, recorded task coverage and
the authenticated frozen assignment/import receipt. Source bytes are archived
under `main_exec_v2/evidence/` and hash-bound to normalized, session-specific
record envelopes. `gpt-6.2-sol` is explicitly mapped to the approved display label
`GPT-6.2 Sol`; `high` is normalized to `High`. Model build versions are not inferred.

These are **provided execution records**, not independently authenticated
runtime logs. Candidate 01/02 refer to Codex context/turn metadata, but the
underlying logs have not been supplied or independently verified. Only candidate
01 supplies a chat ID, turn ID and `local Codex desktop` surface. Candidate 02
mentions a Codex chat in its scope description, without structured session IDs.
Candidate 03 supplies no execution environment or session identifiers. Missing
timestamps, versions and other facts remain unknown. Isolation and blinding
statements in these files remain reported assertions.

For Judge B the researcher's explicit chat statement confirms Astra / High and
unchanged settings throughout all three runs. Its verbatim text is preserved in
`evidence/researcher_b.txt`; three session-bound confirmations reference that
source, the original imports/receipts and the screenshots. This is **explicit
researcher confirmation**. Screenshots remain **post-completion observations**,
and no evidence is promoted to **independent full-execution verification**.

## Configuration gate and remaining gates

`llm_experiments.execution_confirmations` extends validation using the unchanged
v1 chain verifier. It verifies exact source hashes and parses supported TOML
shapes, checks candidate/task-count association, compares extracted fields to the
record envelope and approved assignment, and validates verbatim researcher
statements, unchanged-setting scope and original snapshot/import bindings.
Conflicts, missing evidence, unsupported controls and wrong imports fail closed.
Screenshot-only evidence is not silently upgraded to a full-run confirmation.

`llm_experiments.human_review_v2` is an explicitly versioned context loader. It
retains the original six-import, freeze, prompt, validation, receipt, sample,
original-source and master-association checks. It uses resolved reported settings
in memory and retains their evidence class/hash in private provenance. It never
changes original import metadata or claims that `execution_metadata_complete`
became true. Original unavailable fields remain null; explicit recorded chat/turn
IDs and environment descriptors stay separately labelled as supplied evidence.

The original `human_review.py`, `human_extension.py`, workbook generator, import
adapter and pinned synthetic metadata remain byte-identical. This avoids making
older native workbooks unverifiable by changing their pinned implementation.
The original CLI still rejects pending original-import metadata by design; it
does not automatically select or discover an evidence index. For supplement-aware
initial generation use the versioned Python `generate` API only after approval;
its decision guard and unchanged workbook builder remain in force. The existing
incremental `extend_context` can consume the same versioned context after a
future approved extension. The legacy extension CLI has not been redirected.

Read-only production gate check (no workbook, private mapping or ratings output):

```sh
python3 -B -m llm_experiments.human_review_v2 \
  --experiment results/reviews/rubric_v2_standalone_v1_1 \
  --imported results/reviews/imports/ja_01 results/reviews/imports/ja_02 \
    results/reviews/imports/ja_03 results/reviews/imports/jb_01 \
    results/reviews/imports/jb_02 results/reviews/imports/jb_03 \
  --execution-index results/reports/main_exec_v2/execution.v2.json
```

The check recognizes all six reported configurations and 352 eligible responses.
It does not perform scientific metrics, imports, pseudonymization, generation or
adjudication. A missing/duplicate assignment, changed source, conflicting setting
or unbound statement is rejected. The versioned `generate` API still rejects
absent researcher approval before loading or creating artifacts. There is no
generation CLI in this acceptance update.

Configuration recognition is distinct from final experimental acceptance. Native
Excel VBA/dropdown acceptance, policy and reviewer-assignment decisions, and any
remaining study-evidence decisions still require resolution. This update does
not authorize final generation, unblinding or a final scientific acceptance claim.

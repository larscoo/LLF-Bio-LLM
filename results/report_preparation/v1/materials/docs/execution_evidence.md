# Consolidated execution evidence — revision 2 — 2026-12-01

This is a new, hash-bound supplement to the unchanged revision-1 execution audit.
It corrects the earlier omission of the three Judge A run-record TOML files and
records the researcher's newly explicit unchanged-setting confirmation for all
three Judge B runs. It does not overwrite historical pending metadata or declare
independent full-run verification or final experimental acceptance.

| Assignment | Settings matching intended assignment | Evidence class | Settings unchanged throughout run | Independent full-run verification | Configuration gate |
|---|---|---|---|---|---|
| judge_a_candidate_01 | GPT-6.2 Sol / High | Provided completed-run TOML record | Not stated | No | Satisfied as recorded settings |
| judge_a_candidate_02 | GPT-6.2 Sol / High | Provided completed-run TOML record | Not stated | No | Satisfied as recorded settings |
| judge_a_candidate_03 | GPT-6.2 Sol / High | Provided completed-run TOML record | Not stated | No | Satisfied as recorded settings |
| judge_b_candidate_01 | GPT-6.2 Astra / High | Explicit researcher confirmation + supporting post-completion screenshot | Explicitly confirmed | No | Satisfied as researcher-confirmed settings |
| judge_b_candidate_02 | GPT-6.2 Astra / High | Explicit researcher confirmation + supporting post-completion screenshot | Explicitly confirmed | No | Satisfied as researcher-confirmed settings |
| judge_b_candidate_03 | GPT-6.2 Astra / High | Explicit researcher confirmation + supporting post-completion screenshot | Explicitly confirmed | No | Satisfied as researcher-confirmed settings |

## Judge A evidence and session association

| Assignment | Original file | Archived copy | SHA256 |
|---|---|---|---|
| judge_a_candidate_01 | results/reviews/rubric_v2_standalone_v1_1/judge_review_packages/judge_a_sol_6_2/candidate_01/candidate_01_review_run.toml | results/reports/main_exec_v2/evidence/a01.toml | 648f3156f5a24587faf5c417658bf2869decc3b1c3f6e36f7e71dd3e2b8dc06c |
| judge_a_candidate_02 | results/reviews/rubric_v2_standalone_v1_1/judge_review_packages/judge_a_sol_6_2/candidate_02/candidate_02_review_run.toml | results/reports/main_exec_v2/evidence/a02.toml | dde7910413fb2fa5e41489f7ac819771c44877c8c5847fb8a70859810df66886 |
| judge_a_candidate_03 | results/reviews/rubric_v2_standalone_v1_1/judge_review_packages/judge_a_sol_6_2/candidate_03/candidate_03_review_run.toml | results/reports/main_exec_v2/evidence/a03.toml | 6b80a187a064f107a45f990c8f107714f243985b061d98e9e76541a3b63cd2bd |

All three files explicitly state `gpt-6.2-sol` and `high`, consistently with the
intended GPT-6.2 Sol / High assignment. Identifier normalization uses an explicit
model-ID/display-name mapping and case normalization of High; it is not a lookup
of model build/version details. Every archive is byte-identical to its original.

Candidate 01's record explicitly names `judge_a_candidate_01`, candidate alias
candidate_01, 140 tasks, 14 batches and batch size 10. Candidate 02's record names
candidate_02 and 133 reviewed tasks/14 batches. Candidate 03's record names
candidate_03 and 79 tasks/batch size 10. Those assignments and task totals match
the authenticated frozen assignment and existing trusted import. Each normalized
record envelope binds that import manifest, receipt, issued manifest and accepted
assessment snapshot, rather than relying on its filename alone.

The records already existed in the source trees when the previous audit was
performed. That audit inspected `.codex/config.toml` and overlooked the separate
`candidate_0N_review_run.toml` files. Its claim that no session-specific settings
record was available was incomplete. The old audit/index and original imports are
preserved; revision 2 documents the correction without relabelling history.

## Explicitly available and unavailable fields

| Assignment | Supplied identifiers | Reported environment/source claim | Remaining uncertainty |
|---|---|---|---|
| Judge A candidate_01 | Chat ID and review-turn ID present in TOML | Surface: local Codex desktop; model source claims recorded context in local Codex session log | Identifiers/environment are supplied assertions; upstream log not independently authenticated |
| Judge A candidate_02 | No chat/session/turn identifiers supplied | Effort source: Codex turn metadata for completed review; isolation scope mentions one Codex chat | No structured execution surface or raw upstream log supplied |
| Judge A candidate_03 | No chat/session/turn identifiers supplied | Single candidate workspace/session reported; no model-settings provenance or explicit environment supplied | Source of recorded settings and actual environment not independently established |
| All Judge B assignments | No session identifiers supplied | Explicit researcher confirmation of model/effort throughout run; screenshot UI brands application ChatGPT | Execution environment remains unspecified; intended Codex use is not inferred from selector or project name |

Only candidate_01 supplies a chat and review-turn identifier. Their exact values
remain in the private archived TOML and normalized evidence envelope. They are
labelled `reported_chat_id` and `reported_turn_id`; neither is invented from a
filename, converted into an authenticated runtime session ID, or independently
cross-checked against an unavailable session log.

No execution start/end timestamps or model build versions are supplied for any
of the six runs. Judge B's previously recorded 6m 35s / 8m 14s / 5m 35s are
post-completion UI worked durations, not authenticated start/end times or measured
total wall-clock runtime. No facts are inferred from UUIDs or screenshot filenames.

The supplied Judge A files do not explicitly confirm unchanged settings throughout
the complete runs; that field stays null. Their per-session recorded model/effort
is sufficient for the versioned reported-configuration gate, matching the scope
of the earlier metadata gate, and is not upgraded to a stronger full-run claim.
Candidate 01 and 02 refer to context/turn metadata, but the underlying runtime
logs have not been supplied. Isolation/blinding statements are preserved as
reported facts, not independently audited execution evidence.

Candidate 01 explicitly records effective approval `on-request` while its project
approval policy is `never`; effective memory status is `unverified`. This recorded
configuration difference is retained without resolving it or treating it as a
model/High conflict. Candidate 02 explicitly allows cross-task context in its
single candidate chat. That is not a claim of per-task session isolation. No
contradiction among the supplied model/effort values or issued assignments was
found; upstream runtime provenance and these ancillary execution details remain
qualified.

## Explicit Judge B confirmation

The researcher states:

> The researcher explicitly confirms that all three Judge B runs were conducted using GPT-6.2 Astra with High reasoning effort, corresponding to the provided screenshots.
>
> The model and reasoning-effort settings were not changed during any of the three evaluation runs.

The exact text is preserved in `evidence/researcher_b.txt`. It is a transcription
of the explicit user message, not an independent signed session-log export.
`evidence/b01.json`, `b02.json` and `b03.json` associate that statement with the
three frozen assignments, their original import receipts/snapshots and the existing
screenshot amendments. These confirmations cover model and effort throughout
execution. They do not supply model build versions, environments or session/time
identifiers and do not make the screenshots independent full-run proof.

## Versioning and consumer checks

`execution.v2.json` has revision 2 and a SHA256 reference to unchanged
`../main_accept_v1/execution.v1.json`. It preserves every original import/receipt,
issued assignment and legacy private metadata binding, adding separate provided-
record and researcher-confirmation bindings. The unchanged v1 verifier validates
the predecessor chain; the new consumer additionally validates TOML extraction,
statement scope/quotation, exact assignment/snapshot association and consistency
with intended settings. Old `evidence_status` fields describe the preserved legacy
axis; `effective_configuration_evidence` describes revision-2 evidence.

`execution_confirmations.py` resolves settings in memory without updating any
import. `human_review_v2.py` retains the v1 private/package/source/receipt/sample/
master-association gates and records qualified supplemental settings in its
private context. The production read-only check recognizes all six assignments
and 352 eligible responses. The original pinned loader and native-workbook
implementation remain unchanged and still reject pending original metadata when
called without the new consumer. They are not monkey-patched or supplied fake
import metadata. See `gate_verification.json` for the tested revision-2 index hash.

The new consumer's configuration recognition is not generation permission. The
versioned Python generation API still requires explicit policy/sample/reviewer
approval and reuses the original workbook builder. Its CLI exposes only a
read-only check. Native VBA/dropdown acceptance and final researcher decisions
remain separate requirements; no final package or actual mapping was produced.

## Commands

```sh
python3 -B -m llm_experiments.human_review_v2 \
  --experiment results/reviews/rubric_v2_standalone_v1_1 \
  --imported results/reviews/imports/ja_01 results/reviews/imports/ja_02 \
    results/reviews/imports/ja_03 results/reviews/imports/jb_01 \
    results/reviews/imports/jb_02 results/reviews/imports/jb_03 \
  --execution-index results/reports/main_exec_v2/execution.v2.json
```

`docs/execution_confirmations.md` describes the versioned route, evidence levels
and preservation rules. No import, scientific metric, LLM evaluation, adjudication,
unblinding or actual workbook generation is part of this command.

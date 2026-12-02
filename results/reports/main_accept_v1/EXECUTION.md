# Main-session execution metadata audit — 2026-12-01

The researcher-approved intended configuration is Judge A: GPT-6.2 Sol / High;
Judge B: GPT-6.2 Astra / High. Intended settings are not actual-execution proof.
Original immutable imports and receipts for all six sessions retain their
historical null settings and `execution_metadata_complete: false`. No import,
receipt, manifest, earlier private metadata or screenshot evidence was rewritten.

| Session | Intended | Post-completion selector evidence | Visible project | Reported worked duration | Separate full-run researcher confirmation | Independent full-run verification |
|---|---|---|---|---|---|---|
| judge_a_candidate_01 | GPT-6.2 Sol / High | Unavailable | Unavailable | Unavailable | No | No |
| judge_a_candidate_02 | GPT-6.2 Sol / High | Unavailable | Unavailable | Unavailable | No | No |
| judge_a_candidate_03 | GPT-6.2 Sol / High | Unavailable | Unavailable | Unavailable | No | No |
| judge_b_candidate_01 | GPT-6.2 Astra / High | GPT-6.2 Astra High | Candidate 01 Judge B | Worked for 6m 35s | No | No |
| judge_b_candidate_02 | GPT-6.2 Astra / High | GPT-6.2 Astra High | Candidate 02 Judge B | Worked for 8m 14s | No | No |
| judge_b_candidate_03 | GPT-6.2 Astra / High | GPT-6.2 Astra High | Candidate 03 Judge B | Worked for 5m 35s | No | No |

For Judge A, private per-session metadata remains pending. Saved local
configuration files do not contain model/effort settings and do not authenticate
actual execution. No per-session screenshot or explicit actual-execution
researcher confirmation was located in the repository evidence inventory.
Historical smoke-test configuration amendments are not evidence for these main
sessions and were not transferred.

For Judge B, all three researcher-provided screenshots show the assigned Astra
High selector and corresponding candidate project/output. Candidate_01 attribution
was explicitly corrected by the researcher after the initial candidate_03 typo.
The earlier corrected candidate_02 screenshot submissions remain preserved.
No model/effort selector conflict with intended assignments was found. These
screenshots were provided after completion and do not establish that the same
settings applied throughout each run. Their worked durations are UI reports, not
independently measured total execution times. No authenticated model version,
session identifier, isolation evidence or execution start/end timestamps are
available.

The screenshot UI visibly brands the application as ChatGPT, while the approved
intended execution environment is Codex. Actual execution environment remains
unconfirmed. This is an unresolved environment/evidence distinction, not proof of
an incorrect model, and it has not been silently relabelled as verified Codex.
Cryptographic file identity does not forensically authenticate screenshot content.

## Versioned supplemental mechanism

`execution.v1.json` is a fresh six-session evidence index (schema 1.0, revision 1)
with a null predecessor. It pins the approved intended assignment and separately
binds each original import manifest/receipt, frozen issued manifest, assessment
snapshot, private execution metadata and screenshot amendment/evidence files.
All bindings passed the read-only validator. Missing researcher full-run
statements are represented explicitly as null, independent full-run verification
is false, and neither final acceptance nor generation is authorized.

`llm_experiments/execution_evidence.py` validates bindings and attribution and
rejects duplicate/missing sessions, changed checksums, wrong-session references,
nonconsecutive/unbound predecessors and unsupported independent-verification or
acceptance claims. A later revision must use a fresh filename, increment its
revision, and hash-bind the unchanged predecessor. Preserve every older version.
The normative procedure and limitations are in `docs/execution_evidence.md`.

The human-review production loader has not been changed to consume this evidence.
It still refuses the original pending execution metadata with:
`Explicit per-session approved judge assignment metadata required`.
No loader patch or configuration override was used for workload planning.
A future approved consumer must distinguish researcher statements, screenshot-only
observations and independent proof; it must not treat a displayed selector or
integrity pass as final experimental acceptance.

```sh
python3 -B -m llm_experiments.execution_evidence \
  --index results/reports/main_accept_v1/execution.v1.json
```

## Missing evidence and next decisions

Obtain per-session researcher statements about actual model, effort, environment,
available time/session evidence and isolation for Judge A. For Judge B, preserve
the existing screenshot qualification and obtain additional session/environment
confirmation if required by the study acceptance policy. Record unavailable
facts as unavailable. Do not infer confirmations from intended assignment names
or recreate missing timestamps.

After evidence decisions, approve and test any versioned downstream amendment
consumer separately. Continue to preserve original import/ledger bytes and all
scientific flags. Technical assessment integrity has passed; final experimental
acceptance has not been declared.

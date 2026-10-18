# In-place Run 3 output-budget repair

The repair remains inside `experiments/runs/qwen3_8b_run3_thinking/`; it is not a
new experiment. Original transcription, alignment and phylogenetic-distance
samples had 4095 total output tokens, 4094 reasoning tokens, no final message,
and no native finish reason. This is explicit conservative evidence of reaching
the 4096-token budget, rather than an assumption that any JSON error is truncation.
Hamming, translation, motif search and relatedness had complete schema-valid final
responses. All four are preserved byte-for-byte, including the scientifically
incorrect translation answer. They are not regenerated.

## Limits, context and controlled deviations

The native [LM Studio API](https://lmstudio.ai/docs/developer/rest/chat) accepts
`max_output_tokens` separately from `context_length`. The installed model reports
a maximum context of 40960 and initially has a loaded 8192-token context. An
8192-token output allowance cannot also fit the input in an 8192-token context.

| Attempt | Output limit | Request context | Transport timeout |
| --- | ---: | ---: | ---: |
| Original Run 3 | 4096 | 8192 | 120 s |
| First repair attempt | 8192 | 12288 | 240 s |
| Only if still truncated: one final attempt | 12288 | 16384 | 360 s |

The context increases are explicit request-level changes necessary for input plus
output capacity. The timeouts prevent network cutoff before the larger generation
budget can finish at observed generation speeds. No GUI configuration is edited.
Requested context is distinguished from effective values, which the API does not
fully echo. Advertised model capacity, prior measured input tokens and safety
headroom are checked before every attempt. Increasing output and context capacity
is a documented limitation of a strict single-variable comparison.

Model identifier, MLX 4bit variant, scientific system/user prompts, temperature,
omitted top-p/top-k/repetition settings and unsupported/unsent seed remain unchanged.
Native `reasoning: on` is required and each attempt records observed Thinking
evidence. No new explanation instructions or separate synthetic diagnostic samples
are introduced. Historical weights lack an immutable digest, so identical available
metadata is checked without claiming retrospective byte-level identity proof.

## Backup, journal and publication

`retry_backup/before_budget_repair/` snapshots every existing Run 3 artifact and
contains a hash inventory. Its original raw/parsed responses, evaluation results,
metadata, templates and reports remain recoverable. Run 2 and dataset artifacts
are protected by separate hashes.

Each additional request has `retry_attempts/TASK_ID/attempt_N/` with:

- `request.json`: exact native API payload, including unchanged prompts.
- `configuration.json`: requested/submitted settings, model metadata, supported
  capacity and source hashes.
- `response.json`: complete raw API response, isolated reasoning/final content,
  fresh parsing and deterministic answer validation, timing, token usage and
  original/new budgets and total attempt number.

`active_retry_request.json` is durable before dispatch. If interruption leaves
that marker, automatic execution stops for inspection; it never silently samples
the task again. Per-task retries are bounded to two additional requests, and the
second requires recorded output-exhaustion evidence from the first. Other failures
and uncertain Thinking evidence do not trigger blind retries. A repeated completed
repair command performs no model calls.

Artifact revisions are constructed under `repair_revisions/`. An atomic
`active_revision.json` pointer identifies the full committed artifact set; its
hashes let readers verify a consistent revision. Conventional root filenames are
then mirrored using atomic file replacement. The authoritative pointer avoids
interpreting a partially mirrored multi-file update as a complete revision.

Both `responses.jsonl` and `responses.reviewed.jsonl` preserve completed sample
lines exactly. Replaced response records contain only the new attempt's fields.
Replacement annotations are fresh v1.1 templates with only the new final visible
explanation and null criterion scores; original annotations remain in the backup.
Completed sample templates are not changed. No Thinking text is used for answer
reconstruction, explanation evidence or scientific assessment.

The initial global `config.parameters` are preserved for provenance. Its new
`repair` entry points to the active per-attempt overrides. `generation_metadata.jsonl`,
`repair_manifest.json` and root `manifest.json` describe the mixed active budgets
honestly: completed samples keep 4096; retried samples use their actual new limits.

## Commands and outputs

```sh
# Inspect and snapshot existing artifacts, without model calls
python3 -m llm_experiments.repair_run3 --prepare-only

# Execute only the manifest's eligible tasks, with bounded retries
python3 -m llm_experiments.repair_run3 --execute-prepared
```

The same default run directory is used by both commands. Preparation refuses a
second repair manifest; inspect an existing repair rather than overwriting it.
The original Run 3 and its backups are not valid inputs to a new unrestricted
seven-question run. Use the dedicated repair command for this operation.

Updated active outputs include responses, summaries, comparison JSON/Markdown,
per-response generation metadata, quality checks and fresh templates for replaced
explanations. `repair_report.md` contains the requested seven-row before/after
table. Explanation assessments remain pending manual annotation, independently
of final-answer correctness.

Offline tests in `tests/test_repair_run3.py` cover evidence-based selection,
non-truncation parsing failures, preservation of completed records/templates,
exactly three initial retry requests, successful answer revalidation, maximum two
additional attempts, durable interruption blocking, backup recovery and idempotent
completion. No test requires a live model.

## Recorded outcome

Three tasks were retried through five additional requests. Phylogenetic distance
completed at the 8192-token allowance and its final answer is correct. Transcription
and alignment exhausted both 8192 and 12288 tokens without final JSON, and remain
non-evaluable. No further requests were made. The four previously completed
response records and templates remain byte-identical.

Active Run 3 now has four correct answers, one incorrect answer and two truncated
generations. The final-answer comparison against Run 2 remains incomplete for
those two tasks; explanation-quality comparison remains pending manual v1.1
annotation. A higher allowance was sufficient for one of the three tasks, not all.

The seven-row result table is in the run's `repair_report.md`; full validation and
attempt timings/token counts are in `repair_validation.json`. All 38 backed-up
files and 30 protected historical files were verified. The full 116-test suite
passed. Exact code used for the additional requests is archived under
`repair_source_snapshot/` and matches every per-attempt source hash.

The original `review_controlled` command assumes a uniform initial budget and now
refuses repaired runs, preventing it from overwriting mixed-budget results.

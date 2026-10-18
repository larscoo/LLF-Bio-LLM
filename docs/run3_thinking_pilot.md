# Controlled Qwen3-8B Thinking pilot (Run 3)

Run 3 subsequently received an authorized [in-place output-budget repair](run3_budget_repair.md).
Its active artifacts now contain per-attempt budgets. Original versions remain
in `retry_backup/before_budget_repair/`. Use `active_revision.json` for the current
artifact set; the original uniform-budget offline review refuses repaired runs.

The baseline is `experiments/runs/20261015T091903Z-b6a13494` (Run 2), not the
earlier uncontrolled compatible-API smoke run. All seven Run 2 responses report
zero reasoning tokens and effective Thinking false with native `reasoning: off`.

The Run 3 output is `experiments/runs/qwen3_8b_run3_thinking/`. It uses precisely
the same task IDs, order, inputs, system prompt, user questions, answer schemas,
model identifier, quantization, context, temperature and transport timeout.
The source questions and reference answers are checked against both the original
dataset and its Rubric v1.1 migration before any generation.

Only the request-level reasoning setting (`off` → `on`) and combined output
budget (1024 → 4096) change. More output capacity is needed because the earlier
1024-token pilot consumed its budget on reasoning in six of seven cases. This
budget increase is an additional intervention and limits causal attribution to
Thinking alone. No explanatory instructions or scientific prompt changes occur.

Native API seed remains requested as 42 but is unsupported/unsent in both runs.
Top-p, top-k and repetition penalties remain omitted, as in Run 2. Their effective
historical server defaults cannot be reconstructed and are not silently replaced
with guessed values. Current model identifier, selected variant, file size/format,
quantization, model-catalog hash and app-version provenance must match Run 2.
Run 2 did not save a weight-file digest; byte-identical historical weights cannot
be proven retrospectively from the available metadata.

## Thinking verification and scientific separation

[LM Studio's native chat API](https://lmstudio.ai/docs/developer/rest/chat) exposes
`reasoning: on`. The selected model must advertise `on` as an allowed option.
Before the seven samples, a distinct non-benchmark multiplication diagnostic is
generated with the same scientific system prompt and inference settings. The
diagnostic gate requires actual, unambiguous reasoning content in the raw API
response, not merely HTTP success or a requested flag. Without that evidence,
the seven-question experiment does not start.

Each sample records Thinking verification from reasoning content or reported
reasoning-token usage; absent evidence remains unverified. Native reasoning
items are kept separate. A single leading, closed `<think>...</think>` block can
also be separated without changing final JSON content. Unclosed, nested or
otherwise ambiguous delimiters produce `ambiguous_reasoning_output` and require
manual inspection. No JSON repair, answer extraction from Thinking, or use of
Thinking to satisfy explanation RE is performed. Complete API responses remain
stored even when parsing fails.

The shared independent final-answer verifier remains the sole answer evaluator.
Output truncation is distinct from scientific failure and is never retried.
Native v1 lacks a documented finish reason, so observed token-budget exhaustion
is conservatively reported as truncation when no explicit finish reason exists.

## Reproduction

The following command creates a new directory, performs one diagnostic, then
at most one request for each of the exact seven tasks. No larger benchmark runs.

```sh
python3 -m llm_experiments.controlled_pilot \
  --baseline experiments/runs/20261015T091903Z-b6a13494 \
  --dataset datasets/pilot_v3 \
  --run-id qwen3_8b_run3_thinking
```

Existing directories are never overwritten. After this recorded experiment,
choose a fresh `--run-id` only when an additional sample is explicitly intended.
Preparation alone performs no model calls:

```sh
python3 -m llm_experiments.controlled_pilot --prepare-only --run-id YOUR_NEW_RUN_ID
python3 -m llm_experiments.controlled_pilot --execute-prepared experiments/runs/YOUR_NEW_RUN_ID
```

The controlled entry point refuses a second diagnostic in an already attempted
directory. Do not silently rerun an interrupted or failed sample; inspect its
journal and durable active-request marker first. No results are fabricated when
the local API is unavailable. The prepared configuration and `execution_issue.json`
explain what remains to run.

## Deliverables and annotation

- `config.json`, `selected_tasks.json`, `response_schemas.json`, `sessions.jsonl`:
  existing shared runner configuration and reproducibility artifacts.
- `comparison_plan.json`: exact ordered IDs, source hashes, parameter differences
  and explicit unavailable settings.
- `thinking_diagnostic.json`: non-benchmark diagnostic input, complete raw/API
  output, observed reasoning evidence and model-identity comparison.
- `responses.jsonl`, `summary.json`: seven terminal outcomes, final answers,
  explanations, evaluation diagnostics, separate reasoning, times and usage.
- `run2_assessments.v1.1.jsonl`, `run3_assessments.v1.1.jsonl`: fresh unscored
  criterion records containing only each final visible explanation.
- `comparison.json`, `comparison.md`: matched answer results, explanations,
  parsing, timing, rubric provenance and limitations.

The live run exposed an MLX boundary case: at a 4096-token limit the server can
return 4095 total tokens, 4094 reasoning tokens and no final content. The original
adapter missed that conservative truncation signal. Its exact inference code is
archived under `inference_source_snapshot/`, matching the source hashes in the
run configuration. The shared adapter now handles this case for future runs.
The current run's original journal and comparison remain intact. An explicit
offline review adds `responses.reviewed.jsonl`, `summary.reviewed.json`,
`comparison.reviewed.json`, `comparison.reviewed.md` and
`run3_assessments.v1.1.reviewed.jsonl`. Use those reviewed artifacts for truncation
counts; no model outputs are changed, no requests repeated, and no final answers
are derived from reasoning. Review is reproducible without inference:

```sh
python3 -m llm_experiments.review_controlled experiments/runs/qwen3_8b_run3_thinking
```

The existing Run 2 review workbook remains unchanged. It describes a preliminary
proposal rather than confirmed labels under the corrected 46-criterion catalog.
Its labels and criterion scores are not transferred. Both fresh template sets
require independent human v1.1 annotation; no explanation-quality result is
inferred from final-answer correctness. Historical records keep their original
rubric version and hashes.

Tests in `test_controlled_pilot.py` cover exact task/prompt/parameter matching,
fresh templates, provenance mismatch rejection, actual Thinking evidence,
delimiter separation, and prevention of all task requests after a failed
diagnostic. All tests are offline and do not consume additional model samples.

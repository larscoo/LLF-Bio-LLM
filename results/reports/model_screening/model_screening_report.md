# Exploratory Qwen3 model screening

Seven unchanged pilot task instances; final-answer validation and structural completion only. Rubric v1.1 explanation quality was not assessed. This is a descriptive pilot, not the main study.

## Capability finding

The installed native API contains an experimental separate `reasoning_budget` control. Paired runtime probes verified it on 14B GGUF (16→15 and 32→31 reasoning tokens, both followed by final JSON). It failed on 8B MLX (requested 16, observed 254, no final message). The 8B bounded configuration was therefore not executed. See [capability report](thinking_budget_capability_report.md) and the three independently stored probe files. Native backend delimiter closure is explicitly distinguished from natural model termination and from client two-stage workarounds.

## Configuration comparison

| Model | Thinking | Complete / 7 | Correct / 7 | Correct / Complete | Mean output tokens | Mean duration (s) |
| --- | --- | --- | --- | --- | ---: | ---: |
| Qwen3-8B MLX | OFF (historical Run 2) | 7/7 | 1/7 | 1/7 | 122.9 | 2.58 |
| Qwen3-8B MLX | ON bounded: **blocked** | Not run | Not run | Not run | — | — |
| Qwen3-14B GGUF | OFF | 6/7 | 1/7 | 1/6 | 123.7 | 10.82 |
| Qwen3-14B GGUF | ON, bounded | 6/7 | 3/7 | 3/6 | 1684.3 | 169.28 |

Mean token/duration values use available observations across attempted tasks; observed counts are recorded in completion_summary.json. Missing counters are not imputed as zero. Incomplete/invalid-format answers are not labeled scientifically incorrect; they contribute zero to unconditional success. All complete answers were assessable by the existing deterministic validators; there were zero Not assessable cases.

OFF14B reuses Run 2 settings: temperature 0, total output 1024, context 8192, timeout 120, native reasoning off. Bounded ON14B: temperature .6, top-p .95, top-k 20, reasoning budget 2048, total output 4096, context 16384, timeout 300. Seed 42 is recorded but unsupported/unsent on native. OFF top-p/top-k/repetition defaults are not known. All settings are identical across tasks within each new configuration.

## Task-level comparison

| Configuration | Task | Completion | Final answer | Output tokens | Reasoning tokens | Seconds |
| --- | --- | --- | --- | ---: | ---: | ---: |
| Qwen3-8B MLX OFF (historical Run 2) | transkription | Complete | Incorrect | 113 | 0 | 2.91 |
| Qwen3-8B MLX OFF (historical Run 2) | hamming | Complete | Correct | 63 | 0 | 1.31 |
| Qwen3-8B MLX OFF (historical Run 2) | translation | Complete | Incorrect | 155 | 0 | 3.21 |
| Qwen3-8B MLX OFF (historical Run 2) | motivsuche | Complete | Incorrect | 111 | 0 | 2.19 |
| Qwen3-8B MLX OFF (historical Run 2) | alignment | Complete | Incorrect | 114 | 0 | 2.33 |
| Qwen3-8B MLX OFF (historical Run 2) | phylo_distanz | Complete | Incorrect | 139 | 0 | 2.79 |
| Qwen3-8B MLX OFF (historical Run 2) | phylo_verwandtschaft | Complete | Incorrect | 165 | 0 | 3.30 |
| Qwen3-14B GGUF OFF | transkription | Complete | Incorrect | 147 | 0 | 21.52 |
| Qwen3-14B GGUF OFF | hamming | Complete | Correct | 69 | 0 | 5.16 |
| Qwen3-14B GGUF OFF | translation | Complete | Incorrect | 126 | 0 | 8.59 |
| Qwen3-14B GGUF OFF | motivsuche | Complete | Incorrect | 107 | 0 | 6.65 |
| Qwen3-14B GGUF OFF | alignment | Complete | Incorrect | 119 | 0 | 10.65 |
| Qwen3-14B GGUF OFF | phylo_distanz | Invalid format | Not evaluated | 146 | 0 | 12.78 |
| Qwen3-14B GGUF OFF | phylo_verwandtschaft | Complete | Incorrect | 152 | 0 | 10.39 |
| Qwen3-14B GGUF ON, bounded | transkription | Complete | Incorrect | 2166 | 2047 | 207.98 |
| Qwen3-14B GGUF ON, bounded | hamming | Complete | Correct | 348 | 279 | 46.82 |
| Qwen3-14B GGUF ON, bounded | translation | Complete | Incorrect | 1950 | 1818 | 218.12 |
| Qwen3-14B GGUF ON, bounded | motivsuche | Complete | Correct | 2165 | 2047 | 241.77 |
| Qwen3-14B GGUF ON, bounded | alignment | Complete | Incorrect | 2222 | 2047 | 185.84 |
| Qwen3-14B GGUF ON, bounded | phylo_distanz | Invalid format | Not evaluated | 2185 | 2047 | 184.18 |
| Qwen3-14B GGUF ON, bounded | phylo_verwandtschaft | Complete | Correct | 754 | 636 | 100.28 |

## Historical Run 3: diagnostic evidence only

| Historical state | Complete / 7 | Correct / 7 | Correct / Complete |
| --- | --- | --- | --- |
| Run 3 original, unbounded | 4/7 | 3/7 | 3/4 |
| Run 3 repaired active, mixed total budgets | 5/7 | 4/7 | 4/5 |

Original Run 3 used total output 4096, context 8192, timeout 120, temperature 0 and no independent reasoning cap. Three truncated tasks received five extra requests in the repair, using total budgets 8192/12288 and larger contexts/timeouts. Transcription and alignment still exhausted 12288 tokens without final JSON; phylogenetic distance completed at the 8192 limit. Original, retry and repaired outcomes are not pooled with screening attempts. See [Run 3 repair report](../../archives/runs/qwen3_8b_run3_thinking/repair_outcome.md) and [full transcription/alignment diagnostic export](../error_analysis/exports/run3_truncated_traces.json).

## Validation and reproducibility

All 248 pre-existing protected files passed SHA256 preservation checks: old experiments, retries, trace export, datasets, rubric specifications, assessments and documentation/review workbooks. Each new run has exactly seven request intents and seven response records, one per original task, no retry. Baseline 8B OFF was read only. Prompt content, task IDs/inputs/questions/difficulty and response schemas match Run 2 exactly; only dataset rubric binding metadata is v1.1 and no explanation criteria are scored.

The existing strict parser and deterministic scientific evaluator are reused. All seven stored gold answers pass an offline validator smoke check. The full 124-test suite passed, including independent orientation/frame/stop/overlap, exhaustive alignment, graph-distance and rooted-topology tests. See validator_audit.json and final_verification.json.

The package/test additions are llm_experiments/screening.py and tests/test_screening.py. Existing shared source files were not changed for screening. The companion reuses prepare/execute, the native backend, strict parser and answer evaluator. Its bounded backend subclass adds only the separately verified native budget and supported sampling options; it refuses the 8B MLX configuration. Exact executed source snapshots and hashes are stored in each new run. build_report.py is an offline report/verification helper.

Each run retains runtime_observations.json, config.json, selected_tasks.json, response_schemas.json, requests.jsonl (exact prompts/payload/body, timeout, attempt), responses.jsonl (original response body, reasoning, final message, parsed data, usage, durations, diagnostics), sessions.jsonl, summary.json, completion_summary.json, answer_accuracy.json, diagnostic_report.md and screening_design.json. Confirmed effective limits are not fabricated: the native response does not echo output/context/reasoning limits or reliably return finish reason. Loaded context observations are retained as model metadata, separate from requested limits. The paired budget probes establish runtime behavior; per-response counters check consistency, not an echoed configuration.

Model metadata identifies 8B MLX 4bit and 14B GGUF Q4_K_M (9,001,753,376 bytes), so size comparisons also differ in quantization/format/runtime. Historical weight-file digests and exact server versions are unavailable. Timing includes cold-load/cache effects and is not a controlled throughput benchmark. Seven shared questions cannot establish statistical significance, broad superiority or a causal effect of thinking; ON/OFF also differ in sampling, output/context limits and timeout.


## Interpretation of the seven-question pilot

14B OFF produced 1/7 correct answers versus 1/7 for historical 8B OFF; it therefore showed no observed answer-accuracy improvement in this sample, and its completion was 6/7 versus 7/7.

Within 14B, bounded ON produced 3/7 correct answers and 6/7 complete responses, compared with 1/7 and 6/7 for OFF. This is a comparison of practical configurations, with simultaneous sampling, output, context and timeout differences; it does not isolate thinking's causal effect.

Bounded ON reasoning counters were available for 7/7 attempts, with a maximum of 2047 and 4 observations at 2047 (the empirically observed cap boundary). There were 0 incomplete and 1 invalid-format responses. The 2048-token cap reserves configured total-output capacity but cannot guarantee final JSON or scientific correctness. The three arithmetic probes and pilot counters support the 14B backend cap; no equivalent 8B MLX cap was established.

Both transcription and alignment produced complete final JSON in bounded 14B ON, with incorrect final answers, whereas historical 8B Run 3 still truncated at total budget 12288. This cross-model/runtime observation cannot isolate the effect of the cap.

The bounded 8B comparison is unavailable. Historical Run 3 remains diagnostic evidence and cannot substitute for Screening A; its repaired 4/7 score includes selected extra attempts and is not a one-attempt screening estimate.

Task types with no correct final answer across the three executed configurations: transkription, translation, alignment, phylo_distanz. The task table distinguishes incorrect complete answers from generation/format failures.

The bounded 14B run supplies 3 correct, complete final answers for possible later explanation review; their explanation quality remains unassessed. No suitability threshold was prespecified, and seven instances cannot establish stable rates or coverage. A larger task-balanced pilot is needed before choosing a main-study model; no winner or main-study run was automatically selected.

## Next step requiring approval

The 8B bounded row remains intentionally missing. Recommended option: explicitly approve a separately labeled 8B GGUF Q4_K_M variant and verify its cap before its seven-task screening. The official [Qwen3-8B GGUF catalog](https://huggingface.co/Qwen/Qwen3-8B-GGUF/tree/main) offers Qwen3-8B-Q4_K_M.gguf (about 5.03 GB). This changes variant/runtime relative to historical 8B MLX; no download or substitution has occurred. Alternatives are a separately labeled two-stage MLX procedure or waiting for a verified MLX runtime update, with methodological consequences described in the capability report. Section 2 of the user screening request explicitly requires approval before such a workaround. Do not start the main study automatically.


Offline report regeneration: `python3 experiments/model_screening/build_report.py`. The executed inference commands were `python3 -m llm_experiments.screening --execute-off` and `python3 -m llm_experiments.screening --execute-14b-bounded`; both intentionally refuse to overwrite existing run directories.

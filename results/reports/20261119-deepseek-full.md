# DeepSeek full-dataset results — 19 November 2026

**77/140 correct (55.0%)**. All 140 requests completed across fourteen disjoint ten-question Slurm blocks. There are 56 incorrect answers and seven token-limit stops; no additional JSON/schema failures or transport failures occurred. Among 133 evaluable answers, 77 were correct (57.9%). Explanation quality was not assessed.

## Model and settings

- DeepSeek-R1-Distill-Llama-70B, Q4_K_M, Ollama name `deepseek-r1:70b`. This is the distilled 70B model, not the full original DeepSeek-R1.
- Thinking enabled and verified through the API; JSON Schema output enforced.
- Temperature 0, seed 42, context 40,960, output budget 32,768 tokens, timeout 2,400 seconds.
- Fixed `pilot_v3` dataset: all 140 unique tasks, 20 per task type.
- Mean request time: 211.4 seconds, including token-limit stops. Sum of request times: 8.22 hours; this is not measured Slurm wall time.

## By task type

| Task type | Correct | Overall success | Token-limit stops |
| --- | ---: | ---: | ---: |
| transkription | 2/20 | 10.0% | 4 |
| hamming | 11/20 | 55.0% | 0 |
| translation | 7/20 | 35.0% | 0 |
| motivsuche | 15/20 | 75.0% | 0 |
| alignment | 5/20 | 25.0% | 3 |
| phylo_distanz | 18/20 | 90.0% | 0 |
| phylo_verwandtschaft | 19/20 | 95.0% | 0 |

DeepSeek performed best on phylogenetic relatedness and distance and weakest on transcription, alignment and translation. These results describe this particular quantization, prompt and budget.

## Best saved 140-question runs

| Model | Requested Thinking | Correct | Overall success |
| --- | --- | ---: | ---: |
| gpt-oss:120b | medium | 130/140 | 92.9% |
| qwen3.8:27b | medium | 121/140 | 86.4% |
| qwen3:32b | true | 90/140 | 64.3% |
| deepseek-r1:70b | true | 77/140 | 55.0% |
| qwen3:8b | true | 74/140 | 52.9% |

Different token budgets and JSON modes limit direct comparisons. The [complete comparison](../comparisons.md) retains all Thinking on/off conditions; this table shows one best saved full experiment per model.

## Token-limit stops

All seven stopped with `done_reason: length` at exactly 32,768 generated tokens and an empty final answer. They are counted as unsuccessful among all 140 tasks and excluded from evaluable-answer accuracy. No answer was recovered from hidden Thinking and no retry was substituted.

| Task ID | Type | Block |
| --- | --- | ---: |
| `transkription-46538a94ddc78b04` | transkription | 00 |
| `transkription-b99f58dd114cc1d0` | transkription | 00 |
| `transkription-f9ddc6fd1e7ebbf2` | transkription | 01 |
| `transkription-187c0c81777b3340` | transkription | 01 |
| `alignment-4ba7275dc3c867bc` | alignment | 09 |
| `alignment-eeb61ab228cf6f59` | alignment | 09 |
| `alignment-c8c4061dcefe30d0` | alignment | 09 |

## Verification and provenance

- Archive SHA-256 matches the downloaded checksum: `48a5eee4e27f3ee893abb5bef7146f511f0c49af80093ed16fd3949975ebfab5`.
- All 140 selections match the current dataset and the original plan, without duplicates or missing tasks.
- Source, prompt, schema and dataset hashes match the trusted private DeepSeek runner snapshot.
- All 133 complete final outputs were re-parsed and independently re-evaluated with the existing deterministic evaluator. Every recorded evaluation agrees.
- Overall, task-type and difficulty summaries were independently reproduced for every block. All fourteen state journals report finished.
- Model digest and explicit Thinking verification match across every response.
- The previous smoke scientific files are byte-identical and were not duplicated. Previous campaign journals and reports were not overwritten.

[Selected raw blocks](../runs/deepseek-r1-70b/full/README.md) · [Machine-readable analysis](../provenance/reviews/20261119-deepseek-full-analysis.json) · [Imported-file hashes](../provenance/reviews/20261119-deepseek-full-import-manifest.json) · [New campaign evidence](../provenance/reviews/20261119-deepseek-full/campaign/)

No inference, server action, commit or push was performed during this import.

# Qwen3.5 size and Thinking comparison — 21 November 2026

All four full conditions recorded 140 unique tasks. **122B with Thinking achieved 128/140 (91.4%)**. The 9B Thinking condition is heavily affected by token exhaustion: 85 stops and one HTTP-500 failure. All original failure records remain in the denominators.

## Full dataset

| Model | Thinking | Correct | Overall success | Incorrect | Token stops | Request failures | Evaluable accuracy |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| qwen3.5:9b-q4_K_M | false | 31/140 | 22.1% | 107 | 2 | 0 | 22.5% |
| qwen3.5:9b-q4_K_M | true | 52/140 | 37.1% | 2 | 85 | 1 | 96.3% |
| qwen3.5:122b | false | 52/140 | 37.1% | 65 | 23 | 0 | 44.4% |
| qwen3.5:122b | true | 128/140 | 91.4% | 5 | 7 | 0 | 96.2% |

## Seven-question smoke tests

| Model | Thinking | Correct | Token stops |
| --- | --- | ---: | ---: |
| qwen3.5:9b-q4_K_M | false | 1/7 | 0 |
| qwen3.5:9b-q4_K_M | true | 2/7 | 5 |
| qwen3.5:122b | false | 3/7 | 1 |
| qwen3.5:122b | true | 6/7 | 1 |

## Task types — correct out of 20

| Task type | 9B off | 9B on | 122B off | 122B on |
| --- | ---: | ---: | ---: | ---: |
| transkription | 2 | 4 | 8 | 14 |
| hamming | 10 | 13 | 9 | 20 |
| translation | 0 | 2 | 1 | 19 |
| motivsuche | 5 | 7 | 9 | 18 |
| alignment | 1 | 2 | 3 | 18 |
| phylo_distanz | 0 | 4 | 4 | 19 |
| phylo_verwandtschaft | 13 | 20 | 18 | 20 |

## Interpretation and settings

- 122B with Thinking ranks below GPT-OSS-120B (130/140) and above Qwen3.8-27B (121/140) in the saved best full conditions. Cross-family settings differ.
- The 9B Thinking condition reaches 52/54 correct among evaluable answers, but only 52/140 overall. The 85 truncated answers and one failed request cannot be treated as correct or discarded from overall success.
- All non-failed final outputs that completed were valid JSON/schema outputs. Token stops are counted separately from additional format errors.
- Both sizes and Thinking conditions share the same task IDs, prompt, seed 42, temperature 0, JSON Schema mode, 40,960 context and 32,768 output-token budget.
- Small: dense Qwen3.5-9B Q4_K_M on one A100. Large: Qwen3.5-122B-A10B MoE Q4_K_M on two A100s. Architecture and GPU allocation also differ, so this is not parameter-count isolation.
- The 9B-off model-download failure in r2 was retried under a fresh campaign ID with the same model digest pinned from 9B-on. No failed request was replaced inside a scored run.
- API Thinking controls were verified for completed requests. This alone does not establish a causal account of individual token-limit stops. Explanation quality was not assessed.

## Verification and saved records

Checked 588 records and independently re-evaluated 463 schema-valid answers. Original overall, task-type and difficulty summaries agree. All full blocks have finished journals; each full condition covers the 140-task dataset exactly once. Archive checksums, frozen source and prompt hashes, dataset hashes, task selections, model digests and requested settings were checked. On/off conditions share identical model digests within each size.

[Analysis JSON, including affected task IDs](../provenance/reviews/20261121-qwen35-analysis.json) · [Import hashes](../provenance/reviews/20261121-qwen35-import-manifest.json) · [All conditions and original-answer links](../runs.md)

The selected-run overview keeps one best smoke and full condition per model; both Thinking conditions remain in the full comparison and versioned archives. No inference, server change, commit or push was performed during import.

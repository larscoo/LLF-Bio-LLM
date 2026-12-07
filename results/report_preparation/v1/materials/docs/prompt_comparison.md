# Prompt 1 versus prompt 2 — 23 November 2026

Paired full-dataset comparison on the same 140 questions per model. Prompt 2 adds an instruction to explain reasoning for people with basic bioinformatics knowledge. End-answer success is reported here; educational explanation quality is not assessed.

| Model | Thinking | Prompt 1 correct | Prompt 2 correct | Change | Prompt 1 token stops | Prompt 2 token stops |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| gpt-oss:120b | medium | 130/140 (92.9%) | 134/140 (95.7%) | +4 | 0 | 0 |
| qwen3.5:122b | true | 128/140 (91.4%) | 119/140 (85.0%) | -9 | 7 | 13 |
| qwen3.8:27b | medium | 121/140 (86.4%) | 119/140 (85.0%) | -2 | 0 | 0 |
| qwen3.5:9b-q4_K_M | true | 52/140 (37.1%) | 72/140 (51.4%) | +20 | 85 | 61 |

## Interpretation

GPT-OSS improves by four correct answers and Qwen3.5-9B by twenty. Qwen3.5-122B loses nine and Qwen3.8 loses two. The 9B gain coincides with 24 fewer token stops (85 to 61) and no new transport failure; this does not establish a change in underlying reasoning quality. Qwen3.5-122B has six more token stops (7 to 13).

All new requests completed. There are no additional JSON/schema or transport failures; token-limit stops remain separate unsuccessful outcomes. Wrong answers and missing final answers remain in the overall denominator.

These are single seeded runs. Temperature zero and a fixed seed do not guarantee identical generations; differences are descriptive observations, not proof of a causal prompt effect. The new instruction targets explanation accessibility, which requires a separate human/rubric review.

## Paired answer changes

| Model | Both correct | Newly correct | Previously correct, now unsuccessful | Neither correct |
| --- | ---: | ---: | ---: | ---: |
| qwen3.5:122b | 114 | 5 | 14 | 7 |
| gpt-oss:120b | 128 | 6 | 2 | 4 |
| qwen3.8:27b | 112 | 7 | 9 | 12 |
| qwen3.5:9b-q4_K_M | 46 | 26 | 6 | 62 |

## Controls and verification

- Same task IDs, task inputs/questions, dataset manifest, model weight digest, Ollama version, Thinking setting, temperature, seed, context, output budget, request timeout and JSON mode were checked for each pair.
- All new configurations record prompt version 2.0 and match the frozen prompt content/hash. Original prompt-1 runs remain unchanged.
- Source versions differ: prompt-version support and campaign orchestration were updated. Changed source-file hashes are listed per model in the analysis JSON. This is not a byte-identical runner comparison.
- Every new block contains ten unique tasks and reports a finished journal. Each condition covers all 140 tasks exactly once.
- Archive/member checksums, frozen sources, schemas, prompt, selected tasks and dataset hashes were checked. New final responses and the historical comparison answers were independently re-evaluated with the existing deterministic evaluator.

New records checked: **560**; schema-valid new answers independently evaluated: **486**.

[Machine-readable analysis, per-task transitions and affected IDs](../provenance/reviews/20261123-prompt2-analysis.json) · [Import hashes](../provenance/reviews/20261123-prompt2-import-manifest.json) · [All original answers](../runs.md)

The main overview retains the best saved run per model and question count across prompts. Its Prompt column identifies which prompt won; both versions remain in the historical comparison and archives. GPT-OSS and Qwen3.5-9B now select prompt 2; Qwen3.5-122B and Qwen3.8 retain prompt 1. No server action, inference, commit or push was performed during this import.

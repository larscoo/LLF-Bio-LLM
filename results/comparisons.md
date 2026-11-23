# All historical Mercury comparisons

Mercury experiments, grouped by question count and requested Thinking control. Original answers are linked in the [run catalogue](runs.md); full machine-readable metadata is in [index.json](index.json). Regenerate both with `python3 scripts/build_results.py`. No inference is performed.

## Seven questions — Thinking off

| Model | Contributor / Thinking | Prompt | Output limit | JSON Schema | Correct |
| --- | --- | --- | ---: | --- | ---: |
| [Gemma3-27B](runs.md#mercury-20261115-mercury-20261115-smoke-gemma327b-false-s42) | Lars; off | 1.0 | 6,144 | No | 0/7 |
| [Gemma3-27B](runs.md#mercury-20261116-followup-mercury-20261116-format-gemma-false-s42) | Lars; off | 1.0 | 6,144 | Yes | 1/7 |
| [Qwen3.5-122B-A10B](runs.md#qwen35-20261119-r2-smoke-qwen35-122b-off) | Lars; off | 1.0 | 32,768 | Yes | 3/7 |
| [Qwen3.5-9B](runs.md#qwen35-20261120-9b-off-smoke-qwen35-9b-off) | Lars; off | 1.0 | 32,768 | Yes | 1/7 |
| [Qwen3.8-27B](runs.md#mercury-20261118-smoke-qwen38-off) | Lars; off | 1.0 | 32,768 | Yes | 3/7 |
| [Qwen3-32B](runs.md#qwen32b-pilot-off-1527) | Fabian; off | 1.0 | 1,024 | No | 0/7 |
| [Qwen3-8B](runs.md#20261108t130151z-736872c9) | Lars; off | 1.0 | 2,048 | No | 1/7 |

## Seven questions — Thinking on

| Model | Contributor / Thinking | Prompt | Output limit | JSON Schema | Correct |
| --- | --- | --- | ---: | --- | ---: |
| [DeepSeek-R1-70B](runs.md#mercury-20261118-deepseekfix-smoke-deepseek70-on) | Lars; on | 1.0 | 32,768 | Yes | 4/7 |
| [GPT-OSS-120B](runs.md#mercury-20261118-smoke-gptoss120-medium) | Lars; medium | 1.0 | 32,768 | Yes | 6/7 |
| [Qwen3.5-122B-A10B](runs.md#qwen35-20261119-r2-smoke-qwen35-122b-on) | Lars; on | 1.0 | 32,768 | Yes | 6/7 |
| [Qwen3.5-9B](runs.md#qwen35-20261119-r2-smoke-qwen35-9b-on) | Lars; on | 1.0 | 32,768 | Yes | 2/7 |
| [Qwen3.8-27B](runs.md#mercury-20261118-smoke-qwen38-medium) | Lars; medium | 1.0 | 32,768 | Yes | 5/7 |
| [Qwen3-235B](runs.md#qwen235-smoke-1585) | Lars; on | 1.0 | 6,144 | No | 4/7 |
| [Qwen3-32B](runs.md#qwen32b-pilot-on-1528) | Fabian; on | 1.0 | 1,024 | No | 2/7 |
| [Qwen3-32B](runs.md#qwen32b-pilot-on-4096-1528) | Fabian; on | 1.0 | 4,096 | No | 4/7 |
| [Qwen3-32B](runs.md#qwen32b-pilot-on-6144-1528) | Fabian; on | 1.0 | 6,144 | No | 5/7 |
| [Qwen3-32B](runs.md#20261108t131556z-ff8a43cb) | Lars; on | 1.0 | 16,384 | No | 5/7 |
| [Qwen3-8B](runs.md#20261108t130500z-999bffc7) | Lars; on | 1.0 | 16,384 | No | 4/7 |

## Seven questions — Automatic Thinking

| Model | Contributor / Thinking | Prompt | Output limit | JSON Schema | Correct |
| --- | --- | --- | ---: | --- | ---: |
| [GPT-OSS-120B](runs.md#mercury-20261115-mercury-20261115-smoke-gptoss120b-auto-s42) | Lars; auto | 1.0 | 6,144 | No | 5/7 |

## 140 questions — Thinking off

| Model | Contributor / Thinking | Prompt | Output limit | JSON Schema | Correct | Overall success |
| --- | --- | --- | ---: | --- | ---: | ---: |
| [Qwen3.5-122B-A10B](runs.md#qwen35-20261119-r2-full-qwen35-122b-off) | Lars; off | 1.0 | 32,768 | Yes | 52/140 | 37.1% |
| [Qwen3.5-9B](runs.md#qwen35-20261120-9b-off-full-qwen35-9b-off) | Lars; off | 1.0 | 32,768 | Yes | 31/140 | 22.1% |
| [Qwen3.8-27B](runs.md#mercury-20261118-full-qwen38-off) | Lars; off | 1.0 | 32,768 | Yes | 38/140 | 27.1% |
| [Qwen3-32B](runs.md#mercury-20261115-mercury-20261115-full-qwen332b-false-s42) | Lars; off | 1.0 | 6,144 | No | 4/140 | 2.9% |
| [Qwen3-32B](runs.md#mercury-20261116-followup-mercury-20261116-format-q32-false-s42) | Lars; off | 1.0 | 6,144 | Yes | 34/140 | 24.3% |
| [Qwen3-8B](runs.md#mercury-20261115-mercury-20261115-full-qwen38b-false-s42) | Lars; off | 1.0 | 6,144 | No | 22/140 | 15.7% |

## 140 questions — Thinking on

| Model | Contributor / Thinking | Prompt | Output limit | JSON Schema | Correct | Overall success |
| --- | --- | --- | ---: | --- | ---: | ---: |
| [DeepSeek-R1-70B](runs.md#mercury-20261118-deepseekfix-full-deepseek70-on) | Lars; on | 1.0 | 32,768 | Yes | 77/140 | 55.0% |
| [GPT-OSS-120B](runs.md#mercury-20261118-full-gptoss120-medium) | Lars; medium | 1.0 | 32,768 | Yes | 130/140 | 92.9% |
| [GPT-OSS-120B](runs.md#prompt2-full-20261122-full-gptoss120-medium) | Lars; medium | 2.0 | 32,768 | Yes | 134/140 | 95.7% |
| [Qwen3.5-122B-A10B](runs.md#prompt2-full-20261122-full-qwen35-122b-on) | Lars; on | 2.0 | 32,768 | Yes | 119/140 | 85.0% |
| [Qwen3.5-122B-A10B](runs.md#qwen35-20261119-r2-full-qwen35-122b-on) | Lars; on | 1.0 | 32,768 | Yes | 128/140 | 91.4% |
| [Qwen3.5-9B](runs.md#prompt2-full-20261122-full-qwen35-9b-on) | Lars; on | 2.0 | 32,768 | Yes | 72/140 | 51.4% |
| [Qwen3.5-9B](runs.md#qwen35-20261119-r2-full-qwen35-9b-on) | Lars; on | 1.0 | 32,768 | Yes | 52/140 | 37.1% |
| [Qwen3.8-27B](runs.md#mercury-20261118-full-qwen38-medium) | Lars; medium | 1.0 | 32,768 | Yes | 121/140 | 86.4% |
| [Qwen3.8-27B](runs.md#prompt2-full-20261122-full-qwen38-medium) | Lars; medium | 2.0 | 32,768 | Yes | 119/140 | 85.0% |
| [Qwen3-32B](runs.md#mercury-20261115-mercury-20261115-full-qwen332b-true-s42) | Lars; on | 1.0 | 6,144 | No | 90/140 | 64.3% |
| [Qwen3-8B](runs.md#mercury-20261115-mercury-20261115-full-qwen38b-true-s42) | Lars; on | 1.0 | 6,144 | No | 74/140 | 52.9% |

## Reading the comparison

- Scores use every selected question as the denominator. Incorrect answers, format errors, transport failures and token-limit stops are separate outcomes in the catalogue.
- Lars and Fabian used partly different seven-question selections; different token budgets and JSON modes are separate conditions. These tables are not a controlled ranking across all rows.
- Named Thinking levels are model-specific. GPT-OSS `auto` is distinct from explicitly requested `medium`.
- Targeted retries are not full runs and are excluded from the tables above. [Retry and local-experiment details](runs.md) remain available.
- Historical November 8 smoke summaries are sourced from the separately checksummed reviewed archive; their provenance is explicit in the index.
- DeepSeek full results are included when imported; no local result is evidence of the current Slurm state.

## Detailed reports

- [23 November: prompt 1 versus prompt 2](reports/20261123-prompt-comparison.md)
- [21 November: Qwen3.5 size and Thinking comparison](reports/20261121-qwen35-comparison.md)
- [19 November: DeepSeek full dataset](reports/20261119-deepseek-full.md)
- [19 November: GPT-OSS, Qwen3.8 and DeepSeek smoke](reports/20261119-results.md)
- [17 November: JSON format and larger budgets](reports/20261117-results.md)
- [16 November: initial Mercury comparison](reports/20261116-results.md)

## Verify and refresh

```bash
python3 scripts/build_results.py --check
python3 scripts/verify_artifacts.py
```

The original `responses.jsonl`, configurations, task selections and original summaries remain unchanged. Historical paths are documented in the [cleanup manifest](provenance/layout/repository-cleanup-manifest.json).

# Results

Best saved Mercury runs, shown separately for seven and 140 questions. For GPT-OSS-120B, Qwen3.5-122B-A10B, Qwen3.8-27B and Qwen3.5-9B, the 140-question table includes **both prompt 1.0 and prompt 2.0**, using the same Thinking setting and generation budgets. Other models show their best saved condition. Only complete original experiments qualify; targeted retries and repaired views are excluded. Ties prefer fewer non-evaluable answers, then a smaller output budget, then a stable experiment ID.

All Thinking on/off conditions, Fabian’s runs and historical comparisons remain in [the complete comparison](comparisons.md). Original answers and exact settings are linked in [the catalogue](runs.md). The comparison uses different budgets and task selections and is not a controlled ranking.

## 7 questions

| Model | Thinking | Prompt | Correct | Success | Output limit | JSON Schema |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [GPT-OSS-120B](runs.md#mercury-20261118-smoke-gptoss120-medium) | medium | 1.0 | 6/7 | 85.7% | 32,768 | Yes |
| [Qwen3.5-122B-A10B](runs.md#qwen35-20261119-r2-smoke-qwen35-122b-on) | Yes | 1.0 | 6/7 | 85.7% | 32,768 | Yes |
| [Qwen3.8-27B](runs.md#mercury-20261118-smoke-qwen38-medium) | medium | 1.0 | 5/7 | 71.4% | 32,768 | Yes |
| [Qwen3-32B](runs.md#qwen32b-pilot-on-6144-1528) | Yes | 1.0 | 5/7 | 71.4% | 6,144 | No |
| [DeepSeek-R1-70B](runs.md#mercury-20261118-deepseekfix-smoke-deepseek70-on) | Yes | 1.0 | 4/7 | 57.1% | 32,768 | Yes |
| [Qwen3-235B](runs.md#qwen235-smoke-1585) | Yes | 1.0 | 4/7 | 57.1% | 6,144 | No |
| [Qwen3.5-9B](runs.md#qwen35-20261119-r2-smoke-qwen35-9b-on) | Yes | 1.0 | 2/7 | 28.6% | 32,768 | Yes |
| [Gemma3-27B](runs.md#mercury-20261116-followup-mercury-20261116-format-gemma-false-s42) | No | 1.0 | 1/7 | 14.3% | 6,144 | Yes |

## 140 questions

| Model | Thinking | Prompt | Correct | Success | Output limit | JSON Schema |
| --- | --- | --- | ---: | ---: | ---: | --- |
| [GPT-OSS-120B](runs.md#prompt2-full-20261122-full-gptoss120-medium) | medium | 2.0 | 134/140 | 95.7% | 32,768 | Yes |
| [GPT-OSS-120B](runs.md#mercury-20261118-full-gptoss120-medium) | medium | 1.0 | 130/140 | 92.9% | 32,768 | Yes |
| [Qwen3.5-122B-A10B](runs.md#qwen35-20261119-r2-full-qwen35-122b-on) | Yes | 1.0 | 128/140 | 91.4% | 32,768 | Yes |
| [Qwen3.8-27B](runs.md#mercury-20261118-full-qwen38-medium) | medium | 1.0 | 121/140 | 86.4% | 32,768 | Yes |
| [Qwen3.5-122B-A10B](runs.md#prompt2-full-20261122-full-qwen35-122b-on) | Yes | 2.0 | 119/140 | 85.0% | 32,768 | Yes |
| [Qwen3.8-27B](runs.md#prompt2-full-20261122-full-qwen38-medium) | medium | 2.0 | 119/140 | 85.0% | 32,768 | Yes |
| [Qwen3-32B](runs.md#mercury-20261115-mercury-20261115-full-qwen332b-true-s42) | Yes | 1.0 | 90/140 | 64.3% | 6,144 | No |
| [DeepSeek-R1-70B](runs.md#mercury-20261118-deepseekfix-full-deepseek70-on) | Yes | 1.0 | 77/140 | 55.0% | 32,768 | Yes |
| [Qwen3-8B](runs.md#mercury-20261115-mercury-20261115-full-qwen38b-true-s42) | Yes | 1.0 | 74/140 | 52.9% | 6,144 | No |
| [Qwen3.5-9B](runs.md#prompt2-full-20261122-full-qwen35-9b-on) | Yes | 2.0 | 72/140 | 51.4% | 32,768 | Yes |
| [Qwen3.5-9B](runs.md#qwen35-20261119-r2-full-qwen35-9b-on) | Yes | 1.0 | 52/140 | 37.1% | 32,768 | Yes |

## Files and verification

- [Prompt 1 versus prompt 2: four models](reports/20261123-prompt-comparison.md)
- [Qwen3.5: small/large, Thinking on/off](reports/20261121-qwen35-comparison.md)
- [Selected runs by model](runs/README.md)
- [All historical comparisons, including Thinking on/off](comparisons.md)
- [All original answers and settings](runs.md)
- [Detailed reports](reports/) and [provenance](provenance/README.md)
- [Archived original runs](archives/README.md); local TAR packages are ignored by Git.

DeepSeek full results are now included; see [the detailed analysis](reports/20261119-deepseek-full.md). Local records do not report live server status. LM Studio experiments are excluded from this Mercury overview.

```bash
python3 scripts/build_results.py --check
python3 scripts/verify_artifacts.py
```

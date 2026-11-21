# Results

Best saved Mercury run per model, selected **separately for seven and 140 questions** by overall final-answer success. Only complete original experiments qualify; targeted retries and repaired views are excluded. Ties prefer fewer non-evaluable answers, then a smaller output budget, then a stable experiment ID.

All Thinking on/off conditions, Fabian’s runs and historical comparisons remain in [the complete comparison](comparisons.md). Original answers and exact settings are linked in [the catalogue](runs.md). The comparison uses different budgets and task selections and is not a controlled ranking.

## 7 questions

| Model | Thinking | Correct | Success | Output limit | JSON Schema |
| --- | --- | ---: | ---: | ---: | --- |
| [GPT-OSS-120B](runs/gpt-oss-120b/smoke/README.md) | medium | 6/7 | 85.7% | 32,768 | Yes |
| [Qwen3.5-122B-A10B](runs/qwen3.5-122b/smoke/README.md) | Yes | 6/7 | 85.7% | 32,768 | Yes |
| [Qwen3-32B](runs/qwen3-32b/smoke/README.md) | Yes | 5/7 | 71.4% | 6,144 | No |
| [Qwen3.8-27B](runs/qwen3.8-27b/smoke/README.md) | medium | 5/7 | 71.4% | 32,768 | Yes |
| [DeepSeek-R1-70B](runs/deepseek-r1-70b/smoke/README.md) | Yes | 4/7 | 57.1% | 32,768 | Yes |
| [Qwen3-235B](runs/qwen3-235b/smoke/README.md) | Yes | 4/7 | 57.1% | 6,144 | No |
| [Qwen3.5-9B](runs/qwen3.5-9b/smoke/README.md) | Yes | 2/7 | 28.6% | 32,768 | Yes |
| [Gemma3-27B](runs/gemma3-27b/smoke/README.md) | No | 1/7 | 14.3% | 6,144 | Yes |

## 140 questions

| Model | Thinking | Correct | Success | Output limit | JSON Schema |
| --- | --- | ---: | ---: | ---: | --- |
| [GPT-OSS-120B](runs/gpt-oss-120b/full/README.md) | medium | 130/140 | 92.9% | 32,768 | Yes |
| [Qwen3.5-122B-A10B](runs/qwen3.5-122b/full/README.md) | Yes | 128/140 | 91.4% | 32,768 | Yes |
| [Qwen3.8-27B](runs/qwen3.8-27b/full/README.md) | medium | 121/140 | 86.4% | 32,768 | Yes |
| [Qwen3-32B](runs/qwen3-32b/full/README.md) | Yes | 90/140 | 64.3% | 6,144 | No |
| [DeepSeek-R1-70B](runs/deepseek-r1-70b/full/README.md) | Yes | 77/140 | 55.0% | 32,768 | Yes |
| [Qwen3-8B](runs/qwen3-8b/full/README.md) | Yes | 74/140 | 52.9% | 6,144 | No |
| [Qwen3.5-9B](runs/qwen3.5-9b/full/README.md) | Yes | 52/140 | 37.1% | 32,768 | Yes |

## Files and verification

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

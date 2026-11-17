# Mercury: packages, results and current status

Last updated: 17 November 2026
<br>
Server: `mercury.fhgr.ch`
<br>
Server working directory: `/scratch/coolslars/LLF-Bio-LLM-mercury/project`

## Results overview

Mercury runs only, including Lars's and Fabian's experiments. Complete seven-question and 140-question runs are listed separately below; Thinking off, on and automatic are separate conditions. Output limits are in tokens.

### Seven questions — Thinking off

| Model | Run | Output limit | Correct |
| --- | --- | ---: | ---: |
| Qwen3-8B | Lars | 2,048 | 1/7 |
| Qwen3-32B | Fabian | 1,024 | 0/7 |
| Gemma3-27B | Without JSON Schema | 6,144 | 0/7 |
| Gemma3-27B | With JSON Schema | 6,144 | **1/7** |

### Seven questions — Thinking on

| Model | Run | Output limit | Correct |
| --- | --- | ---: | ---: |
| Qwen3-8B | Lars | 16,384 | 4/7 |
| Qwen3-32B | Fabian | 1,024 | 2/7 |
| Qwen3-32B | Fabian | 4,096 | 4/7 |
| Qwen3-32B | Fabian | 6,144 | **5/7** |
| Qwen3-32B | Lars | 16,384 | **5/7** |
| Qwen3-235B | Lars | 6,144 | 4/7 |

### Seven questions — Automatic Thinking

| Model | Thinking | Output limit | Correct |
| --- | --- | ---: | ---: |
| GPT-OSS-120B | Model default; effective level unverified | 6,144 | **5/7** |

### 140 questions — Thinking off

| Model | JSON Schema | Output limit | Correct | Overall success |
| --- | --- | ---: | ---: | ---: |
| Qwen3-8B | No | 6,144 | 22/140 | 15.7% |
| Qwen3-32B | No | 6,144 | 4/140 | 2.9% |
| Qwen3-32B | Yes | 6,144 | **34/140** | **24.3%** |

### 140 questions — Thinking on

| Model | JSON Schema | Output limit | Correct | Overall success |
| --- | --- | ---: | ---: | ---: |
| Qwen3-8B | No | 6,144 | 74/140 | 52.9% |
| Qwen3-32B | No | 6,144 | **90/140** | **64.3%** |

The targeted retries with a 32,768-token output limit are excluded from these complete-run tables; see the [retry results](#original-truncations-retried-with-a-32768-token-output-limit). Lars and Fabian used partly different questions and settings, so their seven-question results are not directly comparable. Format failures and truncations remain in the denominator and are distinct from scientifically incorrect answers. Qwen3.8-27B stopped before benchmark inference and therefore has no result to list.

The sections below retain the detailed outcomes, timings and historical context. The [original campaign report](reports/20261116-results.md) and [follow-up report](reports/20261117-results.md) provide task-level comparisons and validation evidence.

## Contents of this directory

| File or directory | Purpose |
| --- | --- |
| [archives/](archives/) | Recovery package, results backup and SHA-256 checksums; stored locally and excluded from Git. |
| [Follow-up result report](reports/20261117-results.md) | JSON-schema reruns and higher-budget retries: all 221 responses verified. |
| [November campaign report](reports/20261116-results.md) | Verified results for the four 140-task runs and the additional model smoke tests. |
| [build_package.py](build_package.py) | Builds a new package from tracked working-tree files and explicitly selected additional files. |
| [templates/](templates/) | Setup script, backup script and quick-start instructions for new packages. |
| [Project README.md](../README.md#restore-mercury-after-a-complete-reset) | Complete recovery instructions with terminal commands, Ollama, GPU allocation and a test run. |

### Saved archives

| Archive | Contents |
| --- | --- |
| [LLF-Bio-LLM-followup-results-20261117.tar.gz](archives/LLF-Bio-LLM-followup-results-20261117.tar.gz) | All follow-up runs, original response data and campaign status/logs. |
| [LLF-Bio-LLM-mercury-v2.tar.gz](archives/LLF-Bio-LLM-mercury-v2.tar.gz) | Project snapshot with portable dataset paths, the corrected Ollama adapter, offline review and setup. |
| [LLF-Bio-LLM-results-20261116-092349.tar.gz](archives/LLF-Bio-LLM-results-20261116-092349.tar.gz) | November campaign: original responses, configurations, campaign records and runtime logs. |
| [LLF-Bio-LLM-ergebnisse-reviewed-20261108.tar.gz](archives/LLF-Bio-LLM-ergebnisse-reviewed-20261108.tar.gz) | Historical results, the six Mercury runs, separate technical review reports and runtime logs. |

Each archive has a matching `.sha256` file next to it. The recovery package does
not include an Ollama installation or model weights. The new Mercury runs are in
the separate results backup; the base package does not replace that backup.

## Completed checks

- Successfully used an A100 with 80 GB VRAM through Slurm; both models ran entirely on the GPU.
- Ollama version used in the recorded experiments: `0.40.15`.
- Models: `qwen3:8b` and `qwen3:32b`, both GGUF Q4_K_M.
- All 144 tests passed locally and on Mercury; all 140 reference answers were validated.
- After relocation, historical absolute dataset paths are resolved only when the manifest and file hashes match.
- The Ollama adapter now classifies `done_reason: length` as `output_truncated`.
- Six Ollama runs reviewed offline; three classifications corrected. No model requests repeated.
- All 450 dataset and experiment files recorded before the offline review remained unchanged.

## Results for the seven tasks

**Lars**

| Model | Thinking | Output limit | Correct / 7 | Incorrect | Format errors | Truncated | Mean response time |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen3-8B | off | 2,048 | 1/7 | 6 | 0 | 0 | 11.2 s |
| Qwen3-8B | on | 16,384 | 4/7 | 2 | 0 | 1 | 69.9 s |
| Qwen3-32B | on | 16,384 | 5/7 | 1 | 0 | 1 | 157.9 s |

The run without Thinking used a context size of 8,192 and an output limit of
2,048 tokens. Both Thinking smoke tests used a context size of 32,768, an output
limit of 16,384 and a timeout of 600 seconds. Because the budgets differ, comparison
with the run without Thinking does not isolate the effect of Thinking.
Seven tasks are not enough for a reliable model selection.

**Fabian**

| Model | Thinking | Output limit | Correct / 7 | Incorrect | Format errors | Truncated | Mean response time |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen3-32B | off | 1,024 | 0/7 | 3 | 4 | 0 | 74.8 s |
| Qwen3-32B | on | 1,024 | 2/7 | 0 | 0 | 5 | 35.4 s |
| Qwen3-32B | on | 4,096 | 4/7 | 2 | 0 | 1 | 50.5 s |
| Qwen3-32B | on | 6,144 | 5/7 | 2 | 0 | 0 | 51.4 s |

| Task type | Thinking off, 1,024 | Thinking on, 1,024 | Thinking on, 4,096 | Thinking on, 6,144 |
| --- | --- | --- | --- | --- |
| Transcription | incorrect | truncated | incorrect | correct |
| Hamming distance | format error | correct | correct | correct |
| Translation | incorrect | truncated | incorrect | incorrect |
| Motif search | format error | truncated | correct | correct |
| Alignment | incorrect | truncated | truncated | incorrect |
| Phylogenetic distance | format error | truncated | correct | correct |
| Phylogenetic relatedness | format error | correct | correct | correct |

### Interpretation and limitations

The final run achieves **5/7 correct answers (71.4%)** without truncation;
translation and alignment remain incorrect. At an output limit of 1,024, both
evaluable Thinking answers are correct, but five other tasks are truncated:
the overall success rate is therefore 2/7 (28.6%), not 100%.

Larger budgets reduce truncation in these individual runs. However, each run
contains seven new model requests; it does not merely continue previously failed
responses. This does not guarantee the same behavior for other tasks or repeated
runs. Do not pool these results with Lars's seven tasks or interpret the two
5/7 results as a direct tie on identical tasks.

## Campaign results: 15–16 November 2026

| Model | Thinking | Correct | Overall success | Incorrect | Format errors | Truncated | Mean time |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen3-8B | off | 22/140 | 15.7% | 117 | 0 | 1 | 1.8 s |
| Qwen3-8B | on | 74/140 | 52.9% | 27 | 0 | 39 | 34.4 s |
| Qwen3-32B | off | 4/140 | 2.9% | 68 | 67 | 1 | 4.7 s |
| Qwen3-32B | on | 90/140 | 64.3% | 22 | 0 | 28 | 72.3 s |
| Gemma3-27B | off | 0/7 | 0.0% | 0 | 6 | 1 | 28.6 s |
| GPT-OSS-120B | auto | 5/7 | 71.4% | 1 | 0 | 1 | 28.3 s |
| Qwen3-235B | on | 4/7 | 57.1% | 0 | 0 | 3 | 84.1 s |

All seven new runs have complete response records (581 requests total), with no transport failures. The best full-run result is Qwen3-32B with Thinking at **90/140 (64.3%)**. All 67 format failures in the 32B run without Thinking and all six Gemma format failures are Markdown-fenced JSON. Truncated and malformed outputs remain separate from scientifically incorrect answers. Qwen3.8-27B stopped at preflight because `think=true` is unsupported; it has no benchmark result.

See the [detailed analysis](reports/20261116-results.md) for task-type breakdowns, validation evidence, limitations and follow-up experiments. The original answers are preserved in the [run directories](../experiments/runs/). The earlier seven-task tables above use different budgets and must not be treated as direct comparisons to this campaign.

## Follow-up campaign: results verified on 17 November 2026

The [16 November follow-up instructions](campaigns/20261116-followup/README.md) include a portable upload package, checksum verification, batch submission and progress commands. They define two schema-constrained format reruns (147 tasks) and token-budget follow-ups for exactly the 74 original truncations. All 221 requests use new run IDs and are now recorded. The [follow-up result report](reports/20261117-results.md) contains the verified comparison and original-file provenance.

### JSON-schema reruns

| Model, Thinking off | Original correct | Schema correct | Format errors after change | Truncated after change |
| --- | ---: | ---: | ---: | ---: |
| Qwen3-32B | 4/140 | **34/140 (24.3%)** | 0 | 0 |
| Gemma3-27B | 0/7 | **1/7 (14.3%)** | 0 | 0 |

All 147 format-phase outputs are evaluable. Among Qwen3-32B's 67 original format-failure tasks, 30 new answers are correct and 37 are incorrect; the previous four correct tasks remain correct.

### Original truncations retried with a 32,768-token output limit

| Model | Thinking | Tasks | Correct | Incorrect | Truncated | Mean time |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Qwen3-8B | off | 1 | 0 | 0 | 1 | 349.5 s |
| Qwen3-8B | on | 39 | 8 | 20 | 11 | 168.7 s |
| Qwen3-32B | off | 1 | 0 | 1 | 0 | 6.3 s |
| Qwen3-32B | on | 28 | 10 | 14 | 4 | 345.4 s |
| Gemma3-27B | off | 1 | 0 | 1 | 0 | 8.3 s |
| GPT-OSS-120B | auto | 1 | 1 | 0 | 0 | 138.6 s |
| Qwen3-235B | on | 3 | 2 | 1 | 0 | 256.9 s |

Of the 74 retry outputs, **21 are correct, 37 are incorrect and 16 still truncate**; none fail the JSON format or transport checks. These are selected subsets, not new complete benchmark scores. For Qwen3-32B off and Gemma, both schema output and the budget changed. The original full-run results above remain unchanged; retry successes must not silently replace their original answers.

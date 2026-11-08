# Mercury: packages, results and current status

Last updated: 8 November 2026
<br>
Server: `mercury.fhgr.ch`
<br>
Server working directory: `/scratch/coolslars/LLF-Bio-LLM-mercury/project`

## Contents of this directory

| File or directory | Purpose |
| --- | --- |
| [archives/](archives/) | Recovery package, results backup and SHA-256 checksums; stored locally and excluded from Git. |
| [build_package.py](build_package.py) | Builds a new package from tracked working-tree files and explicitly selected additional files. |
| [templates/](templates/) | Setup script, backup script and quick-start instructions for new packages. |
| [Project README.md](../README.md#restore-mercury-after-a-complete-reset) | Complete recovery instructions with terminal commands, Ollama, GPU allocation and a test run. |

### Saved archives

| Archive | Contents |
| --- | --- |
| [LLF-Bio-LLM-mercury-v2.tar.gz](archives/LLF-Bio-LLM-mercury-v2.tar.gz) | Project snapshot with portable dataset paths, the corrected Ollama adapter, offline review and setup. |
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

# Mercury campaign — 15 November 2026

Approved scope: two seven-question pilots with new local model families, followed
by full 140-question runs for Qwen3-8B and Qwen3-32B, each with Thinking off and on.
Total: **574 benchmark requests in six runs**. No external inference API is used.

| Group | Model | Selection | Thinking | Requests |
| --- | --- | --- | --- | ---: |
| `new-models` | `gpt-oss:120b` | Same seven questions as the earlier smoke test | Advertised default (`auto`) | 7 |
| `new-models` | `gemma3:27b` | Same seven questions | Off; non-thinking model | 7 |
| `qwen38b` | `qwen3:8b` | All 140 questions | Off, then on | 280 |
| `qwen332b` | `qwen3:32b` | All 140 questions | Off, then on | 280 |

The shared requested settings are context 16,384, output limit 6,144, temperature
0, generation/selection seed 42 and transport timeout 1,200 seconds. Structured
output remains off. Prompt, schemas, original dataset and reference solvers are
unchanged. Exact input/source hashes, task IDs and immutable run IDs are in
`plan.json`. Historical runs are preserved and not resumed under different settings.

The two Qwen Thinking conditions share the same budgets. GPT-OSS uses a different
model family with its advertised default reasoning setting; Gemma has no separate
Thinking mode. Their results are exploratory family comparisons, not an isolated
test of Thinking. Failed/truncated outputs remain in the overall denominator and
are reported separately. There are no automatic retries or response repairs.

Mercury had one free A100 80 GB when this campaign was prepared. The user selected
GPT-OSS-120B rather than waiting for both GPUs for Qwen3-235B. This is a large model
that fits the available single-GPU allocation, not a claim that it is the largest
model the entire server could ever run. Ollama lists GPT-OSS-120B at about 65 GB,
and documents single-80-GB-GPU support. Gemma3-27B is a local Google family model,
not the Gemini cloud API. Sources: [GPT-OSS](https://ollama.com/library/gpt-oss:120b),
[Gemma3](https://ollama.com/library/gemma3:27b).

Each Slurm job owns one GPU, eight CPU cores, 128 GB host RAM and its own loopback
Ollama process. A model is loaded using an empty request (no extra benchmark
question), and GPU placement is recorded before inference. At least 98% of the
reported loaded model memory must be resident in VRAM. Loading is excluded from
the benchmark request timings and logged separately; do not compare these times
as identical cold-start measurements to historical runs.

The jobs write status and logs under `status/GROUP/`, and immutable run artifacts
under `experiments/runs/mercury-20261115-*`. Jobs continue after Termius closes.
If a group fails, inspect its `state.json`, `ollama.log`, backend check and runner
log. Never resubmit a group with existing run artifacts: an interrupted request
may already have been sent. The existing shared runner's journal rules remain
in effect; failures do not authorize a new sample.

Check status on Mercury:

```bash
squeue -u "$USER"
cat /scratch/coolslars/LLF-Bio-LLM-mercury/project/mercury_artifacts/campaigns/20261115/submission.json
```

After all jobs finish, validate the counts, save a results table and back up the
new results plus this campaign directory off Mercury. The existing package
`backup.py` includes experiment outputs but not this campaign directory, so the
latter must be included explicitly in a campaign backup.

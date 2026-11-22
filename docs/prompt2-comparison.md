# Prompt 2.0 — four-model Mercury comparison

Campaign `prompt2-20261122`; prepared 22 November 2026. All server commands are executed by the user. Use a fresh isolated directory; the package includes code and the frozen dataset, not model weights or old result directories.

## Conditions

| Condition | Ollama model | Thinking | A100 GPUs | Smoke | Full |
| --- | --- | --- | ---: | ---: | ---: |
| `qwen35-122b-on` | `qwen3.5:122b` | true | 2 | 7 | 140 |
| `gptoss120-medium` | `gpt-oss:120b` | medium | 1 | 7 | 140 |
| `qwen38-medium` | `qwen3.8:27b` | medium | 1 | 7 | 140 |
| `qwen35-9b-on` | `qwen3.5:9b-q4_K_M` | true | 1 | 7 | 140 |

The explicit Thinking modes come from each model's previous best full condition. There are 28 smoke and 560 full requests. Each condition uses identical smoke IDs and the same 140-task `pilot_v3` dataset, temperature 0, seed 42, JSON Schema, context 40,960 and output budget 32,768. Request timeout is 2,400 seconds. The large Qwen3.5 is an MoE model, the small Qwen3.5 is dense.

The new system prompt is `llm_experiments/prompts/bioinformatics_explanation_v2.txt`, version **2.0**. It asks for explanations suitable for basic bioinformatics knowledge. Actual content, hash and version are stored in every run configuration. Model digests are pinned to the previously imported full runs. Inference source/dataset inputs are frozen in this campaign's `source_snapshot/`; old campaign snapshots remain unchanged.

Budget-limited responses remain unsuccessful in overall success and are excluded from evaluable-answer accuracy. The previous 9B Thinking run had 85/140 token stops. The same budget is retained here for comparison with prompt 1.0. This experiment evaluates prompt wording under fixed saved model settings; it does not automatically assess explanation quality. Any infrastructure/code-version differences are recorded in source hashes.

## 1. Upload

Use Termius SFTP to upload both files from the Mac project `results/archives/` to `/scratch/coolslars/`:

```text
LLF-Bio-LLM-prompt2-20261122.tar.gz
LLF-Bio-LLM-prompt2-20261122.tar.gz.sha256
```

## 2. Verify and set up on Mercury

In a login shell, outside an old interactive GPU allocation:

```bash
cd /scratch/coolslars
sha256sum -c LLF-Bio-LLM-prompt2-20261122.tar.gz.sha256
```

Continue only if it reports `OK`. The following extraction refuses to overwrite an existing directory:

```bash
test ! -e LLF-Bio-LLM-prompt2-20261122 && \
  tar -xzf LLF-Bio-LLM-prompt2-20261122.tar.gz
cd /scratch/coolslars/LLF-Bio-LLM-prompt2-20261122
sha256sum -c SHA256SUMS
```

If the directory already existed or any checksum fails, stop and inspect the output. Otherwise:

```bash
cd /scratch/coolslars/LLF-Bio-LLM-prompt2-20261122/project
python3 -m venv .mercury-venv
source .mercury-venv/bin/activate
python --version
test -x /scratch/coolslars/software/ollama/bin/ollama
```

Python 3.10+ is required; no pip dependencies. Jobs use the existing Ollama binary and shared cache `/scratch/coolslars/models/ollama`. Cached models must match their pinned digests. Each job starts a private loopback Ollama server and checks explicit Thinking support and GPU residency. Do not update shared model tags during this comparison. A mismatch stops the job rather than silently choosing different weights.

## 3. Smoke tests

Preview all four Slurm commands:

```bash
python scripts/mercury/campaign.py submit \
  --campaign prompt2-20261122 --phase smoke --dry-run
```

After a successful preview:

```bash
python scripts/mercury/campaign.py submit \
  --campaign prompt2-20261122 --phase smoke
```

Expect four `Submitted` job IDs. You can then close Termius. 122B reserves both GPUs; the other jobs reserve one each. Two small-model jobs may run together when Slurm allocates both GPUs. A 122B job cannot overlap another GPU job on this two-GPU server. Submission order is not a scheduling guarantee.

## 4. Status and troubleshooting

After reconnecting:

```bash
cd /scratch/coolslars/LLF-Bio-LLM-prompt2-20261122/project
source .mercury-venv/bin/activate
python scripts/mercury/campaign.py status --campaign prompt2-20261122
squeue -u "$USER" -o "%.18i %.28j %.2t %.10M %R"
```

Logs: `results/provenance/campaigns/prompt2-20261122/logs/`. Per-job journals, model placement and API metadata: `results/provenance/campaigns/prompt2-20261122/status/`. The launcher derives its project path from the plan, so Slurm's spool copy does not change resolution.

Wait for all four smoke counters to show `7/7` and their state journals to say `finished`. A complete record count is not sufficient if a journal reports a runtime failure. Incorrect scientific answers do not block full submission.

## 5. Full runs — 140 questions each

Only after smoke completion, preview and then submit:

```bash
python scripts/mercury/campaign.py submit \
  --campaign prompt2-20261122 --phase full --dry-run
```

If the gate passes:

```bash
python scripts/mercury/campaign.py submit \
  --campaign prompt2-20261122 --phase full
```

Each condition is a fourteen-block array with ten tasks per block and `%1` concurrency. Each block reserves twelve hours; submitted jobs continue when Termius closes. Reservations prevent accidental duplicate submissions.

If smoke token-limit stops block the gate, inspect them first. The following optional acknowledgement accepts genuine length stops while preserving their outcomes, counts and budgets; it does not waive other technical errors:

```bash
python scripts/mercury/campaign.py submit \
  --campaign prompt2-20261122 --phase full \
  --allow-smoke-truncation --dry-run
```

Only if that succeeds and you intend to retain the same budget:

```bash
python scripts/mercury/campaign.py submit \
  --campaign prompt2-20261122 --phase full \
  --allow-smoke-truncation
```

Do not change pinned sources, reset submission files or mix retry budgets into these original conditions. Use a fresh campaign ID for a new budget experiment.

## 6. Backup and download

Once all four full conditions show `140/140`, their jobs are finished and no request is active:

```bash
python scripts/mercury/campaign.py backup --campaign prompt2-20261122
```

On the Mac, using the existing SSH alias `fhme`:

```bash
cd /Volumes/fhgr/Code-Projekte/LLF-Bio-LLM
scp 'fhme:/scratch/coolslars/LLF-Bio-LLM-prompt2-20261122/project/results/archives/prompt2-20261122-results-*' \
  results/archives/
cd results/archives
for checksum in prompt2-20261122-results-*.sha256; do
  shasum -a 256 -c "$checksum"
done
```

Retain both archive and checksum. The backup includes actual answers, source snapshots, plan, settings, model metadata and journals. Tell the assistant when the files are on the Mac for an offline import and prompt-1-versus-prompt-2 comparison.

# Prompt 2.0 — direct full runs

Campaign `prompt2-full-20261122`, prepared 22 November 2026. This replaces the earlier proposed smoke-first campaign. Use this package for direct full submission. No smoke tasks or smoke-result gate are present. Do not submit the older campaign as well.

| Model | Thinking | GPUs | Questions |
| --- | --- | ---: | ---: |
| GPT-OSS-120B | medium | 1 | 140 |
| Qwen3.5-122B-A10B | true | 2 | 140 |
| Qwen3.8-27B | medium | 1 | 140 |
| Qwen3.5-9B Q4_K_M | true | 1 | 140 |

There are **560 requests**, in four arrays of fourteen ten-question blocks. Each array permits one block at a time (`%1`). Each block reserves twelve hours, eight CPUs and 128 GB host RAM. Explicit full-only mode requires a pinned model digest for every condition. The jobs still verify model identity, explicit Thinking support and GPU residency before inference. Old results are not prerequisites and are not copied into this package.

All models use the original 140 `pilot_v3` tasks and prompt version **2.0**, temperature 0, seed 42, JSON Schema, context 40,960, max output 32,768 and request timeout 2,400 seconds. Digests and Thinking settings match the previous full conditions. The prior 9B Thinking run had 85 token-limit stops; budgets are preserved for prompt comparison. Stops remain in the all-task denominator. Explanations are not automatically scored for educational quality.

## Upload

Upload both files from the Mac project's `results/archives/` to `/scratch/coolslars/` using Termius SFTP:

```text
LLF-Bio-LLM-prompt2-full-20261122.tar.gz
LLF-Bio-LLM-prompt2-full-20261122.tar.gz.sha256
```

## Server setup

Run on Mercury yourself, in a login shell outside an old interactive allocation:

```bash
cd /scratch/coolslars
sha256sum -c LLF-Bio-LLM-prompt2-full-20261122.tar.gz.sha256
```

Only after `OK`, extract to a fresh directory:

```bash
test ! -e LLF-Bio-LLM-prompt2-full-20261122 && \
  tar -xzf LLF-Bio-LLM-prompt2-full-20261122.tar.gz
cd /scratch/coolslars/LLF-Bio-LLM-prompt2-full-20261122
sha256sum -c SHA256SUMS
```

Stop if the directory already exists or any checksum fails. Otherwise:

```bash
cd project
python3 -m venv .mercury-venv
source .mercury-venv/bin/activate
python --version
test -x /scratch/coolslars/software/ollama/bin/ollama
```

Python 3.10+ is required; no pip installation. The existing Ollama binary and model cache at `/scratch/coolslars/models/ollama` are reused. Each job starts a private loopback server. Cached model digests must match the plan; do not update shared model tags during the comparison.

## Submit the 140 questions directly

Preview only (does not generate any answers):

```bash
python scripts/mercury/campaign.py submit \
  --campaign prompt2-full-20261122 --phase full --dry-run
```

After successful validation, actually submit:

```bash
python scripts/mercury/campaign.py submit \
  --campaign prompt2-full-20261122 --phase full
```

Expect four `Submitted` job IDs. No smoke submission and no `--allow-smoke-truncation` option are needed. You can close Termius after submission returns. The 122B condition requires both GPUs; the other conditions reserve one each and may overlap when Slurm permits. Queueing is expected; currently free GPUs do not guarantee immediate allocation of every job.

## Status

After reconnecting:

```bash
cd /scratch/coolslars/LLF-Bio-LLM-prompt2-full-20261122/project
source .mercury-venv/bin/activate
python scripts/mercury/campaign.py status --campaign prompt2-full-20261122
squeue -u "$USER" -o "%.18i %.28j %.2t %.10M %R"
```

Logs and state journals are under `results/provenance/campaigns/prompt2-full-20261122/{logs,status}/`. Existing submitted groups are skipped, while ambiguous records and existing run directories block blind resubmission. Each original response remains unchanged, including errors and token stops.

## Back up and download

When all four full conditions have 140/140 records, their journals say finished and no request is active:

```bash
python scripts/mercury/campaign.py backup --campaign prompt2-full-20261122
```

On the Mac, using your existing `fhme` SSH alias:

```bash
cd /Volumes/fhgr/Code-Projekte/LLF-Bio-LLM
scp 'fhme:/scratch/coolslars/LLF-Bio-LLM-prompt2-full-20261122/project/results/archives/prompt2-full-20261122-results-*' \
  results/archives/
cd results/archives
for checksum in prompt2-full-20261122-results-*.sha256; do
  shasum -a 256 -c "$checksum"
done
```

Keep archive and checksum for an offline prompt-1-versus-prompt-2 evaluation. All server actions are executed by the user; local preparation does not submit jobs.

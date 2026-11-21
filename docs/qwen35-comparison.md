# Qwen3.5 size comparison — Mercury commands

Prepared on 19 November 2026; revision 2 fixes Slurm spool-path resolution. The initial jobs 1703–1706 exited before starting Python or sending model requests. Their old campaign records remain unchanged. Run all server commands yourself. The upload is self-contained code and dataset inputs; model weights are downloaded inside GPU batch jobs.

## Experimental design

| Condition | Ollama model | Thinking | A100 GPUs | Smoke | Full |
| --- | --- | --- | ---: | ---: | ---: |
| `qwen35-9b-off` | `qwen3.5:9b-q4_K_M` | off | 1 | 7 | 140 |
| `qwen35-9b-on` | `qwen3.5:9b-q4_K_M` | on | 1 | 7 | 140 |
| `qwen35-122b-off` | `qwen3.5:122b` | off | 2 | 7 | 140 |
| `qwen35-122b-on` | `qwen3.5:122b` | on | 2 | 7 | 140 |

Each condition uses the same seven smoke task IDs, the same 140 unique full task IDs, prompt, dataset, JSON Schema mode, temperature 0, seed 42, context 40,960, output budget 32,768 and request timeout 2,400 seconds. There are 28 smoke requests and 560 full requests. Smoke questions also occur in the full dataset; they are separate experiments, not independent extra test questions.

The small model is dense; the large model is Qwen3.5-122B-A10B, a mixture of experts. This compares size and architecture, not parameter count alone. Both use Q4_K_M as advertised by Ollama at preparation time. Full model digests, actual metadata, backend versions and Thinking controls are recorded and pinned from each smoke run. The on/off smoke digests for each model must agree before the combined full submission.

The large model download is approximately 81 GB, before runtime/context memory. Its batch jobs reserve both A100 80 GB GPUs and wait until both are available. Fully GPU-resident loading is checked before benchmark requests; fitting has not been tested remotely. Small jobs reserve one GPU. Each full condition uses fourteen ten-question array blocks with `%1` concurrency. Each block has a twelve-hour wall-time allocation. An individual request can use up to 2,400 seconds; all ten requests at that limit take 6 h 40 min plus loading/overhead.

Sources checked: [small Q4_K_M model](https://ollama.com/library/qwen3.5:9b-q4_K_M), [large Ollama model](https://ollama.com/library/qwen3.5:122b), [large model architecture](https://huggingface.co/Qwen/Qwen3.5-122B-A10B).

## 1. Upload from the Mac

Upload these two files with Termius SFTP to `/scratch/coolslars/`:

```text
results/archives/LLF-Bio-LLM-qwen35-20261119-r2.tar.gz
results/archives/LLF-Bio-LLM-qwen35-20261119-r2.tar.gz.sha256
```

The package creates a separate `LLF-Bio-LLM-qwen35-20261119-r2/` directory. It uses the existing Ollama executable at `/scratch/coolslars/software/ollama/bin/ollama` and the existing model cache at `/scratch/coolslars/models/ollama`. No Git pull or replacement of the previous Mercury project is needed.

## 2. Verify, extract and set up on Mercury

Run this in the Mercury login shell, outside an old interactive GPU allocation:

```bash
cd /scratch/coolslars
sha256sum -c LLF-Bio-LLM-qwen35-20261119-r2.tar.gz.sha256
```

Continue only if it reports `OK`. Then extract into a fresh directory:

```bash
test ! -e LLF-Bio-LLM-qwen35-20261119-r2 && \
  tar -xzf LLF-Bio-LLM-qwen35-20261119-r2.tar.gz
cd /scratch/coolslars/LLF-Bio-LLM-qwen35-20261119-r2
sha256sum -c SHA256SUMS
```

Continue only if every file reports `OK`. If the directory already exists, inspect it first; do not extract over an existing submitted campaign.

```bash
cd /scratch/coolslars/LLF-Bio-LLM-qwen35-20261119-r2/project
python3 -m venv .mercury-venv
source .mercury-venv/bin/activate
python --version

test -x /scratch/coolslars/software/ollama/bin/ollama
/scratch/coolslars/software/ollama/bin/ollama --version
```

Python 3.10 or newer is required; there are no pip dependencies. A warning that Ollama is not running in the login shell is expected. Each batch job starts its own loopback-only Ollama instance on a free port. The current binary must support the model and verified boolean Thinking controls. A preflight failure blocks the benchmark; it does not silently switch models, prompts or Thinking modes.

## 3. Submit the four smoke tests

First validate and inspect the Slurm requests without submitting:

```bash
python scripts/mercury/campaign.py submit \
  --campaign qwen35-20261119-r2 --phase smoke --dry-run
```

The two `122b` commands must show `--gres=gpu:a100:2`; the `9b` commands must show `--gres=gpu:a100:1`. Then submit:

```bash
python scripts/mercury/campaign.py submit \
  --campaign qwen35-20261119-r2 --phase smoke
```

After submission returns job IDs, you can close Termius. The jobs run through Slurm. Model downloads occur during the jobs, including the approximately 81 GB large model, so initial progress may remain at zero during download/loading.

## 4. Watch progress

After reconnecting, activate the new project environment:

```bash
cd /scratch/coolslars/LLF-Bio-LLM-qwen35-20261119-r2/project
source .mercury-venv/bin/activate
python scripts/mercury/campaign.py status --campaign qwen35-20261119-r2
squeue -u "$USER" -o "%.18i %.28j %.2t %.10M %R"
```

To refresh the response counters:

```bash
watch -n 30 '.mercury-venv/bin/python scripts/mercury/campaign.py status --campaign qwen35-20261119-r2'
```

Submission/runner logs are in `results/provenance/campaigns/qwen35-20261119-r2/logs/`. Per-job journals, download logs, preload metadata and GPU placement are under `results/provenance/campaigns/qwen35-20261119-r2/status/`. For example, inspect a large-model job that remains at zero:

```bash
cat results/provenance/campaigns/qwen35-20261119-r2/status/smoke-qwen35-122b-on-00/state.json
tail -n 50 results/provenance/campaigns/qwen35-20261119-r2/status/smoke-qwen35-122b-on-00/qwen35-20261119-r2-smoke-qwen35-122b-on-00/pull.log
```

If the job has not started or the model was already cached, the relevant files may not exist yet. A `recorded` count alone does not prove successful completion: also check the state journal and failure/truncation counters.

## 5. Submit all 140 questions per condition

Wait until all four smoke conditions have `7/7 recorded` and their journals say `finished`. Review technical failures before continuing. Scientific wrong answers do not block the full run.

```bash
python scripts/mercury/campaign.py submit \
  --campaign qwen35-20261119-r2 --phase full --dry-run
```

If validation succeeds, submit:

```bash
python scripts/mercury/campaign.py submit \
  --campaign qwen35-20261119-r2 --phase full
```

This creates four arrays, each with fourteen ten-question blocks. `%1` means at most one block from each condition runs at once; the 122B blocks each occupy both GPUs. Queue waiting is expected. These jobs also continue after closing Termius.

If the gate reports token-limit stops, inspect the smoke records first. To deliberately accept genuine length stops without removing or rescoring them, use the explicit opt-in in both preview and submission:

```bash
python scripts/mercury/campaign.py submit \
  --campaign qwen35-20261119-r2 --phase full \
  --allow-smoke-truncation --dry-run

python scripts/mercury/campaign.py submit \
  --campaign qwen35-20261119-r2 --phase full \
  --allow-smoke-truncation
```

This option accepts only completed length stops. It does not waive format failures, unsupported Thinking controls, changed weights or transport errors. It does not increase budgets or retry any answers. Existing submitted condition groups are skipped; ambiguous submission records and existing run artifacts require inspection instead of blind resubmission.

## 6. Back up completed results and return them

Once all four full conditions show `140/140 recorded` and no jobs are active:

```bash
python scripts/mercury/campaign.py status --campaign qwen35-20261119-r2
python scripts/mercury/campaign.py backup --campaign qwen35-20261119-r2
```

The backup command prints a new timestamped archive path under this isolated project's `results/archives/`. Download that archive and its `.sha256` companion to the Mac project’s `results/archives/` folder. It includes actual responses, selections, source snapshots, plans, model metadata and job journals. Tell the assistant when it is available for import and comparison.

## Local preparation and validation

The plan and upload package have already been prepared. To build another archive from the same unsubmitted plan locally, choose a fresh output name:

```bash
python3 scripts/mercury/build_campaign_package.py \
  --campaign qwen35-20261119-r2 \
  --guide docs/qwen35-comparison.md \
  --output results/archives/LLF-Bio-LLM-qwen35-20261119-r2-copy.tar.gz
```

Existing archives are never overwritten. The builder validates the frozen inputs again in the isolated copy. No model weights are included. If runtime/orchestrator code needs changing after preparation, create a fresh campaign ID and snapshot rather than modifying pinned inputs.

## Repair an already uploaded first package

Use this only for the original directory after jobs 1703–1706 failed with `/var/spool/.mercury-venv/bin/python: No such file or directory`. No benchmark responses were produced. Slurm spools the batch script, so `${BASH_SOURCE[0]}` identifies a spool file rather than the project. Revision 2 derives the project from the absolute campaign-plan path. The regression test executes the copied script outside the repository for both smoke and full-array cases.

In the original Mercury directory, replace only the launcher:

```bash
cd /scratch/coolslars/LLF-Bio-LLM-qwen35-20261119/project
source .mercury-venv/bin/activate
cat > scripts/mercury/run_job.sh <<'SH'
#!/usr/bin/env bash
set -euo pipefail
if [ "$#" -ne 3 ]; then
  echo "Usage: run_job.sh PLAN PHASE CONDITION" >&2
  exit 2
fi
# Slurm copies this script into its spool; resolve the project from the plan.
LLF_PLAN_DIR="$(cd -- "$(dirname -- "$1")" && pwd)"
LLF_PLAN_PATH="$LLF_PLAN_DIR/$(basename -- "$1")"
LLF_PROJECT_ROOT="$(cd -- "$LLF_PLAN_DIR/../../../.." && pwd)"
LLF_SCRIPT_DIR="$LLF_PROJECT_ROOT/scripts/mercury"
test -f "$LLF_PLAN_PATH"
export PYTHONDONTWRITEBYTECODE=1
cd "$LLF_PROJECT_ROOT"
exec "$LLF_PROJECT_ROOT/.mercury-venv/bin/python" "$LLF_SCRIPT_DIR/run_job.py" \
  "$LLF_PLAN_PATH" "$2" "$3" "${SLURM_ARRAY_TASK_ID:-0}"
SH
bash -n scripts/mercury/run_job.sh
```

Create a fresh plan so the original submission records, failure logs and pinned inputs stay unchanged:

```bash
python scripts/mercury/campaign.py prepare \
  --config scripts/mercury/qwen35_comparison.json --id qwen35-20261119-r2
python scripts/mercury/campaign.py submit \
  --campaign qwen35-20261119-r2 --phase smoke --dry-run
```

Only after both commands succeed, submit:

```bash
python scripts/mercury/campaign.py submit \
  --campaign qwen35-20261119-r2 --phase smoke
```

Continue with the status/full/backup commands above using `--campaign qwen35-20261119-r2`. When repairing the original upload, stay in its original project directory rather than the separate fresh revision-2 package directory. Do not delete old reservations or resubmit the old campaign.

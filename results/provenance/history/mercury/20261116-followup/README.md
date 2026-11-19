# Mercury follow-up: JSON format and token budgets

Prepared on 16 November 2026. This is an explicitly authorized **new experiment**, not a repair or continuation of historical responses. No server jobs have been submitted by Codex. The strict parser, prompts, reference solver, dataset and historical scores remain unchanged.

## What changes

The existing runner already supports `--structured-output schema`. It sends the task-specific JSON Schema in Ollama's `format` field, constraining the final answer to the expected `answer` / `explanation` object instead of relying on prompt instructions alone. This addresses Markdown fences at generation time; it does not strip fences or silently repair previous outputs. Scientific correctness and nonempty explanations are still validated locally. Unsupported requests fail rather than falling back to unconstrained output.

See [Ollama structured outputs](https://github.com/ollama/ollama/blob/main/docs/capabilities/structured-outputs.mdx). Support on Mercury's actual model/server combination will be established by these new responses, not by the documentation or read-only metadata preflight. Truncation can still prevent a valid final answer.

| Phase | Model / condition | Selected tasks | Context | Output limit | Format |
| --- | --- | ---: | ---: | ---: | --- |
| format | Qwen3-32B, Thinking off | All 140 original questions | 16,384 | 6,144 | schema |
| format | Gemma3-27B, non-thinking | All seven original smoke questions | 16,384 | 6,144 | schema |
| tokens | Qwen3-8B, Thinking off / on | 1 / 39 original truncations | 40,960 | 32,768 | off |
| tokens | Qwen3-32B, Thinking off / on | 1 / 28 original truncations | 40,960 | 32,768 | schema / off |
| tokens | Gemma3-27B, non-thinking | 1 original truncation | 40,960 | 32,768 | schema |
| tokens | GPT-OSS-120B, auto Thinking | 1 original truncation | 40,960 | 32,768 | off |
| tokens | Qwen3-235B, Thinking on | 3 original truncations | 40,960 | 32,768 | off |

**221 new benchmark requests**: 147 format-phase requests plus 74 token-phase requests. The full format runs allow a comparison with the complete original cohorts, rather than only selecting their format failures. The token phase selects exactly the original `output_truncated` records; incorrect but completed answers are not included. Overlap between phases is intentional: Qwen3-32B off and Gemma each have one original truncated task, tested once per budget.

The format phase retains the original context, output budget, timeout (1,200 seconds), Thinking setting, temperature (0), seed (42) and model digest. Only structured output changes. The token phase increases context and output budgets and sets timeout to 2,400 seconds per request. For Qwen3-32B off and Gemma it also enables schema output; their changes cannot be attributed to tokens alone. GPT-OSS retains `auto`, with effective Thinking not independently verified. Token-subset scores must be reported separately from whole-dataset scores; do not replace original answers with a mixture of conditions.

The 39 and 28 Thinking retries are split into chunks of at most ten tasks. There are **14 new run IDs in 11 batch jobs**: two format jobs, four Qwen3-8B Thinking chunks, three Qwen3-32B Thinking chunks, one four-model group for the other single-GPU retries, and one two-GPU Qwen3-235B job. Each job requests 12 hours; these bounds allow request timeouts plus loading, but unusual loading or scheduler termination can still interrupt a job. No automatic retries occur. Each job starts its own Ollama process and verifies at least 98% model residency in VRAM before benchmark inference. The larger Qwen3-235B context must pass this GPU-memory check; it will stop if it does not fit.

## Transfer from your Mac

Run in a **local Mac terminal**, with the FHGR connection available:

```bash
scp \
  /Volumes/fhgr/Code-Projekte/LLF-Bio-LLM/mercury_artifacts/archives/LLF-Bio-LLM-followup-20261116.tar.gz \
  /Volumes/fhgr/Code-Projekte/LLF-Bio-LLM/mercury_artifacts/archives/LLF-Bio-LLM-followup-20261116.tar.gz.sha256 \
  coolslars@mercury.fhgr.ch:/scratch/coolslars/
```

The small package contains only this new campaign directory, with no model weights or historical results. It relies on the existing project, Python environment, source files and original seven run directories on Mercury. It is not a complete-reset recovery package. If you already copied the directory directly, skip archive extraction and continue with validation. Do not extract over a started follow-up campaign.

## Prepare and submit on Mercury

```bash
cd /scratch/coolslars
# Verify the checksum and refuse to overwrite an existing follow-up campaign.
sha256sum -c LLF-Bio-LLM-followup-20261116.tar.gz.sha256 && \
test ! -e LLF-Bio-LLM-mercury/project/mercury_artifacts/campaigns/20261116-followup && \
  tar -xzf LLF-Bio-LLM-followup-20261116.tar.gz -C LLF-Bio-LLM-mercury/project

cd /scratch/coolslars/LLF-Bio-LLM-mercury/project
source .mercury-venv/bin/activate
export PYTHONDONTWRITEBYTECODE=1
python mercury_artifacts/campaigns/20261116-followup/run_campaign.py --validate-only

# Show the two schema-format jobs without submitting anything.
python mercury_artifacts/campaigns/20261116-followup/submit.py --phase format --dry-run
# Submit the two format jobs.
python mercury_artifacts/campaigns/20261116-followup/submit.py --phase format

# Show the nine token-follow-up jobs without submitting anything.
python mercury_artifacts/campaigns/20261116-followup/submit.py --phase tokens --dry-run
# Submit the nine token-follow-up jobs (including the two-GPU 235B job).
python mercury_artifacts/campaigns/20261116-followup/submit.py --phase tokens
```

You can submit both phases now or inspect format results first. Jobs are managed by Slurm and continue after Termius closes. Single-GPU jobs request 128 GB host RAM and eight CPUs; Qwen3-235B requests two A100 GPUs, 320 GB host RAM and 16 CPUs. Its job may wait until both GPUs are available. Source and baseline hashes and exact model digests must match; mismatches stop execution. A stopped backend or incompatible schema request does not trigger another model request automatically.

`submit.py` saves each Slurm job ID under `submissions/`. Running the same submission command again skips already-submitted groups. An interrupted or ambiguous submission retains a reservation and requires inspection of `squeue` and that reservation before any manual action. Existing run/status directories are never overwritten or automatically resumed. Do not delete them to force another sample.

## Progress and results

```bash
squeue -u "$USER" -o "%.18i %.9P %.28j %.2t %.10M %.10L %R"
cat mercury_artifacts/campaigns/20261116-followup/submissions/*.json
# Follow one job; substitute its actual job ID.
tail -f mercury_artifacts/campaigns/20261116-followup/logs/format-qwen32-JOBID.log
```

While a case runs, response records accumulate in its new `experiments/runs/mercury-20261116-*/responses.jsonl`. The summary is updated by the runner. The per-group `status/GROUP/state.json` lists completed cases and any group failure; detailed backend/preload/runner logs sit beside it. Request failures can be recorded even if the runner completes, so inspect the final summaries rather than only the Slurm job state.

A short progress listing:

```bash
python - <<'PY'
import json
from pathlib import Path
plan = json.loads(Path('mercury_artifacts/campaigns/20261116-followup/plan.json').read_text())
for c in plan['cases']:
    p = Path('experiments/runs') / c['run_id'] / 'responses.jsonl'
    n = len(p.read_text().splitlines()) if p.exists() else 0
    print(f"{n:3}/{c['expected_count']:3}  {c['run_id']}")
PY
```

## Save the results off the server

After jobs finish, on Mercury:

```bash
cd /scratch/coolslars/LLF-Bio-LLM-mercury
ARCHIVE="/scratch/coolslars/LLF-Bio-LLM-followup-results-$(date +%Y%m%d-%H%M%S).tar.gz"
tar -czf "$ARCHIVE" project/experiments/runs project/mercury_artifacts/campaigns/20261116-followup
sha256sum "$ARCHIVE" > "$ARCHIVE.sha256"
echo "$ARCHIVE"
```

Download that archive and its checksum to the local project's `mercury_artifacts/archives/` directory and share the filename for analysis. Slurm accounting is disabled on this server; preserve the campaign status journals, submission records and logs in the backup.

## Offline verification

All 144 existing project tests and eight follow-up tests passed locally (152 total). The follow-up checks verify unchanged source/baseline hashes, exact truncation coverage, exclusion of completed tasks from retry subsets, new command arguments, submission dry-run behavior, schema payloads for all seven task types, and continued strict rejection of Markdown fences. Shell syntax and campaign validation also passed. No GPU inference or `sbatch` submission was performed locally.

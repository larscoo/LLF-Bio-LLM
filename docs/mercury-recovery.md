# Mercury recovery

This preserves the complete original v2-package recovery procedure. That snapshot predates the newer named-Thinking and DeepSeek compatibility campaigns; restore their corresponding campaign packages separately when needed. See [current server operations](mercury.md) and preserve all result backups off the server.

## Restore Mercury after a complete reset

This guide restores the project on `mercury.fhgr.ch` under `/scratch/coolslars`.
Last updated: 8 November 2026. The [Mercury overview](legacy/mercury-layout-phase1.md)
contains the results collected so far and describes the saved archives.

**Prerequisites:** The server is operational, VPN and Termius login work, and
Python >= 3.10, `venv`, Slurm and NVIDIA drivers are available. The project package
does not install this infrastructure. Downloading the Ollama distribution also
requires `curl`, `tar` and `zstd`. Contact the FHGR administrators if required
system tools are missing.

### 1. Select local backups and upload them to Mercury

On the Mac, the project archives are stored here:

```text
/Volumes/fhgr/Code-Projekte/LLF-Bio-LLM/results/archives/
```

For the current snapshot, you need:

- `LLF-Bio-LLM-mercury-v2.tar.gz` and its matching `.sha256` file.
- To restore previous results, also upload `LLF-Bio-LLM-ergebnisse-reviewed-20261108.tar.gz` and its `.sha256` file.

In Termius, open an SSH session to `mercury.fhgr.ch` as `coolslars` and run:

```bash
mkdir -p /scratch/coolslars
```

In Termius SFTP, select the local archive folder on the left and `/scratch/coolslars`
on the right. Upload the required archives and checksums. This uses the credentials
saved in Termius; a separately configured SSH key on the Mac is not required.

### 2. Verify the package, extract it and create the Python environment

From here on, run every command **in the terminal on Mercury**. Stop and investigate
any error. The extraction commands below assume a fresh destination after a reset.
If the package directory already exists, back it up and rename it first to avoid
overwriting files.

```bash
cd /scratch/coolslars
sha256sum -c LLF-Bio-LLM-mercury-v2.tar.gz.sha256
tar -xzf LLF-Bio-LLM-mercury-v2.tar.gz
bash /scratch/coolslars/LLF-Bio-LLM-mercury/setup.sh
```

Setup verifies the package files, creates a new `.mercury-venv` without additional
pip packages, runs all tests and validates the 140 reference answers. All 144 tests
passed for package v2. Logs are stored under
`/scratch/coolslars/LLF-Bio-LLM-mercury/runtime/`.

```bash
cd /scratch/coolslars/LLF-Bio-LLM-mercury/project
source /scratch/coolslars/LLF-Bio-LLM-mercury/project/.mercury-venv/bin/activate
python --version
```

Create the Python environment on the server. Do not copy a macOS environment.

### 3. Restore existing results separately

The base package contains the local project snapshot from the time it was built.
The new Mercury results are in the separate results backup. Extract it into a
**new, separate directory** for inspection:

```bash
cd /scratch/coolslars
sha256sum -c LLF-Bio-LLM-ergebnisse-reviewed-20261108.tar.gz.sha256
mkdir /scratch/coolslars/restored-results-20261108
tar -xzf LLF-Bio-LLM-ergebnisse-reviewed-20261108.tar.gz \
  -C /scratch/coolslars/restored-results-20261108
```

Verify the file hashes in the extracted backup:

```bash
python - <<'PY'
import hashlib
import json
from pathlib import Path

root = Path('/scratch/coolslars/restored-results-20261108')
manifest = json.loads((root / 'BACKUP_MANIFEST.json').read_text())
for name, expected in manifest['files_sha256'].items():
    path = root / name
    if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise SystemExit('Backup verification failed: ' + name)
print('Backup files are complete and unchanged.')
PY
```

The restored runs are now under
`/scratch/coolslars/restored-results-20261108/project/experiments/runs/` and can be
analyzed directly there. When transferring them into the active project, copy
only missing run directories; do not blindly overwrite existing runs. Do not
automatically resubmit interrupted requests or recorded outcomes. Restoring files
does not guarantee that old runs are compatible with new model, backend or source
code versions; resume checks remain active.

### 4. Install Ollama without administrator privileges

The project package contains neither Ollama nor model weights. Install the
official Linux distribution manually in your own directory:

```bash
mkdir -p /scratch/coolslars/software/ollama /scratch/coolslars/logs
cd /scratch/coolslars/software/ollama
curl -fL --retry 3 \
  https://ollama.com/download/ollama-linux-amd64.tar.zst \
  -o ollama-linux-amd64.tar.zst
tar --zstd -xf ollama-linux-amd64.tar.zst
export PATH="/scratch/coolslars/software/ollama/bin:$PATH"
ollama --version
```

Before the server starts, a warning that no running Ollama instance is reachable
is expected. The download URL above serves the current version. Previous
experiments used **Ollama 0.40.15**. To restore that runtime exactly, keep a separate
copy of the original distribution or obtain the matching official version.
Document a newer version as a new experimental condition. Do not automatically
resume historical runs. Source: [official Linux installation guide](https://docs.ollama.com/linux).

### 5. Reserve a GPU through Slurm

Run model inference inside a GPU allocation. The following interactive session
reserves one A100, eight CPU cores and 64 GB of host RAM for four hours. Keep the
session open; use a separate batch job script for longer unattended runs.

```bash
srun --partition=students \
  --gres=gpu:a100:1 \
  --ntasks=1 --cpus-per-task=8 --mem=64G \
  --time=04:00:00 --pty bash
```

Once the new prompt appears, run the following **inside this GPU session**:

```bash
/usr/bin/nvidia-smi
export PATH="/scratch/coolslars/software/ollama/bin:$PATH"
export OLLAMA_MODELS="/scratch/coolslars/models/ollama"
export OLLAMA_HOST="127.0.0.1:11435"
export OLLAMA_NO_CLOUD=1
mkdir -p "$OLLAMA_MODELS" /scratch/coolslars/logs
cd /scratch/coolslars/LLF-Bio-LLM-mercury/project
source /scratch/coolslars/LLF-Bio-LLM-mercury/project/.mercury-venv/bin/activate
```

`nvidia-smi` should show an A100. Keep the GPU selection set by Slurm; do not
replace `CUDA_VISIBLE_DEVICES` with a manually chosen device number.

### 6. Start Ollama inside the same GPU session

```bash
ollama serve > /scratch/coolslars/logs/ollama.log 2>&1 &
OLLAMA_PID=$!
sleep 3
kill -0 "$OLLAMA_PID"
curl -fsS http://127.0.0.1:11435/api/version
```

Expect a JSON response containing the version. If the check fails, inspect the
log before starting any model run:

```bash
tail -n 60 /scratch/coolslars/logs/ollama.log
```

An occupied port may indicate another server process. Do not stop another user's
process or inadvertently use their server. This workflow starts Ollama as a user
process inside the GPU job; neither `sudo` nor a system-wide startup service is required.

### 7. Load the model and run the first test

Use the same seven-task test without Thinking as a quick starting point:

```bash
ollama pull qwen3:8b
ollama list
ollama --version > /scratch/coolslars/logs/ollama-version.txt

python -m llm_experiments.check_backend \
  --backend ollama \
  --endpoint http://127.0.0.1:11435 \
  --model qwen3:8b --thinking false
```

Start the run only after a successful backend check:

```bash
python -m llm_experiments.run \
  --backend ollama \
  --endpoint http://127.0.0.1:11435 \
  --model qwen3:8b \
  --selection smoke --selection-seed 42 \
  --thinking false \
  --temperature 0 --seed 42 \
  --context-size 8192 --max-tokens 2048 --timeout 300

ollama ps
```

The runner prints the new directory under `experiments/runs/`. It does not print
progress updates while individual tasks are running. After the run, `ollama ps`
should show `100% GPU`. A response can be formally valid and still be scientifically
incorrect. Raw responses and automatic final-answer evaluations are retained in
the run directory.

To use Qwen3-32B after the 8B run finishes:

```bash
ollama stop qwen3:8b
ollama pull qwen3:32b
```

Define the models, Thinking settings and budgets before another experiment.
The previous Thinking smoke tests used a context size of 32,768 and an output
limit of 16,384 tokens. Even an output limit of 32,768 failed to produce a final
answer for one 32B transcription task. A larger budget therefore does not
guarantee completion. The transport timeout and remaining Slurm allocation must
also accommodate the expected generation time.

### 8. Review results offline and back them up off the server

Review completed runs only; inspect active or interrupted requests first.
The offline review does not call any models:

```bash
cd /scratch/coolslars/LLF-Bio-LLM-mercury/project
python -m llm_experiments.review_ollama --runs-root experiments/runs
```

Separate reports are stored under `technical_reviews/ollama_truncation_v1/` in
each run. Original artifacts at the root of each run remain unchanged.
`done_reason: length` is classified as `output_truncated`; timeouts remain request failures.

Once all your jobs have finished writing their results, create a new backup:

```bash
cd /scratch/coolslars/LLF-Bio-LLM-mercury
python3 backup.py \
  "/scratch/coolslars/LLF-Bio-LLM-ergebnisse-$(date +%Y%m%d-%H%M%S).tar.gz"
```

Use Termius SFTP to download the new results archive to `results/archives/`
on the Mac. It contains results under `project/experiments/`, setup/review logs
and file hashes. If needed, separately back up other result locations selected
with `--runs-dir`, Ollama server logs under `/scratch/coolslars/logs/`, the Ollama
distribution and model weights. **A backup kept only on Mercury is also lost
during a complete reset.**

### 9. Stop the server process and release the GPU

Once all model requests have finished, run this in the same GPU session:

```bash
kill "$OLLAMA_PID"
exit
```

`exit` closes the shell started by `srun` and releases the GPU allocation.
Check the remaining job time beforehand from a session using
`squeue -u "$USER" -o "%.18i %.9P %.10M %.10L %.20j"`.

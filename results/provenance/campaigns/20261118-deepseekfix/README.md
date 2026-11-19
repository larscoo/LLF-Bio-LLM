# DeepSeek preflight compatibility fix — 18 November 2026

## Diagnosis

Original Slurm job 1644 failed during metadata preflight on Ollama 0.40.15, before any benchmark inference (`inference_performed: false`). The downloaded model is `deepseek-r1:70b`, GGUF Q4_K_M, family `llama`, digest `d37b54d01a76512a5adbaa9da4ee1c00833bf2dfefb0d4cc54351ba529e0f4da`. The local boolean-control resolver permitted legacy Qwen3 metadata but rejected DeepSeek without an advertised `thinking.values` list. This is a runner compatibility limitation, not evidence of a GPU-memory or model failure.

[Ollama documents `think: true` for DeepSeek-R1](https://docs.ollama.com/capabilities/thinking). The new isolated resolver permits that explicit value only for this exact model ID/digest, Llama family, advertised Thinking capability and successful metadata discovery. An explicit `thinking.values` list remains authoritative: the exception never overrides a refusal advertised there. Unsupported named levels, `false` and different models are not enabled through this exception. The control basis is recorded as documented legacy support, not independent verification of internal reasoning behavior. The actual new smoke requests will establish API acceptance on Mercury.

## Scope and isolation

This folder contains a private `runner_source/` copy of the project inference modules, evaluator, reference solvers, dataset helpers and `pilot_v3`. Only its Ollama resolver has the DeepSeek compatibility change. Main-project inference code and the original `20261118` campaign remain untouched by this package. Original failure logs and submission reservations are preserved.

The new campaign uses distinct `mercury-20261118-deepseekfix-*` run IDs and saves responses in the normal main-project `experiments/runs/` folder. Its own metadata, preloads, status, submission records and logs remain under this directory. The frozen source files and the main dataset are hash-checked. This prevents changing the source identities of already-completed GPT-OSS/Qwen smoke tests or breaking their queued full jobs.

The retry keeps the planned experimental settings: seven original smoke questions, then all 140 questions in fourteen disjoint ten-task blocks; Thinking `true`, JSON Schema, context 40,960, output limit 32,768, timeout 2,400 s, temperature 0 and seed 42. One A100 80 GB, 128 GB host RAM, eight CPUs and 12 h per allocation. Model residency is checked before inference; no CPU fallback, automatic parameter change or sampling retry is performed. Full-array concurrency is one block at a time. The original attempt made no benchmark requests; the new smoke is the first intended set of seven DeepSeek samples. No result directories or original reservations need to be deleted.

## Upload from the Mac

```bash
cd /Volumes/fhgr/Code-Projekte/LLF-Bio-LLM/mercury_artifacts/archives
scp LLF-Bio-LLM-deepseekfix-20261118.tar.gz \
    LLF-Bio-LLM-deepseekfix-20261118.tar.gz.sha256 \
    coolslars@mercury.fhgr.ch:/scratch/coolslars/
```

## On Mercury: unpack and submit the new smoke

No installer or main-project source edit is needed:

```bash
cd /scratch/coolslars
sha256sum -c LLF-Bio-LLM-deepseekfix-20261118.tar.gz.sha256 && \
  test ! -e LLF-Bio-LLM-mercury/project/mercury_artifacts/campaigns/20261118-deepseekfix && \
  tar -xzf LLF-Bio-LLM-deepseekfix-20261118.tar.gz -C LLF-Bio-LLM-mercury/project

cd /scratch/coolslars/LLF-Bio-LLM-mercury/project
source .mercury-venv/bin/activate
export PYTHONDONTWRITEBYTECODE=1
python mercury_artifacts/campaigns/20261118-deepseekfix/run_campaign.py --validate-only && \
  python mercury_artifacts/campaigns/20261118-deepseekfix/submit.py --phase smoke
```

If validation fails, stop and share the output. Do not rerun `install.py` from the original campaign and do not resubmit its failed DeepSeek condition.

Progress:

```bash
squeue -u "$USER"
python mercury_artifacts/campaigns/20261118-deepseekfix/status.py
```

## Full DeepSeek run, after the new smoke finishes

```bash
python mercury_artifacts/campaigns/20261118-deepseekfix/submit.py --phase full
```

The gate requires seven completed schema-valid outputs, no request failures or truncations, and consistent explicit Thinking control/model identity. Scientific mistakes do not block the full test. Inspect the smoke output first. The full job is one array with 14 tasks and `%1` concurrency. Termius can be closed after submission.

## Other models use the original campaign

The original unqualified `--phase full` tries all four conditions, including the failed old DeepSeek smoke, so it still stops there. Submit the other three conditions separately when their own smoke tests are ready:

```bash
python mercury_artifacts/campaigns/20261118/submit.py --phase full --condition gptoss120-medium
python mercury_artifacts/campaigns/20261118/submit.py --phase full --condition qwen38-off
python mercury_artifacts/campaigns/20261118/submit.py --phase full --condition qwen38-medium
```

Each command runs its existing technical gate and skips a previously successful submission. All records from the original campaign remain available through its original `status.py`. DeepSeek's corrected results are shown by the new `20261118-deepseekfix/status.py`.

## Backup and provenance

```bash
python mercury_artifacts/campaigns/20261118-deepseekfix/backup.py
```

This creates a timestamped archive under `/scratch/coolslars/`, containing the corrected DeepSeek runs, this campaign and its full private source snapshot. Download it alongside the original campaign's backup to analyze all model families together. Both backups include the necessary status and logs; the old failed job remains historical evidence.

Six new offline tests and the five existing named-Thinking tests pass: the pinned legacy exception, rejection of wrong identities/capabilities/discovery failures, priority of explicit advertised values, exact plan/task coverage, preserved truncation semantics through the real adapter, and successful passage from the corrected seven-question smoke to the full-run gate. Shell syntax, private source hashes, original dataset hashes and submission dry-run were checked. No server connection, actual GPU inference or Slurm submission was performed by Codex.

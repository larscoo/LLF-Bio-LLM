# Mercury campaign — 18 November 2026

Prepared for manual execution by Lars. Codex has not connected to Mercury, downloaded weights, submitted Slurm jobs or performed model inference for this campaign.

## Scope and common settings

| Condition ID | Ollama model | Requested Thinking | Smoke | Full dataset |
| --- | --- | --- | ---: | ---: |
| `gptoss120-medium` | `gpt-oss:120b` | Explicit `medium` | 7 | 140 |
| `qwen38-off` | `qwen3.8:27b` | Explicit `false` | 7 | 140 |
| `qwen38-medium` | `qwen3.8:27b` | Explicit `medium` | 7 | 140 |
| `deepseek70-on` | `deepseek-r1:70b` | Explicit `true` | 7 | 140 |

Total: **588 new requests** if every phase is executed: 28 smoke requests and 560 full-dataset requests. GPT-OSS also gets a fresh smoke test because explicit Thinking control, JSON Schema and budgets differ from the historical pilot. All four conditions use the same seven smoke questions and all 140 `pilot_v3` questions, the existing system prompt, JSON-Schema-constrained final output, temperature 0, seed 42, context 40,960, output limit 32,768 and request timeout 2,400 seconds. Historical scores remain unchanged.

GPT-OSS and Qwen3.8 use named levels; `medium` is a model-specific control, not an equal reasoning budget across families. DeepSeek-R1-70B is the distilled Llama-based R1 model, not the full 671B model. Library references: [GPT-OSS-120B](https://ollama.com/library/gpt-oss:120b), [Qwen3.8-27B](https://ollama.com/library/qwen3.8:27b), [DeepSeek-R1-70B](https://ollama.com/library/deepseek-r1:70b), [Ollama Thinking controls](https://docs.ollama.com/capabilities/thinking).

One A100 80 GB is requested per job, with 128 GB host RAM, eight CPUs and 12 hours. Full GPU residency (at least 98% of reported loaded model memory) is checked after a load-only request and before benchmark inference. Published model-file sizes suggest these candidates can fit, but the actual high-context GPU check decides; there is no automatic CPU fallback or resource escalation. No Ollama upgrade is performed automatically.

## What is in the upload package

The archive contains only `mercury_artifacts/campaigns/20261118/`: plan, scripts, offline tests and four updated Python modules in `patch/`. It relies on the existing project, dataset, `.mercury-venv`, Ollama installation and model cache at the established Mercury paths. It is not a full-reset recovery archive.

`install.py` installs the explicit named-Thinking extension into `ollama.py`, `run.py`, `check_backend.py` and `backends.py`. It checks the entire recorded source/dataset manifest before writing and backs up the exact original four modules in `source_backup/`. Unexpected server edits stop installation; it does not overwrite an unknown version. Installing again accepts already-installed matching modules. The extension supports `false`, `true`, `auto`, `low`, `medium`, `high`, `xhigh`; named levels require an exact string advertised by `/api/show`. Unsupported names fail before inference, instead of letting the server silently select a default. LM Studio adapters reject named levels explicitly.

Old campaign source-pinning checks will detect the intentional runner changes after installation. Keep old results; do not rerun or resume old campaigns under the new sources. The new campaign checks its own source hashes and records all parameters in new immutable run directories.

## 1. Upload from your Mac

In a **local Mac terminal**:

```bash
cd /Volumes/fhgr/Code-Projekte/LLF-Bio-LLM/mercury_artifacts/archives
scp LLF-Bio-LLM-campaign-20261118.tar.gz \
    LLF-Bio-LLM-campaign-20261118.tar.gz.sha256 \
    coolslars@mercury.fhgr.ch:/scratch/coolslars/
```

## 2. Install and validate on Mercury

In **Termius on Mercury**:

```bash
cd /scratch/coolslars
sha256sum -c LLF-Bio-LLM-campaign-20261118.tar.gz.sha256 && \
  test ! -e LLF-Bio-LLM-mercury/project/mercury_artifacts/campaigns/20261118 && \
  tar -xzf LLF-Bio-LLM-campaign-20261118.tar.gz -C LLF-Bio-LLM-mercury/project

cd /scratch/coolslars/LLF-Bio-LLM-mercury/project
source .mercury-venv/bin/activate
export PYTHONDONTWRITEBYTECODE=1
python mercury_artifacts/campaigns/20261118/install.py && \
  python mercury_artifacts/campaigns/20261118/run_campaign.py --validate-only
```

If installation or validation fails, stop and share the exact output. Do not bypass hash checks. This campaign does not require historical response directories to be present; its dataset and current source files must match.

## 3. Submit the four seven-question smoke tests

```bash
python mercury_artifacts/campaigns/20261118/submit.py --phase smoke --dry-run
python mercury_artifacts/campaigns/20261118/submit.py --phase smoke
squeue -u "$USER" -o "%.18i %.9P %.28j %.2t %.10M %.10L %R"
```

Each smoke job owns an isolated loopback Ollama server, pulls a model only if the exact tag is absent, performs a metadata/Thinking preflight and GPU preload, then makes seven benchmark requests. The existing GPT-OSS digest is pinned. For the two new models the smoke test records the installed digest; full jobs must reuse it and the same Ollama version. No shared Ollama instance is stopped. Jobs keep running after Termius closes.

Unsupported Thinking controls, incompatible schema requests or insufficient VRAM are recorded as failures with no automatic retry or setting change. If a new tag cannot be loaded by the installed Ollama version, share its logs before considering an upgrade. `supported_api_control` means the exact value was advertised and submitted, not an independent proof of the model's internal reasoning. Contradictory Thinking output is checked separately.

## 4. Inspect smoke results, then submit the full runs

```bash
python mercury_artifacts/campaigns/20261118/status.py
```

Share this output and any failures before proceeding. Full submission requires the selected smoke test(s) to have seven completed, schema-valid responses, zero transport failures and zero truncations, explicit supported Thinking control, consistent model identity and matching parameters. **Incorrect scientific answers do not block submission.** A test does not have to achieve a high accuracy to enter the full benchmark.

After the technical results have been inspected, submit all four complete runs:

```bash
python mercury_artifacts/campaigns/20261118/submit.py --phase full --dry-run
python mercury_artifacts/campaigns/20261118/submit.py --phase full
```

Alternatively submit a single ready condition, for example:

```bash
python mercury_artifacts/campaigns/20261118/submit.py \
  --phase full --condition gptoss120-medium
```

Each full condition is a Slurm array `0-13%1`: fourteen disjoint ten-question chunks, one active array task at a time **per condition**. There can be up to four eligible tasks across the four arrays; Slurm decides what fits on the two GPUs. Request timeout alone bounds a ten-question block at 6 h 40 min, leaving time within the 12-hour allocation for startup/loading; unusually long downloads or loading can still interrupt a job. The 56 chunk directories together are four full 140-question conditions, not 56 independent full runs.

This is a uniform source, prompt, parameter and model-digest comparison. Reloading between blocks is logged separately. Fresh run IDs and persistent submission reservations prevent silent duplicates. Repeating a successful submission command skips already-submitted jobs. Ambiguous submissions require inspection of `squeue` and `submissions/*.json`; do not delete reservations or existing result directories to force a retry. Full tasks also check the smoke gate at execution time.

## Progress, logs and technical completion

```bash
python mercury_artifacts/campaigns/20261118/status.py
cat mercury_artifacts/campaigns/20261118/submissions/*.json
# Follow the Qwen medium smoke log once its job starts.
tail -f mercury_artifacts/campaigns/20261118/logs/smoke-qwen38-medium-*.log
```

Use `ls mercury_artifacts/campaigns/20261118/logs/` to find actual log names; Slurm's `%a` placeholder for a non-array job can differ by installation. Full-array logs use `full-CONDITION-ARRAYID_TASKID.log`. State journals, API metadata, preload placement and runner logs are under `status/GROUP/`. Original answers, explanations and raw API output are in `experiments/runs/mercury-20261118-*/responses.jsonl`. Check these summaries for request failures even if a journal says `finished`; runner completion means outcomes were recorded, not necessarily that all answers succeeded. Full-dataset accuracy must use all 140 selected tasks as the denominator, including failures and missing tasks.

## Download the results

After the desired jobs finish, on Mercury:

```bash
python mercury_artifacts/campaigns/20261118/backup.py
```

It prints a timestamped archive path under `/scratch/coolslars/` and creates a companion checksum with a relative filename. The backup contains this campaign, its exact recorded source/dataset inputs and only its new run directories. Copy the printed archive name and its `.sha256` file to the local project's `mercury_artifacts/archives/` directory using `scp`, then check `shasum -a 256 -c NAME.tar.gz.sha256` on the Mac. Preserve logs and journals: Slurm accounting was disabled in earlier sessions.

## Interpretation

The larger budget and schema setting differ from the historical 6,144-token Qwen Thinking runs. Report them as a new condition; do not silently combine successes across attempts. Named `medium` is not a cross-model normalized reasoning budget. One seed and seven-question pilots do not establish a robust ranking, and explanation quality remains unassessed.

## Local verification

All 149 project tests (144 existing plus five named-Thinking tests) and 11 campaign tests passed locally: **160 checks**. Tests cover exact advertised string/Boolean controls, no cross-backend fallback, stored request payloads, complete disjoint task coverage, technical gating independent of scientific accuracy, truncation rejection, duplicate and ambiguous submission guards, and hash-guarded installation with source backups. Shell syntax, source-manifest validation and smoke submission dry-run also passed. No actual GPU inference or Slurm submission was performed.

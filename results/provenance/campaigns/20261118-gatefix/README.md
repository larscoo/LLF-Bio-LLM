# Explicit acknowledgement of smoke token-limit stops

Prepared on 18 November 2026 after reviewing the Qwen3.8 medium smoke summary. It records seven requests: five correct answers, one incorrect transcription and one alignment length stop. The original strict gate blocks full submission because it requires zero smoke truncations. The model completed the other six requests with valid schema output and has no transport failures.

For a benchmark at a fixed budget, a documented token-limit stop is a measurable outcome, not necessarily a reason to prevent collecting all 140 tasks. This patch introduces an explicit `--allow-smoke-truncation` option for the **full** phase. It does not increase token budgets, regenerate smoke answers, repair outputs or change scientific scoring. The default remains strict. Acknowledged truncations remain unscored and count as failures in overall success.

## What remains checked

The smoke must still have all seven unique planned task records and a finished journal. Request failures, ordinary malformed outputs, inconsistent status/stop reasons, changed configurations, sources, model identity, Thinking controls, contradictory Thinking output and summary mismatches still block submission. The exception accepts only `output_truncated` records with `request_completed=true`, `api_response.done=true`, `done_reason=length` and no scientific score.

Acknowledgement is recorded before `sbatch` in `submissions/full-CONDITION.json`, including the smoke-response SHA-256. Every full array task rechecks the same gate, reads that recorded policy and rejects changed smoke evidence. Existing submissions without the new flag retain their strict policy. Duplicate-submission guards remain active.

## Package and installation

Only `run_campaign.py` and `submit.py` in `20261118/` and `20261118-deepseekfix/` are updated. The installer checks the exact previous/updated script hashes, saves previous scripts under this folder's `original_scripts/`, and atomically replaces each file. The main inference modules, private DeepSeek model resolver, frozen source manifests, data, prompts, budgets, run IDs, existing status and result records are unchanged. Running jobs keep their already-loaded code; queued jobs without an acknowledgement retain the same strict gate behavior.

On your Mac:

```bash
cd /Volumes/fhgr/Code-Projekte/LLF-Bio-LLM/mercury_artifacts/archives
scp LLF-Bio-LLM-gatefix-20261118.tar.gz \
    LLF-Bio-LLM-gatefix-20261118.tar.gz.sha256 \
    coolslars@mercury.fhgr.ch:/scratch/coolslars/
```

On Mercury:

```bash
cd /scratch/coolslars
sha256sum -c LLF-Bio-LLM-gatefix-20261118.tar.gz.sha256 && \
  test ! -e LLF-Bio-LLM-mercury/project/mercury_artifacts/campaigns/20261118-gatefix && \
  tar -xzf LLF-Bio-LLM-gatefix-20261118.tar.gz -C LLF-Bio-LLM-mercury/project

cd /scratch/coolslars/LLF-Bio-LLM-mercury/project
source .mercury-venv/bin/activate
export PYTHONDONTWRITEBYTECODE=1
python mercury_artifacts/campaigns/20261118-gatefix/install.py
```

Stop and share any installation error; do not bypass hash checks or delete existing records. No job is submitted by installation.

## Submit Qwen3.8 medium at the original budget

```bash
python mercury_artifacts/campaigns/20261118/submit.py \
  --phase full --condition qwen38-medium --allow-smoke-truncation --dry-run

python mercury_artifacts/campaigns/20261118/submit.py \
  --phase full --condition qwen38-medium --allow-smoke-truncation
```

This submits the existing fourteen-block Qwen full array, keeping 32,768 output tokens, 40,960 context, medium Thinking and JSON Schema. Future length stops remain visible in the output and denominator. The seven-question baseline remains five correct out of seven, not five out of six.

The same optional flag exists in the isolated DeepSeek submitter if its completed smoke later shows **only documented length stops**; inspect its actual outputs before using it. It does not waive incomplete/missing jobs. Do not use the original unqualified full-submission command: it includes the failed old DeepSeek condition; use condition-specific commands and the corrected DeepSeek campaign.

## Queue state in the supplied evidence

- DeepSeek job 1645 is allocated and marked `running`. That journal state alone does not identify whether it is preloading or generating the first answer.
- Full array task `1646_0` is running. Its remaining tasks report `JobArrayTaskLimit`, the intended one-active-task-per-array limit.
- Array 1648 is pending for `Resources`: it is waiting for the requested allocation, not reporting a benchmark failure.

Continue monitoring with the original and isolated DeepSeek `status.py` scripts and `squeue`. No current job needs to be stopped or resubmitted for this patch.

Eight focused offline tests cover strict-default behavior, genuine length-stop opt-in, rejection of other errors, acceptance of scientifically wrong complete answers, execution-time persistence and evidence hashes, backwards-compatible default policy, saved acknowledgement before submission full-phase-only scope, and an end-to-end gate check that counts an acknowledged truncation without scoring it. No server access, real model inference or Slurm submission was performed by Codex.

## Verified Mercury deployment

On 18 November 2026, after interactive SSH authentication by the user, Codex uploaded and checksum-verified this patch, installed it on Mercury and submitted Qwen3.8 medium for all 140 tasks with the explicit truncation acknowledgement. Slurm job **1653** was verified in the queue as pending, with fourteen array tasks and one-at-a-time concurrency. See [submission verification](mercury-submission-1653.json). No existing jobs were stopped. This verifies submission, not benchmark completion.

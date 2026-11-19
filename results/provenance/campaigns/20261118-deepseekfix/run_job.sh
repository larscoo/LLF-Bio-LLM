#!/usr/bin/env bash
set -euo pipefail
PROJECT=/scratch/coolslars/LLF-Bio-LLM-mercury/project
cd "$PROJECT"
export PYTHONDONTWRITEBYTECODE=1
CAMPAIGN="$PROJECT/mercury_artifacts/campaigns/20261118-deepseekfix"
GROUP="$1"
if [[ "$GROUP" == full-* ]]; then
  GROUP="$GROUP-$(printf '%02d' "${SLURM_ARRAY_TASK_ID:?Array task ID required}")"
else
  GROUP="$GROUP-00"
fi
exec "$PROJECT/.mercury-venv/bin/python" "$CAMPAIGN/run_campaign.py" "$GROUP"

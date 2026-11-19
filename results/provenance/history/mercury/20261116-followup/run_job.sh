#!/usr/bin/env bash
set -euo pipefail
PROJECT=/scratch/coolslars/LLF-Bio-LLM-mercury/project
cd "$PROJECT"
export PYTHONDONTWRITEBYTECODE=1
exec "$PROJECT/.mercury-venv/bin/python" "$PROJECT/mercury_artifacts/campaigns/20261116-followup/run_campaign.py" "$1"

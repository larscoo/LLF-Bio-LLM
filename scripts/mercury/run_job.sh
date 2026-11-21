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

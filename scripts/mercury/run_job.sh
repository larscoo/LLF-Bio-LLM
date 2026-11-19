#!/usr/bin/env bash
set -euo pipefail
LLF_SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
LLF_PROJECT_ROOT="$(cd -- "$LLF_SCRIPT_DIR/../.." && pwd)"
export PYTHONDONTWRITEBYTECODE=1
cd "$LLF_PROJECT_ROOT"
exec "$LLF_PROJECT_ROOT/.mercury-venv/bin/python" "$LLF_SCRIPT_DIR/run_job.py" \
  "$1" "$2" "$3" "${SLURM_ARRAY_TASK_ID:-0}"

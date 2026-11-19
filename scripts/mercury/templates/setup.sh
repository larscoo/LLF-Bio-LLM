#!/usr/bin/env bash
set -euo pipefail
PACKAGE_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_BIN="${LLF_PYTHON:-python3}"
cd "$PACKAGE_ROOT"

"$PYTHON_BIN" - <<'PY'
import hashlib
from pathlib import Path
import sys
if sys.version_info < (3, 10):
    raise SystemExit('Python 3.10 oder neuer wird benötigt.')
for line in Path('SHA256SUMS').read_text().splitlines():
    expected, name = line.split('  ', 1)
    path = Path(name)
    if path.is_absolute() or '..' in path.parts:
        raise SystemExit('Ungültiger Paketpfad: ' + name)
    if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise SystemExit('Paketprüfung fehlgeschlagen: ' + name)
print('Paketdateien: SHA-256-Prüfung bestanden.', flush=True)
PY

if [[ "${1:-}" == "--verify-only" ]]; then
    exit 0
fi
if [[ $# -ne 0 ]]; then
    echo 'Aufruf: bash setup.sh [--verify-only]' >&2
    exit 2
fi

ENV_DIR="$PACKAGE_ROOT/project/.mercury-venv"
if [[ ! -x "$ENV_DIR/bin/python" ]]; then
    "$PYTHON_BIN" -m venv --without-pip "$ENV_DIR"
fi
mkdir -p "$PACKAGE_ROOT/runtime"
cd "$PACKAGE_ROOT/project"
export PYTHONDONTWRITEBYTECODE=1
"$ENV_DIR/bin/python" --version
"$ENV_DIR/bin/python" -m unittest discover -s tests -v 2>&1 | tee "$PACKAGE_ROOT/runtime/tests.log"
"$ENV_DIR/bin/python" -m dataset_pipeline.validate --report "$PACKAGE_ROOT/runtime/dataset-validation.json"
printf '\nSetup erfolgreich. Umgebung aktivieren:\nsource "%s/bin/activate"\n' "$ENV_DIR"
printf 'Projektverzeichnis:\ncd "%s/project"\n' "$PACKAGE_ROOT"
printf '\nOllama und Modellgewichte werden durch dieses Setup noch nicht installiert.\n'

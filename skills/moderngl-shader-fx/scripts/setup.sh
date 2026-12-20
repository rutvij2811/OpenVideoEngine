#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(dirname "$SCRIPT_DIR")"
EX_DIR="${SKILL_DIR}/examples"
OUT_DIR="${SKILL_DIR}/out"
mkdir -p "$OUT_DIR"

if [[ -n "${VE_TOOLS_ROOT:-}" ]]; then
  export UV_CACHE_DIR="${VE_TOOLS_ROOT}/cache/uv"
  export UV_PYTHON_INSTALL_DIR="${VE_TOOLS_ROOT}/python"
  export PIP_CACHE_DIR="${VE_TOOLS_ROOT}/cache/pip"
fi
VENV="${EX_DIR}/.venv"
if command -v uv >/dev/null; then
  uv venv "$VENV" --python 3.12
  uv pip install --python "${VENV}/bin/python" moderngl==5.13.0 glcontext==3.3.0 numpy==2.5.5 pillow==13.0.0
else
  python3 -m venv "$VENV"
  "${VENV}/bin/pip" install moderngl==5.13.0 glcontext==3.3.0 numpy==2.5.5 pillow==13.0.0
fi
echo "Installed isolated Python environment (3.12)!"

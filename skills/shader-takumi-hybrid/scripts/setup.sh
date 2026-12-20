#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(dirname "$SCRIPT_DIR")"
EX_DIR="${SKILL_DIR}/examples"
OUT_DIR="${SKILL_DIR}/out"
mkdir -p "$OUT_DIR"

if [[ -n "${VE_TOOLS_ROOT:-}" ]]; then
  export npm_config_cache="${VE_TOOLS_ROOT}/cache/npm"
  export UV_CACHE_DIR="${VE_TOOLS_ROOT}/cache/uv"
  export PIP_CACHE_DIR="${VE_TOOLS_ROOT}/cache/pip"
fi
npm --prefix "$EX_DIR" install --no-audit --no-fund
if command -v uv >/dev/null; then
  uv venv "${EX_DIR}/.venv" --python 3.12
  uv pip install --python "${EX_DIR}/.venv/bin/python" moderngl==5.13.0 glcontext==3.3.0 numpy==2.5.5
else
  python3 -m venv "${EX_DIR}/.venv"
  "${EX_DIR}/.venv/bin/pip" install moderngl==5.13.0 glcontext==3.3.0 numpy==2.5.5
fi
echo "Setup complete for shader-takumi-hybrid!"

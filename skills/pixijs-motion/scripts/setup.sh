#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(dirname "$SCRIPT_DIR")"
EX_DIR="${SKILL_DIR}/examples"
OUT_DIR="${SKILL_DIR}/out"
mkdir -p "$OUT_DIR"

if [[ -n "${VE_TOOLS_ROOT:-}" ]]; then
  export npm_config_cache="${VE_TOOLS_ROOT}/cache/npm"
  export PLAYWRIGHT_BROWSERS_PATH="${VE_TOOLS_ROOT}/playwright"
fi
command -v node >/dev/null || { echo "Node.js 20+ is required" >&2; exit 1; }
command -v ffmpeg >/dev/null || { echo "FFmpeg is required on PATH" >&2; exit 1; }
npm --prefix "$EX_DIR" install --no-audit --no-fund
echo "Installed npm dependencies cleanly!"

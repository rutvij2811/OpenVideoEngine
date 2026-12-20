#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(dirname "$SCRIPT_DIR")"
EX_DIR="${SKILL_DIR}/examples"
OUT_DIR="${SKILL_DIR}/out"
mkdir -p "$OUT_DIR"

command -v blender >/dev/null && { echo "Blender already installed: $(command -v blender)"; exit 0; }
echo "Install Blender 4.2+/5.x from https://www.blender.org/download/ and ensure 'blender' is on PATH (or set BLENDER_BIN)." >&2
exit 1

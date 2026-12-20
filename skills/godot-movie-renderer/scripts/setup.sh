#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(dirname "$SCRIPT_DIR")"
EX_DIR="${SKILL_DIR}/examples"
OUT_DIR="${SKILL_DIR}/out"
mkdir -p "$OUT_DIR"

command -v godot >/dev/null && { echo "Godot already installed: $(command -v godot)"; exit 0; }
echo "Install Godot 4.x from https://godotengine.org/download and ensure 'godot' is on PATH (or set GODOT_BIN)." >&2
exit 1

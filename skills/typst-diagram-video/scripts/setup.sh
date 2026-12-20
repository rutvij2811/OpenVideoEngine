#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(dirname "$SCRIPT_DIR")"
EX_DIR="${SKILL_DIR}/examples"
OUT_DIR="${SKILL_DIR}/out"
mkdir -p "$OUT_DIR"

command -v typst >/dev/null && { echo "Typst already installed: $(command -v typst)"; exit 0; }
echo "Install Typst 0.15+: https://github.com/typst/typst/releases or 'brew install typst' / 'cargo install typst-cli'" >&2
exit 1

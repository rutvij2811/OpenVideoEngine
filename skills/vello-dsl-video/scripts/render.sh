#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(dirname "$SCRIPT_DIR")"
EX_DIR="${SKILL_DIR}/examples"
OUT_DIR="${SKILL_DIR}/out"
mkdir -p "$OUT_DIR"

SCENE="${1:-${EX_DIR}/scene.json}"
OUT="${2:-${OUT_DIR}/vello-dsl-video.mp4}"
AUDIO="${3:-${OUT_DIR}/audio.wav}"
if [[ ! -f "$AUDIO" ]]; then
  python3 "${SCRIPT_DIR}/gen_audio.py" "$AUDIO"
fi
TARGET_DIR="${CARGO_TARGET_DIR:-${VE_TOOLS_ROOT:+${VE_TOOLS_ROOT}/cargo-target}}"
TARGET_DIR="${TARGET_DIR:-${EX_DIR}/target}"
EXE="${TARGET_DIR}/release/vello-dsl"
[[ -x "$EXE" ]] || bash "${SCRIPT_DIR}/setup.sh"
"$EXE" --scene "$SCENE" --out "$OUT" --audio "$AUDIO"
echo "Rendered -> $OUT"

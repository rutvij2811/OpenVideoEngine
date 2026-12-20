#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(dirname "$SCRIPT_DIR")"
EX_DIR="${SKILL_DIR}/examples"
OUT_DIR="${SKILL_DIR}/out"
mkdir -p "$OUT_DIR"

OUT="${1:-${OUT_DIR}/godot-movie-renderer.mp4}"
AUDIO="${2:-${OUT_DIR}/audio.wav}"
if [[ ! -f "$AUDIO" ]]; then
  python3 "${SCRIPT_DIR}/gen_audio.py" "$AUDIO"
fi
export VE_OUT_MP4="$OUT"
export VE_AUDIO_WAV="$AUDIO"

export GODOT_BIN="${GODOT_BIN:-$(command -v godot)}"
python3 "${EX_DIR}/render.py"
echo "Rendered -> $OUT"

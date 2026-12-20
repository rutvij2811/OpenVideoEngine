#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$(dirname "$SCRIPT_DIR")"
EX_DIR="${SKILL_DIR}/examples"
OUT_DIR="${SKILL_DIR}/out"
mkdir -p "$OUT_DIR"

if [[ -n "${VE_TOOLS_ROOT:-}" ]]; then
  export CARGO_HOME="${VE_TOOLS_ROOT}/cargo"
  export CARGO_TARGET_DIR="${VE_TOOLS_ROOT}/cargo-target"
  mkdir -p "$CARGO_HOME" "$CARGO_TARGET_DIR"
fi
command -v cargo >/dev/null || { echo "Rust/Cargo is required (https://rustup.rs)" >&2; exit 1; }
command -v ffmpeg >/dev/null || { echo "FFmpeg is required on PATH" >&2; exit 1; }
cargo build --release --manifest-path "${EX_DIR}/Cargo.toml"
echo "Built vello-canary release binary!"

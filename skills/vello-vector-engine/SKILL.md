---
name: vello-vector-engine
description: Programmatic video skill powered by Vello (Rust wgpu Compute Vector). Best for: Fastest programmatic 2D video renderer on Earth — standalone native skills, batch Reels generation, and core engine for a custom AI-authored DSL video engine.
version: 1.0.0
license: Apache-2.0 / MIT
---

# Vello (Rust wgpu Compute Vector) (`vello-vector-engine`)

> **Category**: Native Rust GPU Compute · **Score**: **4.73/5** · **10s 1080×1920 Render**: **`2.71s`** · **MP4 Size**: **`1.95 MB`** · **License**: `Apache-2.0 / MIT`

## When to Use This Skill
Fastest programmatic 2D video renderer on Earth — standalone native skills, batch Reels generation, and core engine for a custom AI-authored DSL video engine

## Prerequisites
- Rust/Cargo 1.89+, Vulkan/DX12/Metal GPU, FFmpeg
- Optional low-disk-drive setting: set `$env:VE_TOOLS_ROOT = "<path-to-large-drive>"` before running `setup.ps1` to keep caches/binaries off your OS drive.

## Pinned Stack
`vello==0.12.1`, `wgpu==30.0.2`, `skrifa==0.50.0`, `pollster==0.4.0`

## Quick Start (Isolated & Reproducible)
**Windows (PowerShell):**
```powershell
# 1. Install isolated dependencies
.\scripts\setup.ps1

# 2. Render the included 10s 1080x1920 canary clip (auto-generates 48 kHz beat audio)
.\scripts\render.ps1

# 3. Verify codec/resolution/audio + generate 5-frame contact sheet
python .\scripts\verify.py .\out\vello-vector-engine.mp4 .\out\contact-sheet.png
```

**macOS / Linux (Bash):**
```bash
# 1. Install isolated dependencies
./scripts/setup.sh

# 2. Render the included 10s 1080x1920 sample clip (auto-generates 48 kHz beat audio)
./scripts/render.sh

# 3. Verify codec/resolution/audio + generate 5-frame contact sheet
python3 ./scripts/verify.py ./out/vello-vector-engine.mp4 ./out/contact-sheet.png
```

## Determinism & Quality Rules
1. Every frame MUST be a pure deterministic function of `frame / fps` with fixed PRNG seeds.
2. Default output: **1080×1920 (9:16), 30 fps, H.264 `yuv420p`, `+faststart`, 48 kHz AAC stereo**.
3. Keep primary text & interactive UI inside Reels safe zones (`x: 72..1008`, `y: 96..1740`).
4. Always run `scripts/verify.py` and visually inspect `out/contact-sheet.png` after rendering.

## Strengths
- SHATTERED EVERY RECORD: 2.71s TOTAL wall-clock (110.5 fps end-to-end!) including GPU init, render, readback, H.264 encode, and AAC 48kHz audio mux — 8.6x faster than our previous #1 fastest engine (typst 23.32s)!
- vello_gpu = 0.83s (361.4 fps!) for 300 1080x1920 frames on RTX 4060 Vulkan — matching Skia's draw speed WITH built-in analytic Gaussian blur, clip layers, gradients, and GPU glyphs
- Single 8.25 MB native Windows binary — zero browser, zero Python, zero Node, zero Pillow (total Cargo cache + target on F: only 935 MB)
- Visual Polish 4.9/5, Text Crispness 4.9/5, Motion 4.9/5, Determinism 5.0/5, compact 1.95 MB MP4
- Ideal low-level core for building a custom DSL video engine (pair with `taffy` Flexbox + `parley` text shaping + JSON/DSL compiler — see `vello-dsl-video`).

## Tradeoffs / Watchouts
- Lower AI authoring speed (3.6/5) in raw Rust: verbose manual coordinates, Rust compile step (1m27s cold / ~2s incremental), and no CSS Flexbox/Grid without adding taffy
- Minimal manual skrifa glyph loop lacks HarfBuzz ligatures/bidi/line-wrapping (add parley for full rich text layout)
- Requires a Vulkan/DX12/Metal GPU adapter (or software fallback) and FFmpeg for MP4 encoding

## Included Files
- `scripts/setup.ps1` / `scripts/setup.sh` — isolated dependency / binary installer
- `scripts/render.ps1` / `scripts/render.sh` — zero-hardcoded-path render runner
- `scripts/verify.py` — standalone `ffprobe` + 5-frame contact sheet validator
- `scripts/gen_audio.py` — deterministic 48 kHz beat track generator
- `examples/` — working canary scene (`Cargo.lock`, `Cargo.toml`, `src`)
- `templates/` — starter 9:16 (and 16:9 opt-in) guidance
- `references/cheatsheet.md` — API gotchas, pinned versions, and tuning notes

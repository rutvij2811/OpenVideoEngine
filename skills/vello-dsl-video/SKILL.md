---
name: vello-dsl-video
description: Programmatic video skill powered by vello-dsl (Custom Engine: Rust + Taffy + Vello + JSON DSL). Best for: Flagship standalone AI-authored 9:16 Reels/Shorts engine — instant JSON authoring, safe-zone linting, and 2.7s GPU renders.
version: 1.0.0
license: MIT / Apache-2.0
---

# vello-dsl (Custom Engine: Rust + Taffy + Vello + JSON DSL) (`vello-dsl-video`)

> **Category**: Custom Engine (JSON + Flexbox + GPU) · **Score**: **4.93/5** · **10s 1080×1920 Render**: **`2.73s`** · **MP4 Size**: **`2.00 MB`** · **License**: `MIT / Apache-2.0`

## When to Use This Skill
Flagship standalone AI-authored 9:16 Reels/Shorts engine — instant JSON authoring, safe-zone linting, and 2.7s GPU renders

## Prerequisites
- Rust/Cargo 1.89+, Vulkan/DX12/Metal GPU, FFmpeg
- Optional low-disk-drive setting: set `$env:VE_TOOLS_ROOT = "<path-to-large-drive>"` before running `setup.ps1` to keep caches/binaries off your OS drive.

## Pinned Stack
`vello==0.12.1`, `taffy==0.17.0`, `wgpu==30.0.2`, `skrifa==0.50.0`, `serde==1.0`, `serde_json==1.0`

## Quick Start (Isolated & Reproducible)
**Windows (PowerShell):**
```powershell
# 1. Install isolated dependencies
.\scripts\setup.ps1

# 2. Render the included 10s 1080x1920 canary clip (auto-generates 48 kHz beat audio)
.\scripts\render.ps1

# 3. Verify codec/resolution/audio + generate 5-frame contact sheet
python .\scripts\verify.py .\out\vello-dsl-video.mp4 .\out\contact-sheet.png
```

**macOS / Linux (Bash):**
```bash
# 1. Install isolated dependencies
./scripts/setup.sh

# 2. Render the included 10s 1080x1920 sample clip (auto-generates 48 kHz beat audio)
./scripts/render.sh

# 3. Verify codec/resolution/audio + generate 5-frame contact sheet
python3 ./scripts/verify.py ./out/vello-dsl-video.mp4 ./out/contact-sheet.png
```

## Determinism & Quality Rules
1. Every frame MUST be a pure deterministic function of `frame / fps` with fixed PRNG seeds.
2. Default output: **1080×1920 (9:16), 30 fps, H.264 `yuv420p`, `+faststart`, 48 kHz AAC stereo**.
3. Keep primary text & interactive UI inside Reels safe zones (`x: 72..1008`, `y: 96..1740`).
4. Always run `scripts/verify.py` and visually inspect `out/contact-sheet.png` after rendering.

## Strengths
- ALL-TIME #1 CHAMPION: Closes the Pareto gap between authoring speed and render speed — HyperFrames-level AI authoring DX (declarative JSON + live safe-zone linter) at Vello's raw 2.73s (109.9 fps E2E) speed!
- Only 0.02s slower than hand-coded Rust vello-rust (2.73s vs 2.71s; 0.86s GPU+Taffy = 348.8 fps!) while requiring ZERO compile per video
- Built-in Taffy 0.17 CSS Flexbox auto-layout measured directly via skrifa + instant zero-GPU `--lint` validator for 9:16 Reels safe zones & text overflow
- Single 9.09 MB standalone portable executable — zero browser, zero Node, zero Python, zero Pillow, zero CUDA toolkit
- Easiest possible Agent Skill export: copy one binary + JSON schema + SKILL.md!

## Tradeoffs / Watchouts
- Currently covers a curated set of declarative primitives (orbital_rings, flex_stack, robot_mascot, pipeline, metric_card, hero_card) — needs image/SVG embeds, parley rich wrapping, and custom WGSL background layer to match HyperFrames/Hybrid generality
- No true 3D camera/PBR lighting (pair with godot-movie-maker or blender-bpy for 3D insert shots)
- Requires FFmpeg on PATH for H.264/AAC muxing

## Included Files
- `scripts/setup.ps1` / `scripts/setup.sh` — isolated dependency / binary installer
- `scripts/render.ps1` / `scripts/render.sh` — zero-hardcoded-path render runner
- `scripts/verify.py` — standalone `ffprobe` + 5-frame contact sheet validator
- `scripts/gen_audio.py` — deterministic 48 kHz beat track generator
- `examples/` — working canary scene (`Cargo.lock`, `Cargo.toml`, `scene.json`, `src`)
- `templates/` — starter 9:16 (and 16:9 opt-in) guidance
- `references/cheatsheet.md` — API gotchas, pinned versions, and tuning notes

# `taichi-physics-reel` — Technical Cheatsheet

- **Upstream Engine**: `taichi-sim` (Taichi (Python CUDA GPU Physics Simulation))
- **License**: `Apache-2.0`
- **Pinned Libraries**: `taichi==1.7.4`, `numpy==1.26.4`, `pillow==13.0.0`
- **Prerequisites**: Python 3.12+ (or `uv`), FFmpeg, NVIDIA CUDA or Vulkan GPU
- **Benchmark (1080×1920, 30 fps, 10.0s)**: **`28.96s`** (`10.4 fps`) · **`6.86 MB`** · Score **`4.50/5`**

## Standard Easing Presets
- `easeOutCubic(x) = 1 - (1 - x)^3` (smooth entrances / settles)
- `easeInOutCubic(x)` (connector draws / camera glides)
- `easeOutBack(x, s=1.4)` (snappy card / mascot overshoot)

## 9:16 Reels / Shorts Safe Zone
- Canvas: `1080 × 1920` @ `30 fps`
- Keep key titles, logos, and CTA badges inside: `x ∈ [72, 1008]`, `y ∈ [96, 1740]`

## Verification
```powershell
python scripts/verify.py out/taichi-physics-reel.mp4 out/contact-sheet.png
```

## Engine Notes & Gotchas

# Sprint 13 — `taichi-sim` (Python CUDA GPU Physics Simulation)

Isolated Taichi `1.7.4` benchmark executing **12,000 live spring-damper + vortex particles** directly on the **NVIDIA GeForce RTX 4060** (`arch=cuda`) with persistent motion trails, additive splatting, and filmic Reinhard tonemapping — composited with a crisp Pillow RGBA typography overlay and muxed with `outputs/canary_beats.wav`.

## Stack
- Python `3.12.16` (`uv` venv in `.venv/`, interpreter & caches on `<VE_TOOLS_ROOT>\`)
- `taichi==1.7.4` (`arch=cuda`, offline kernel cache at `<VE_TOOLS_ROOT>\cache\taichi`)
- `numpy==1.26.4` (`numpy<2` required by Taichi `1.7.4`)
- `pillow==13.0.0` (typography/HUD overlay)
- `ffmpeg` (`libx264`, `-preset fast`, `-crf 21`, `yuv420p`, `+faststart`, AAC `48 kHz` stereo)

## Reproduce
```powershell
. .\scripts\env.ps1
$env:TI_OFFLINE_CACHE_FILE_PATH = "<VE_TOOLS_ROOT>\cache\taichi"
.\engines\taichi-sim\.venv\Scripts\python.exe .\engines\taichi-sim\render.py
python scripts/verify_render.py taichi-sim
```

## Benchmark Results (RTX 4060 CUDA, Warm Cache)
| Metric | Value |
| :--- | :--- |
| Total wall-clock | **28.96 s** (`10.4 fps`) *(first cold compile: `31.96 s`)* |
| CUDA sim + splat + tonemap + readback | **7.31 s** (`41.0 fps` for 12,000 particles!) |
| Pillow RGBA overlay + alpha composite | **16.97 s** (59% of total runtime) |
| Output size | **6.86 MB** (`crf 21`, down from `12.86 MB` at `crf 18`) |
| Verification | `PASS` (`1080x1920`, `30 fps`, `10.00 s`, `h264`/`yuv420p`, `aac` 48 kHz stereo) |

## Key Learnings
1. **No `from __future__ import annotations`** — Taichi `1.7.4` inspects live annotations on `@ti.func` / `@ti.kernel` and raises `TaichiSyntaxError` when annotations are stringified; use `ti.types.vector(2, ti.f32)` for vector return types.
2. **Declare variables before `if/else` branches** inside Taichi kernels (e.g. `fx = ... if ... else ...`).
3. **Spring stiffness & damping matter for crisp beat morphs** — tuning stiffness from `22 -> 62–78`, damping `0.82 -> 0.68–0.72`, and `fade_canvas(0.70)` made the Beat 1 orbital halo, Beat 2 waving holographic robot, and Beat 3 gap-only plasma packets snap sharply inside each beat.
4. **Biggest S15 hybrid signal** — GPU physics took only `7.31 s`, while Pillow CPU compositing took `16.97 s`. Pairing Taichi (or ModernGL) with `@napi-rs/canvas` (`0.84 s` draw in S2!) can cut full hybrid renders nearly in half.

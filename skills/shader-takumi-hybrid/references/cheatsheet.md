# `shader-takumi-hybrid` — Technical Cheatsheet

- **Upstream Engine**: `hybrid-shader-takumi` (Hybrid: ModernGL VFX + Takumi Flexbox + Skia)
- **License**: `MIT`
- **Pinned Libraries**: `moderngl==5.13.0`, `glcontext==3.3.0`, `numpy==2.5.5`, `@takumi-rs/core@2.23.2`, `@napi-rs/canvas@1.2.1`
- **Prerequisites**: Node.js 20+, Python 3.12+ (or uv), OpenGL 3.3+, FFmpeg
- **Benchmark (1080×1920, 30 fps, 10.0s)**: **`11.62s`** (`25.8 fps`) · **`4.11 MB`** · Score **`4.80/5`**

## Standard Easing Presets
- `easeOutCubic(x) = 1 - (1 - x)^3` (smooth entrances / settles)
- `easeInOutCubic(x)` (connector draws / camera glides)
- `easeOutBack(x, s=1.4)` (snappy card / mascot overshoot)

## 9:16 Reels / Shorts Safe Zone
- Canvas: `1080 × 1920` @ `30 fps`
- Keep key titles, logos, and CTA badges inside: `x ∈ [72, 1008]`, `y ∈ [96, 1740]`

## Verification
```powershell
python scripts/verify.py out/shader-takumi-hybrid.mp4 out/contact-sheet.png
```

## Engine Notes & Gotchas

# Sprint 15 — `hybrid-shader-takumi` (3-Tech Multi-Stack Hybrid)

Flagship zero-browser, zero-disk-temp **3-engine streaming hybrid**:
1. **Stage 1 — `vfx_shader.py` (`moderngl` GLSL 330)**: half-res (`540×960`) volumetric FBM aurora, beat-reactive radial shockwave, spotlight aura, cyber horizon grid, bokeh orbs, vignette & micro-dither streamed raw RGBA over `stdout`.
2. **Stage 2 — `@takumi-rs/core` (Rust Flexbox)**: prebakes crisp HTML/CSS Flexbox glass cards & pills in **`0.02 s`**.
3. **Stage 3 — `@napi-rs/canvas` (Native Skia) → `ffmpeg`**: upscales shader VFX smoothly to `1080×1920`, draws full-res vector arcs, waving robot mascot, gap-only streaming pipeline, counter, rising gradient bars, Takumi Flexbox cards + clipped diagonal sheen, and pipes raw RGBA directly into FFmpeg with `outputs/canary_beats.wav`.

## Stack
- Node.js `24` + `@napi-rs/canvas@1.2.1` + `@takumi-rs/core@2.23.2` (`5` packages, `4 s` install)
- Python `3.14` (isolated `.venv/`) + `moderngl==5.13.0` + `glcontext==3.3.0` + `numpy==2.5.5` (`821 ms` install)
- `ffmpeg` (`libx264`, `-preset fast`, `-crf 19`, `yuv420p`, `+faststart`, AAC `48 kHz` stereo)

## Reproduce
```powershell
node .\engines\hybrid-shader-takumi\render.mjs
python scripts/verify_render.py hybrid-shader-takumi
```

## Benchmark Results (Intel UHD WGL, Zero Temp Files)
| Metric | Value |
| :--- | :--- |
| **Total wall-clock** | **`11.62 s` (`25.8 fps`!)** |
| Takumi Rust Flexbox prebake (3 assets) | **`0.02 s`** |
| ModernGL half-res VFX stream wait | **`0.52 s`** |
| Skia full-res 1080×1920 composite (300 frames) | **`0.71 s` (`422 fps`!)** |
| FFmpeg stdin pipe write / encode backpressure | `9.77 s` (`84%` of total!) |
| Output size | `4.11 MB` (`crf 19`) |
| Verification | `PASS` (`1080x1920`, `30 fps`, `10.00 s`, `h264`/`yuv420p`, `aac` 48 kHz stereo) |

## Why This Architecture Dominates
- **2.6× faster** than `moderngl-shader` (`30.48 s`), **3.6× faster** than `takumi-raster` (`42.01 s`), and **23.9× faster UI compositing** than `taichi-sim`'s Pillow overlay (`0.71 s` vs `16.97 s`).
- **Half-res VFX + full-res UI/vector** cuts GPU & pipe bandwidth **4×** while making soft volumetric glow silkier and keeping every text glyph razor-sharp.
- **Zero race bug note**: Register the child `vfxProc.once("close", ...)` promise right after `spawn(...)` so it never misses an early exit before FFmpeg finishes closing.

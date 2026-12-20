# `typst-diagram-video` — Technical Cheatsheet

- **Upstream Engine**: `typst-cetz-kino` (Typst (Single-Process Rust Batch))
- **License**: `Apache-2.0`
- **Pinned Libraries**: `typst@0.15.1`
- **Prerequisites**: Typst standalone binary (~21 MB, auto-installed by setup.ps1), Python 3 stdlib, FFmpeg
- **Benchmark (1080×1920, 30 fps, 10.0s)**: **`23.32s`** (`12.9 fps`) · **`1.04 MB`** · Score **`4.60/5`**

## Standard Easing Presets
- `easeOutCubic(x) = 1 - (1 - x)^3` (smooth entrances / settles)
- `easeInOutCubic(x)` (connector draws / camera glides)
- `easeOutBack(x, s=1.4)` (snappy card / mascot overshoot)

## 9:16 Reels / Shorts Safe Zone
- Canvas: `1080 × 1920` @ `30 fps`
- Keep key titles, logos, and CTA badges inside: `x ∈ [72, 1008]`, `y ∈ [96, 1740]`

## Verification
```powershell
python scripts/verify.py out/typst-diagram-video.mp4 out/contact-sheet.png
```

## Engine Notes & Gotchas

# `typst-cetz-kino` — Sprint 11 Benchmark

Standalone **Typst `0.15.1` (Rust, Apache-2.0)** installed on **`<VE_TOOLS_ROOT>\bin\typst\`** (zero files on `C:\`!), rendering all 300 **1080×1920** frames in a **single 300-page batch invocation** (`f-{0p}.png` at `--ppi 72`) → FFmpeg with `outputs/canary_beats.wav` muxed at 48 kHz AAC stereo.

## Run
```powershell
. .\scripts\env.ps1
python engines/typst-cetz-kino/render.py
python scripts/verify_render.py typst-cetz-kino
python scripts/sync_tracker.py --validate --probe
```

## Breakthrough Optimization Discovered
| Mode | Time (300 frames) | FPS | Speedup |
| :--- | :---: | :---: | :---: |
| 8-worker cold `typst.exe` per frame | `167.24s` | `1.8 fps` | 1.0× |
| **Single-process 300-page batch** | **`23.32s`** (`16.22s` Typst) | **`12.9 fps`** | **7.2× faster!** |

## Findings
- **Fastest total wall-time engine across S1–S11 (`23.32s`)** — **6.0× faster than `manim-ce`**, **4.5× faster than `hyperframes`**, and faster than `napi-skia-webcodecs` (`26.17s`) & `manimgx` (`27.62s`)!
- **#1 Text Crispness (`5.0/5`)**: Native zero-LaTeX equations (`$f(t) = 1280 \cdot e(t)$`), kerning, subpixel AA, publication-grade layouts.
- **#1 Portability (`5.0/5`)**: Literally **one 21.4 MB binary**, zero Node/Python/Chrome/LaTeX dependencies.
- **Score**: **`4.61 / 5`** (ties **#2 overall** with `manimgx`, right behind `pixijs-webgpu` `4.65`).

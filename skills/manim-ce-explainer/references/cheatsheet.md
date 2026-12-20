# `manim-ce-explainer` — Technical Cheatsheet

- **Upstream Engine**: `manim-ce` (Manim Community Edition)
- **License**: `MIT`
- **Pinned Libraries**: `manim==0.22.1`, `pycairo==1.29.2`, `manimpango==0.7.1`, `moderngl==5.13.0`, `skia-pathops==0.9.2`, `av==19.1.0`
- **Prerequisites**: Python 3.12+ (or `uv`), FFmpeg
- **Benchmark (1080×1920, 30 fps, 10.0s)**: **`139.84s`** (`2.1 fps`) · **`1.36 MB`** · Score **`3.85/5`**

## Standard Easing Presets
- `easeOutCubic(x) = 1 - (1 - x)^3` (smooth entrances / settles)
- `easeInOutCubic(x)` (connector draws / camera glides)
- `easeOutBack(x, s=1.4)` (snappy card / mascot overshoot)

## 9:16 Reels / Shorts Safe Zone
- Canvas: `1080 × 1920` @ `30 fps`
- Keep key titles, logos, and CTA badges inside: `x ∈ [72, 1008]`, `y ∈ [96, 1740]`

## Verification
```powershell
python scripts/verify.py out/manim-ce-explainer.mp4 out/contact-sheet.png
```

## Engine Notes & Gotchas

# `manim-ce` — Sprint 07 Benchmark

Python **Manim Community Edition (`manim==0.22.1`, MIT)** running in an isolated **Python 3.12** venv via `uv` (`UV_PYTHON_INSTALL_DIR` & `UV_CACHE_DIR` routed strictly to `<VE_TOOLS_ROOT>\`), re-encoded cleanly with `outputs/canary_beats.wav` at 48 kHz AAC stereo.

## Run
```powershell
. .\scripts\env.ps1
uv python install 3.12
uv venv --python 3.12 engines/manim-ce/.venv
uv pip install --python engines/manim-ce/.venv/Scripts/python.exe manim
engines/manim-ce/.venv/Scripts/python.exe engines/manim-ce/render.py
python scripts/verify_render.py manim-ce
python scripts/sync_tracker.py --validate --probe
```

## Findings
- **Install**: Python 3.12.16 + 33 wheels (`scipy`, `av`, `pycairo`, `manimpango`, `skia-pathops`) installed in **1m05s** on `F:\` cache.
- **Performance**: **`139.84s` total** (`131.46s` Manim CPU/Cairo render, **`2.1 fps` avg**) — **slowest engine so far** (`5.3×` slower than `napi-skia-webcodecs`, `4.7×` slower than `motion-canvas`, `1.3×` slower than `hyperframes`).
- **Output**: Crisp vector `1.36 MB` H.264 MP4 on the very first run, passing all `canary-benchmark v1` checks.
- **Next**: Directly benchmarked against **Sprint 8 (`manimgx` Rust + `wgpu`)**!

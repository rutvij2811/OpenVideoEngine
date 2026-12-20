# `moderngl-shader-fx` — Technical Cheatsheet

- **Upstream Engine**: `moderngl-shader` (ModernGL (Headless GLSL Shaders))
- **License**: `MIT`
- **Pinned Libraries**: `moderngl==5.13.0`, `glcontext==3.3.0`, `numpy==2.5.5`, `pillow==13.0.0`
- **Prerequisites**: Python 3.14+ (or `uv`), FFmpeg
- **Benchmark (1080×1920, 30 fps, 10.0s)**: **`30.48s`** (`9.8 fps`) · **`3.60 MB`** · Score **`4.23/5`**

## Standard Easing Presets
- `easeOutCubic(x) = 1 - (1 - x)^3` (smooth entrances / settles)
- `easeInOutCubic(x)` (connector draws / camera glides)
- `easeOutBack(x, s=1.4)` (snappy card / mascot overshoot)

## 9:16 Reels / Shorts Safe Zone
- Canvas: `1080 × 1920` @ `30 fps`
- Keep key titles, logos, and CTA badges inside: `x ∈ [72, 1008]`, `y ∈ [96, 1740]`

## Verification
```powershell
python scripts/verify.py out/moderngl-shader-fx.mp4 out/contact-sheet.png
```

## Engine Notes & Gotchas

# `moderngl-shader` — Sprint 03 Benchmark

Headless standalone **GLSL 330 core** SDF & shader VFX renderer (`moderngl==5.13.0`) composited with a Pillow RGBA text overlay texture and piped raw RGBA → FFmpeg with `outputs/canary_beats.wav` muxed at 48 kHz AAC stereo.

## Run
```powershell
. .\scripts\env.ps1
uv venv engines/moderngl-shader/.venv
uv pip install --python engines/moderngl-shader/.venv/Scripts/python.exe moderngl numpy pillow
engines/moderngl-shader/.venv/Scripts/python.exe engines/moderngl-shader/render.py
python scripts/verify_render.py moderngl-shader
python scripts/sync_tracker.py --validate --probe
```

## Findings
- **Install**: Prebuilt Python 3.14 wheels installed in **17s** (`uv` cache on `<VE_TOOLS_ROOT>\`).
- **GPU Context**: Standalone OpenGL 3.3 worked cleanly with zero display/window (`Intel(R) UHD Graphics` default on hybrid Optimus laptop).
- **Performance**: `30.48s` total (`9.8 fps` avg) — **GPU shader + FBO readback was `12.20s`**, while **Pillow CPU overlay consumed `15.59s`** (>50% of total time!).
- **Compression lesson**: Heavy animated film grain caused `12.32 MB` MP4; reducing grain amplitude from `0.028 → 0.008` dropped size to **`3.60 MB`** with cleaner visuals.
- **Visual winner so far**: True GPU neon glow, smooth-min SDF robot, pulsing laser edges + plasma packet, specular glass slab (**4.9/5 Visual Polish**).
- **Hybrid takeaway**: Pairing ModernGL VFX backgrounds with **Skia (`0.84s` draw!)** or **Takumi Flexbox typography** eliminates Pillow's bottleneck and GLSL text friction simultaneously.

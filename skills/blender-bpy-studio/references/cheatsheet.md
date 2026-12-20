# `blender-bpy-studio` — Technical Cheatsheet

- **Upstream Engine**: `blender-bpy` (Blender 5.3 Python (bpy + EEVEE + AgX))
- **License**: `GPL-2.0+`
- **Pinned Libraries**: `blender==5.3.1`, `bpy`
- **Prerequisites**: Portable Blender 4.2+/5.x (~400 MB zip, ~955 MB extracted), Python 3, FFmpeg
- **Benchmark (1080×1920, 30 fps, 10.0s)**: **`81.23s`** (`3.7 fps`) · **`1.89 MB`** · Score **`4.41/5`**

## Standard Easing Presets
- `easeOutCubic(x) = 1 - (1 - x)^3` (smooth entrances / settles)
- `easeInOutCubic(x)` (connector draws / camera glides)
- `easeOutBack(x, s=1.4)` (snappy card / mascot overshoot)

## 9:16 Reels / Shorts Safe Zone
- Canvas: `1080 × 1920` @ `30 fps`
- Keep key titles, logos, and CTA badges inside: `x ∈ [72, 1008]`, `y ∈ [96, 1740]`

## Verification
```powershell
python scripts/verify.py out/blender-bpy-studio.mp4 out/contact-sheet.png
```

## Engine Notes & Gotchas

# Sprint 17 — `blender-bpy` (Blender 5.3.1 Headless `bpy` + EEVEE + AgX)

Portable **Blender `5.3.1`** (`<VE_TOOLS_ROOT>\bin\blender\`, `portable/` mode) running completely headlessly via `blender -b --factory-startup --python scene.py`. Builds the entire 4-beat scene — beveled smooth PBR geometry, 3-point Area Lights, AgX color management, and native extruded vector `FONT` typography — inside one Python script, then encodes H.264 `yuv420p` + muxes `outputs/canary_beats.wav`.

## Stack
- Portable `blender-5.3.1-windows-x64` (`405.6 MB` zip, `954.6 MB` extracted, `GPL-2.0+`)
- Pure `bpy` + `mathutils` (`scene.py`, zero GUI authoring)
- `ffmpeg` (`libx264`, `-preset fast`, `-crf 18`, `yuv420p`, `+faststart`, AAC `48 kHz` stereo)

## Reproduce
```powershell
python .\engines\blender-bpy\render.py
python scripts/verify_render.py blender-bpy
```

## Benchmark Results (EEVEE, AgX, Headless)
| Metric | Value |
| :--- | :--- |
| **Total wall-clock** | **`81.23 s` (`3.7 fps`)** |
| Blender headless build + 300 PNG frames | `79.16 s` |
| FFmpeg H.264 + AAC mux | `1.99 s` |
| Output MP4 size | **`1.89 MB`** *(smallest 3D MP4 in the bake-off!)* |
| Verification | `PASS` (`1080x1920`, `30 fps`, `10.00 s`, `h264`/`yuv420p`, `aac` 48 kHz stereo) |

## Key Learnings
1. **Blender 5.3 uses `BLENDER_EEVEE`** (reverted from `BLENDER_EEVEE_NEXT`) — always inspect `enum_items` dynamically.
2. **Legacy `scene.use_nodes` compositor changed in Blender 5.x** (`compositing_node_group`), so wrapping glare/bloom safely prevents crashes across 4.x/5.x.
3. **AgX delivers unmistakable studio key-light aesthetics** with soft metallic highlights across beveled cards and robot geometry, though raw bright emissions desaturate to tasteful pastels.
4. **Even cold headless Blender (`81.23 s`) beat `hyperframes` (`105.47 s`) and `manim-ce` (`139.84 s`)** — making it completely viable for hero 3D insert shots composed inside faster 2D/hybrid pipelines.

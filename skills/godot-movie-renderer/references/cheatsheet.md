# `godot-movie-renderer` — Technical Cheatsheet

- **Upstream Engine**: `godot-movie-maker` (Godot 4.8 Movie Maker (Forward+ Vulkan 3D+2D))
- **License**: `MIT`
- **Pinned Libraries**: `godot==4.8-stable`
- **Prerequisites**: Portable Godot 4.x (~70 MB zip, auto-downloaded by setup.ps1), Vulkan GPU, Python 3, FFmpeg
- **Benchmark (1080×1920, 30 fps, 10.0s)**: **`26.11s`** (`11.5 fps`) · **`2.39 MB`** · Score **`4.67/5`**

## Standard Easing Presets
- `easeOutCubic(x) = 1 - (1 - x)^3` (smooth entrances / settles)
- `easeInOutCubic(x)` (connector draws / camera glides)
- `easeOutBack(x, s=1.4)` (snappy card / mascot overshoot)

## 9:16 Reels / Shorts Safe Zone
- Canvas: `1080 × 1920` @ `30 fps`
- Keep key titles, logos, and CTA badges inside: `x ∈ [72, 1008]`, `y ∈ [96, 1740]`

## Verification
```powershell
python scripts/verify.py out/godot-movie-renderer.mp4 out/contact-sheet.png
```

## Engine Notes & Gotchas

# Sprint 16 — `godot-movie-maker` (Godot 4.8 Forward+ Vulkan 3D+2D)

Portable **Godot `4.8-stable`** Forward+ Vulkan benchmark running in **self-contained `_sc_` mode** from `<VE_TOOLS_ROOT>\bin\godot\`. Captures true native **1080×1920** frames via an offscreen `SubViewport` + `await RenderingServer.frame_post_draw` (immune to Windows laptop window-height clamping), then encodes H.264 `yuv420p` + muxes `outputs/canary_beats.wav`.

## Stack
- `Godot_v4.8-stable_win64_console.exe` (`152.3 MB` portable binary, `MIT`, `_sc_` self-contained on `F:\`)
- Pure GDScript (`main.gd`, zero editor GUI authoring needed)
- `ffmpeg` (`libx264`, `-preset fast`, `-crf 18`, `yuv420p`, `+faststart`, AAC `48 kHz` stereo)

## Reproduce
```powershell
python .\engines\godot-movie-maker\render.py
python scripts/verify_render.py godot-movie-maker
```

## Benchmark Results (Forward+ Vulkan, Warm Cache)
| Metric | Value |
| :--- | :--- |
| **Total wall-clock** | **`26.11 s` (`11.5 fps`!)** *(cold Vulkan shader compile: `41.02 s`)* |
| Godot 3D+2D capture (300 PNG frames) | `24.34 s` |
| FFmpeg H.264 + AAC mux | `1.72 s` |
| Output MP4 size | **`2.39 MB`** (`crf 18`) |
| Verification | `PASS` (`1080x1920`, `30 fps`, `10.00 s`, `h264`/`yuv420p`, `aac` 48 kHz stereo) |

## Key Learnings
1. **Offscreen `SubViewport` beats `--write-movie` window capture on 1080p laptops** — Windows clamps tall decorated windows below `1920 px`; rendering into a `1080×1920` `SubViewport` behind a compact `540×960` preview window outputs true native `1080×1920` every time.
2. **Use `await RenderingServer.frame_post_draw`** in a coroutine loop rather than capturing inside `_process()` to eliminate off-by-1 Vulkan frame lag.
3. **Self-contained `_sc_` marker** next to `Godot_*.exe` keeps 100% of Godot's cache/config inside `<VE_TOOLS_ROOT>\bin\godot\editor_data\` instead of `C:\Users\...\AppData`.
4. **Vertical 9:16 FOV math (`fov = 38°`, `keep_height`)** — at `z = 19.0`, visible bounds are `±3.68` wide × `±6.54` tall, matching Beat 3 3D cube centers to 2D `CanvasLayer` HUD labels pixel-for-pixel.
5. **Minor follow-up tweak**: lift the Beat 2 `"Godot 3D Mascot"` heading slightly (`y = 540 -> 500`) if exporting as a Skill so the robot's antenna orb has extra clearance.

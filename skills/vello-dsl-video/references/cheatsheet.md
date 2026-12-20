# `vello-dsl-video` — Technical Cheatsheet

- **Upstream Engine**: `custom-engine-poc` (vello-dsl (Custom Engine: Rust + Taffy + Vello + JSON DSL))
- **License**: `MIT / Apache-2.0`
- **Pinned Libraries**: `vello==0.12.1`, `taffy==0.17.0`, `wgpu==30.0.2`, `skrifa==0.50.0`, `serde==1.0`, `serde_json==1.0`
- **Prerequisites**: Rust/Cargo 1.89+, Vulkan/DX12/Metal GPU, FFmpeg
- **Benchmark (1080×1920, 30 fps, 10.0s)**: **`2.73s`** (`109.9 fps`) · **`2.00 MB`** · Score **`4.92/5`**

## Standard Easing Presets
- `easeOutCubic(x) = 1 - (1 - x)^3` (smooth entrances / settles)
- `easeInOutCubic(x)` (connector draws / camera glides)
- `easeOutBack(x, s=1.4)` (snappy card / mascot overshoot)

## 9:16 Reels / Shorts Safe Zone
- Canvas: `1080 × 1920` @ `30 fps`
- Keep key titles, logos, and CTA badges inside: `x ∈ [72, 1008]`, `y ∈ [96, 1740]`

## Verification
```powershell
python scripts/verify.py out/vello-dsl-video.mp4 out/contact-sheet.png
```

## Engine Notes & Gotchas

# Sprint 18 — `custom-engine-poc` (`vello-dsl`)

Custom in-house engine built directly from **Blueprint Option 2** ([custom-engine-blueprint.md](../../research/custom-engine-blueprint.md)) after Checkpoint Review #2 exposed a single Pareto gap: **`vello-rust`** hit `2.71 s` (`110.5 fps`) but lacked Flexbox layout and fast AI authoring DX, while **`hyperframes`** hit `5.0/5` DX at `105.47 s` (`38.9×` slower).

**`vello-dsl`** closes that gap completely in **one `9.09 MB` native executable**:
- **Declarative JSON Scene DSL** (`scene.json` → zero compile per video!)
- **`taffy 0.17` CSS Flexbox auto-layout** measured live with `skrifa 0.50`
- **`vello 0.12.1` + `wgpu 30` (Vulkan on RTX 4060)** GPU compute vector engine (`348.8 fps`!)
- **Built-in `--lint` CLI validator** for 9:16 Reels safe zones & text overflow (zero GPU, `<5 ms`)

## Stack
- Rust `1.100.1` (`CARGO_HOME=<VE_TOOLS_ROOT>\cargo`, `CARGO_TARGET_DIR=<VE_TOOLS_ROOT>\cargo-target`)
- `vello 0.12.1`, `wgpu 30.0.2`, `skrifa 0.50.0`, `taffy 0.17.0`, `serde 1.0`, `serde_json 1.0`, `pollster 0.4`
- `ffmpeg` (`libx264`, `-preset fast`, `-crf 18`, `yuv420p`, `+faststart`, AAC `48 kHz` stereo)

## CLI Usage
```powershell
# Instant zero-GPU safe-zone & text-measure lint
<VE_TOOLS_ROOT>\cargo-target\release\vello-dsl.exe --scene .\engines\custom-engine-poc\scene.json --lint

# Render any JSON scene straight to MP4 (2.73s for 10s 1080x1920!)
<VE_TOOLS_ROOT>\cargo-target\release\vello-dsl.exe --scene .\engines\custom-engine-poc\scene.json --out .\outputs\custom-engine-poc.mp4 --audio .\outputs\canary_beats.wav

python scripts/verify_render.py custom-engine-poc
```

## Benchmark Results (Standalone `vello-dsl.exe`, RTX 4060 Vulkan)
| Metric | Value |
| :--- | :--- |
| **Total wall-clock** | **`2.73 s` (`109.9 fps` end-to-end!)** *(vs raw `vello-rust` `2.71 s`!)* |
| Init (JSON parse + fonts + GPU) | `0.51 s` |
| Taffy Flexbox + Vello GPU compute + readback | **`0.86 s` (`348.8 fps`!)** |
| Row-unpad + FFmpeg pipe write | `1.14 s` |
| Output MP4 size | **`2.00 MB`** (`crf 18`) |
| Standalone binary size | **`9.09 MB`** (`vello-dsl.exe`) |
| Verification | `PASS` (`1080x1920`, `30 fps`, `10.00 s`, `h264`/`yuv420p`, `aac` 48 kHz stereo) |

## Future Roadmap (Beyond PoC)
- `parley` rich multi-line wrapping, bidi, and HarfBuzz ligatures
- `image` / `resvg` PNG & SVG asset embeds inside `FlexStack`
- Optional custom **WGSL background shader layer** (bringing `hybrid-shader-takumi`'s volumetric aurora directly inside this single `~10 MB` exe!)
- JSON Schema (`schema.json`) + `skills-export/` packaging in **Sprint 19**

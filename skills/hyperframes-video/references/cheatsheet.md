# `hyperframes-video` — Technical Cheatsheet

- **Upstream Engine**: `hyperframes` (HyperFrames (HTML/CSS/GSAP))
- **License**: `Apache-2.0`
- **Pinned Libraries**: `hyperframes@0.10.52`, `gsap@3.15.1`
- **Prerequisites**: Node.js 20+, Google Chrome (system), FFmpeg
- **Benchmark (1080×1920, 30 fps, 10.0s)**: **`105.47s`** (`2.8 fps`) · **`2.46 MB`** · Score **`4.30/5`**

## Standard Easing Presets
- `easeOutCubic(x) = 1 - (1 - x)^3` (smooth entrances / settles)
- `easeInOutCubic(x)` (connector draws / camera glides)
- `easeOutBack(x, s=1.4)` (snappy card / mascot overshoot)

## 9:16 Reels / Shorts Safe Zone
- Canvas: `1080 × 1920` @ `30 fps`
- Keep key titles, logos, and CTA badges inside: `x ∈ [72, 1008]`, `y ∈ [96, 1740]`

## Verification
```powershell
python scripts/verify.py out/hyperframes-video.mp4 out/contact-sheet.png
```

## Engine Notes & Gotchas

### `hyperframes-video` — Engine Notes

Agent-native HTML/CSS/SVG + GSAP deterministic video framework (`hyperframes@0.10.52`, Apache-2.0) running against **system Chrome** (`PUPPETEER_EXECUTABLE_PATH`) with frame cache relocated to `<VE_TOOLS_ROOT>\cache\hyperframes-frames` (zero downloads onto `C:\`).

## Run
```powershell
. .\scripts\env.ps1
./scripts/render.ps1  # or ./scripts/render.sh
python scripts/verify.py out/hyperframes-video.mp4 out/contact-sheet.png
python scripts/sync_tracker.py --validate --probe
```

## Findings
- **Install**: 81 npm packages in **24s** (`F:\` npm cache); reused system Google Chrome (`C:\Program Files\Google\Chrome\Application\chrome.exe`).
- **Built-in Agent Tooling**: `hyperframes lint` immediately caught missing `@font-face` for `Cascadia Mono`; also includes `check`, `docs`, `snapshot`, `keyframes`, `beats`, `audio`, `compare`, transparent WebM/ProRes, `--variables`, `--batch`, and optional local TTS/Whisper.
- **Performance**: `105.47s` total (`97.7s` CLI, `2.8 fps` avg):
  - `compile`: `1.1s` · `audio`: `9.3s` · `setup`: `15.8s` · **`capture`: `78.0s`** (5 Chrome workers) · `encode`: `1.6s` · `assemble`: `0.5s`.
- **Visual & DX winner**: Best AI authoring experience (`5.0/5`) and full Blink/CSS power (`background-clip: text`, `backdrop-filter: blur`, CSS 3D `perspective`, GSAP `stroke-dashoffset`), producing a crisp **`2.46 MB`** H.264 MP4 on the very first render.

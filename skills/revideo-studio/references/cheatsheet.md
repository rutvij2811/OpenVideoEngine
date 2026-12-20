# `revideo-studio` — Technical Cheatsheet

- **Upstream Engine**: `revideo` (Revideo)
- **License**: `MIT`
- **Pinned Libraries**: `@revideo/core@0.11.0`, `@revideo/2d@0.11.0`, `@revideo/renderer@0.11.0`, `@revideo/ui@0.11.0`, `vite@5.4.19`
- **Prerequisites**: Node.js 20+, Google Chrome (system), FFmpeg
- **Benchmark (1080×1920, 30 fps, 10.0s)**: **`62.51s`** (`4.8 fps`) · **`0.73 MB`** · Score **`4.26/5`**

## Standard Easing Presets
- `easeOutCubic(x) = 1 - (1 - x)^3` (smooth entrances / settles)
- `easeInOutCubic(x)` (connector draws / camera glides)
- `easeOutBack(x, s=1.4)` (snappy card / mascot overshoot)

## 9:16 Reels / Shorts Safe Zone
- Canvas: `1080 × 1920` @ `30 fps`
- Keep key titles, logos, and CTA badges inside: `x ∈ [72, 1008]`, `y ∈ [96, 1740]`

## Verification
```powershell
python scripts/verify.py out/revideo-studio.mp4 out/contact-sheet.png
```

## Engine Notes & Gotchas

# `revideo` — Sprint 06 Benchmark

Headless-first MIT evolution of Motion Canvas (`@revideo/renderer@0.11.0`) reusing **system Chrome** (`PUPPETEER_SKIP_DOWNLOAD=true`, zero downloads onto `C:\`).

## Run
```powershell
. .\scripts\env.ps1
cd engines/revideo
npx tsx render.ts
cd ../..
python scripts/verify_render.py revideo
python scripts/sync_tracker.py --validate --probe
```

## Real-World Windows Quirks Discovered (`@revideo/renderer@0.11.0`)
1. **Unlisted peer dep**: Requires `@revideo/ui@0.11.0` even for headless renders.
2. **Unescaped Windows backslashes**: `projectFile` must be converted to POSIX `/` slashes (`.replaceAll("\\", "/")`) or Vite fails to resolve `\v` / `\r` escape sequences inside `virtual:renderer`.
3. **Reactive `<Txt text={() => ...} />` blank bug**: Worked in Motion Canvas S5, rendered blank in Revideo `0.11.0`; updating `ref().text(...)` explicitly inside `tween()` fixed it cleanly.
4. **Audio path resolution**: Revideo's internal FFmpeg server looked under parent `public/canary_beats.wav` instead of `engines/revideo/public/`, outputting silent `-91 dB` AAC — `render.ts` now muxes `outputs/canary_beats.wav` losslessly (`-c:v copy`) for verified `-22.7 dB` mean volume.

## Performance vs S5 (`motion-canvas`)
- **`revideo`**: `62.51s` (`4.8 fps`, `workers: 1`), **`0.73 MB`** MP4, **`4.25/5`** avg.
- **`motion-canvas`**: **`29.89s`** (`10.0 fps`), `0.97 MB` MP4, **`4.36/5`** avg.

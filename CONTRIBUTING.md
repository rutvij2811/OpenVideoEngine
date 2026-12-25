# Contributing a Video Engine Skill

Thank you for helping grow **OpenVideoEngine**, an open-source catalog of programmatic video & animation Agent Skills!

## Skill Folder Contract

Every skill lives in its own self-contained folder under `skills/<skill-name>/`:

```text
skills/<skill-name>/
├── SKILL.md                  # YAML frontmatter (name, description, version, license) + workflow
├── scripts/
│   ├── setup.ps1             # Windows isolated install (respects optional VE_TOOLS_ROOT)
│   ├── render.ps1            # Windows zero-hardcoded-path render runner
│   ├── setup.sh              # macOS/Linux isolated install (LF line endings)
│   ├── render.sh             # macOS/Linux zero-hardcoded-path render runner
│   ├── gen_audio.py          # Deterministic 48 kHz stereo beat generator
│   └── verify.py             # ffprobe + 5-frame contact sheet validator
├── templates/                # Minimal starter scene / config (9:16 default + 16:9 opt-in)
├── examples/                 # Working deterministic 1080x1920 30fps 10s sample scene
└── references/
    └── cheatsheet.md         # API gotchas, pinned versions, safe zones, easing presets
```

## Rules
1. **No hardcoded user paths** (no `C:\Users\<name>\...`, no sibling project references, no mandatory secondary drive letters).
2. **Respect `VE_TOOLS_ROOT`** (optional env var for relocating heavy caches/binaries off a small OS drive).
3. **LF line endings on all `.sh` files** (both root `install.sh` and `skills/*/scripts/*.sh`).
4. **Deterministic frame clock**: every frame is a pure function of `frame / fps` with fixed PRNG seeds.
5. **Standard output spec**: H.264 `yuv420p` + `+faststart` + `48 kHz` AAC stereo (`1080×1920`, `30 fps`, `10.0s`).
6. **Keep metadata in sync**: `README.md` is the single source of truth for rank, render time, MP4 size, and score. Match those exact values in `SKILL.md` and `references/cheatsheet.md`.

## Adding or Updating Media for the Showcase

Sample clips live under `docs/media/`:
- `docs/media/videos/<skill-name>.mp4` — H.264 `yuv420p` with `+faststart`
- `docs/media/posters/<skill-name>.jpg` — `540×960` poster frame
- `docs/media/sheets/<skill-name>.png` — 5-frame horizontal contact sheet

Use `python scripts/stage_media.py <source-dir>` to copy, verify via `ffprobe`, ensure `+faststart`, and generate posters + contact sheets automatically.

## Before Opening a PR

Regenerate the showcase catalog and run the full validator:

```bash
python scripts/build_catalog.py
python validate_skills.py
```

Both commands must exit `0` with `errors=0`.

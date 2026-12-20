# Contributing a Video Engine Skill

Thank you for helping grow this open-source catalog of programmatic video & animation skills!

## Skill Folder Contract

Every skill lives in its own self-contained folder at `<skill-name>/`:

```text
<skill-name>/
├── SKILL.md                  # YAML frontmatter (name, description, version, license) + workflow
├── scripts/
│   ├── setup.ps1             # Isolated reproducible install (respects VE_TOOLS_ROOT if set)
│   ├── render.ps1            # Zero-hardcoded-path render runner
│   └── verify.py             # ffprobe + 5-frame contact sheet validator
├── templates/                # Minimal starter scene / config (9:16 default + 16:9 notes)
├── examples/                 # Working deterministic 1080x1920 30fps 10s canary scene
└── references/
    └── cheatsheet.md         # API gotchas, Windows quirks, safe zones, easing presets
```

## Rules
1. **No hardcoded user paths** (no `C:\Users\<name>\...`, no sibling project references, no mandatory secondary drive letters).
2. **Respect `VE_TOOLS_ROOT`** (optional env var for relocating heavy caches/binaries off a small OS drive).
3. **Deterministic frame clock**: every frame is a pure function of `frame / fps` with fixed PRNG seeds.
4. **H.264 `yuv420p` + `+faststart` + `48 kHz` AAC stereo** output by default.
5. **Run `python validate_skills.py`** before opening a PR.

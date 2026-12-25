#!/usr/bin/env python3
"""Build docs/data/skills.json from README.md (authoritative metrics) + skills/*/SKILL.md + docs/media/.

Usage:
    python scripts/build_catalog.py          # write docs/data/skills.json
    python scripts/build_catalog.py --check  # exit 1 if docs/data/skills.json is stale
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / "skills"
README_PATH = ROOT / "README.md"
DOCS_DIR = ROOT / "docs"
OUT_PATH = DOCS_DIR / "data" / "skills.json"
REPO_URL = "https://github.com/rutvij2811/OpenVideoEngine"
PAGES_URL = "https://rutvij2811.github.io/OpenVideoEngine/"

# Clean display grouping for gallery filter pills
GROUP_BY_SLUG: dict[str, str] = {
    "vello-dsl-video": "GPU Compute",
    "vello-vector-engine": "GPU Compute",
    "shader-takumi-hybrid": "Hybrid",
    "godot-movie-renderer": "3D PBR",
    "web3d-motion-studio": "3D PBR",
    "blender-bpy-studio": "3D PBR",
    "pixijs-motion": "Web / Chrome",
    "motion-canvas-explainer": "Web / Chrome",
    "hyperframes-video": "Web / Chrome",
    "revideo-studio": "Web / Chrome",
    "skia-webcodecs-video": "Browserless",
    "takumi-kinetic-type": "Browserless",
    "vector-rig-composer": "Browserless",
    "typst-diagram-video": "Typography / Math",
    "manimgx-animator": "Typography / Math",
    "manim-ce-explainer": "Typography / Math",
    "taichi-physics-reel": "Physics / VFX",
    "moderngl-shader-fx": "Physics / VFX",
}

RECOMMENDED_BADGE: dict[str, str] = {
    "vello-dsl-video": "Fastest AI Reels",
    "shader-takumi-hybrid": "Best Shader Hybrid",
    "godot-movie-renderer": "Best 3D + 2D HUD",
    "typst-diagram-video": "Crispest Text & Math",
    "manimgx-animator": "Best Math Explainer",
    "vector-rig-composer": "Best Lottie & Rigs",
    "taichi-physics-reel": "Best GPU Physics",
    "blender-bpy-studio": "Studio 3D Reveals",
    "hyperframes-video": "Best HTML/GSAP DX",
}

SHORT_LABELS: dict[str, str] = {
    "vello-dsl-video": "vello-dsl",
    "shader-takumi-hybrid": "Shader + Takumi + Skia",
    "vello-vector-engine": "Vello Rust",
    "godot-movie-renderer": "Godot 4.8",
    "pixijs-motion": "PixiJS v8 WebGPU",
    "typst-diagram-video": "Typst 0.15",
    "manimgx-animator": "ManimGX",
    "vector-rig-composer": "ThorVG Lottie",
    "web3d-motion-studio": "Babylon.js 9",
    "skia-webcodecs-video": "Skia + WebCodecs",
    "taichi-physics-reel": "Taichi CUDA",
    "blender-bpy-studio": "Blender 5.3",
    "motion-canvas-explainer": "Motion Canvas",
    "hyperframes-video": "HyperFrames",
    "moderngl-shader-fx": "ModernGL GLSL",
    "revideo-studio": "Revideo",
    "takumi-kinetic-type": "Takumi Rust",
    "manim-ce-explainer": "Manim CE",
}


def parse_readme_table(readme_text: str) -> list[dict]:
    rows: list[dict] = []
    for line in readme_text.splitlines():
        if not (line.startswith("| **") and "skills/" in line):
            continue
        cols = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cols) < 7:
            continue
        m_slug = re.search(r"\[`([^`]+)`\]\(skills/[^)]+\)", cols[1])
        if not m_slug:
            continue
        slug = m_slug.group(1)
        rank = int(re.sub(r"\D", "", cols[0]))
        stack_summary = cols[2].strip()
        time_s = float(re.search(r"([\d.]+)", cols[3]).group(1))
        size_mb = float(re.search(r"([\d.]+)", cols[4]).group(1))
        score = float(re.search(r"([\d.]+)", cols[5]).group(1))
        license_str = cols[6].replace("`", "").strip()
        rows.append(
            {
                "slug": slug,
                "rank": rank,
                "stackSummary": stack_summary,
                "renderSeconds": round(time_s, 2),
                "sizeMb": round(size_mb, 2),
                "score": round(score, 2),
                "license": license_str,
            }
        )
    rows.sort(key=lambda r: r["rank"])
    return rows


def parse_frontmatter(text: str) -> dict[str, str]:
    if not text.startswith("---\n"):
        return {}
    end = text.find("\n---\n", 4)
    if end == -1:
        return {}
    fm: dict[str, str] = {}
    for line in text[4:end].splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            fm[k.strip()] = v.strip()
    return fm


def parse_section_bullets(text: str, heading: str) -> list[str]:
    pat = rf"##\s+{re.escape(heading)}\s*\n(.*?)(?=\n##\s|\Z)"
    m = re.search(pat, text, flags=re.DOTALL)
    if not m:
        return []
    bullets = []
    for line in m.group(1).splitlines():
        s = line.strip()
        if s.startswith("- "):
            bullets.append(s[2:].strip())
    return bullets


def parse_section_text(text: str, heading: str) -> str:
    pat = rf"##\s+{re.escape(heading)}\s*\n(.*?)(?=\n##\s|\Z)"
    m = re.search(pat, text, flags=re.DOTALL)
    if not m:
        return ""
    return " ".join(line.strip() for line in m.group(1).splitlines() if line.strip())


def build_catalog() -> dict:
    readme_text = README_PATH.read_text(encoding="utf-8").replace("\r\n", "\n")
    rows = parse_readme_table(readme_text)
    if not rows:
        raise RuntimeError("Could not parse catalog table from README.md")

    skills = []
    for row in rows:
        slug = row["slug"]
        skill_dir = SKILLS_DIR / slug
        md_path = skill_dir / "SKILL.md"
        if not md_path.exists():
            raise RuntimeError(f"Missing SKILL.md for {slug}")
        md = md_path.read_text(encoding="utf-8").replace("\r\n", "\n")
        fm = parse_frontmatter(md)

        m_cat = re.search(r"\*\*Category\*\*:\s*([^·\n]+)", md)
        raw_category = m_cat.group(1).strip() if m_cat else GROUP_BY_SLUG.get(slug, "Other")

        pinned_line = parse_section_text(md, "Pinned Stack")
        pinned = [p.strip().strip("`") for p in re.split(r",\s*", pinned_line) if p.strip().strip("`")]

        video_rel = f"media/videos/{slug}.mp4"
        poster_rel = f"media/posters/{slug}.jpg"
        sheet_rel = f"media/sheets/{slug}.png"
        has_media = (
            (DOCS_DIR / video_rel).exists()
            and (DOCS_DIR / poster_rel).exists()
            and (DOCS_DIR / sheet_rel).exists()
        )

        skills.append(
            {
                "slug": slug,
                "rank": row["rank"],
                "title": SHORT_LABELS.get(slug, slug),
                "stackSummary": row["stackSummary"],
                "group": GROUP_BY_SLUG.get(slug, "Other"),
                "categoryDetail": raw_category,
                "score": row["score"],
                "renderSeconds": row["renderSeconds"],
                "fpsEndToEnd": round(300.0 / row["renderSeconds"], 1),
                "sizeMb": row["sizeMb"],
                "license": row["license"],
                "isGpl": "GPL" in row["license"].upper(),
                "version": fm.get("version", "1.0.0"),
                "description": fm.get("description", ""),
                "useCase": parse_section_text(md, "When to Use This Skill"),
                "prerequisites": parse_section_bullets(md, "Prerequisites"),
                "pinnedStack": pinned,
                "strengths": parse_section_bullets(md, "Strengths"),
                "tradeoffs": parse_section_bullets(md, "Tradeoffs / Watchouts"),
                "recommendedFor": RECOMMENDED_BADGE.get(slug),
                "supportsLint": slug == "vello-dsl-video",
                "hasMedia": has_media,
                "videoUrl": video_rel,
                "posterUrl": poster_rel,
                "sheetUrl": sheet_rel,
                "skillMdUrl": f"{REPO_URL}/blob/main/skills/{slug}/SKILL.md",
                "cheatsheetUrl": f"{REPO_URL}/blob/main/skills/{slug}/references/cheatsheet.md",
                "examplesUrl": f"{REPO_URL}/tree/main/skills/{slug}/examples",
                "folderUrl": f"{REPO_URL}/tree/main/skills/{slug}",
            }
        )

    fastest_s = min(s["renderSeconds"] for s in skills)
    smallest_mb = min(s["sizeMb"] for s in skills)
    total_video_mb = round(sum(s["sizeMb"] for s in skills), 2)

    return {
        "name": "OpenVideoEngine",
        "version": "1.0.0",
        "repo": "rutvij2811/OpenVideoEngine",
        "repoUrl": REPO_URL,
        "pagesUrl": PAGES_URL,
        "releasesUrl": f"{REPO_URL}/releases",
        "totalSkills": len(skills),
        "fastestRenderSeconds": fastest_s,
        "smallestMp4Mb": smallest_mb,
        "totalVideoMb": total_video_mb,
        "benchmarkSpec": {
            "resolution": "1080×1920 (9:16)",
            "fps": 30,
            "durationSeconds": 10.0,
            "frames": 300,
            "videoCodec": "H.264 (yuv420p, +faststart)",
            "audioCodec": "AAC 48 kHz Stereo",
            "hardware": "Windows 11 · Intel i7-13620H · 16 GB RAM · NVIDIA RTX 4060 Laptop GPU · FFmpeg 8.0",
        },
        "beats": [
            {"id": 1, "label": "Title Reveal", "start": 0.0, "end": 2.0, "desc": "Kinetic title reveal, animated rings/glow, and badge"},
            {"id": 2, "label": "Robot Mascot", "start": 2.0, "end": 4.5, "desc": "Articulated waving mascot, blinking eyes, caption pill"},
            {"id": 3, "label": "Data Pipeline", "start": 4.5, "end": 7.5, "desc": "3-node streaming pipeline, 0 → 1,280 counter, rising bars"},
            {"id": 4, "label": "End Card", "start": 7.5, "end": 10.0, "desc": "Layered glass card, specular sweep, clean fade-out"},
        ],
        "weights": [
            {"name": "Visual Polish", "pct": 20},
            {"name": "Motion Smoothness", "pct": 15},
            {"name": "Text Crispness", "pct": 15},
            {"name": "AI Authoring Speed", "pct": 15},
            {"name": "Render Speed", "pct": 15},
            {"name": "Determinism", "pct": 10},
            {"name": "Richness & Extensibility", "pct": 5},
            {"name": "Skill Portability", "pct": 5},
        ],
        "skills": skills,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate docs/data/skills.json catalog.")
    parser.add_argument("--check", action="store_true", help="Fail if docs/data/skills.json is out of date.")
    args = parser.parse_args()

    payload = json.dumps(build_catalog(), indent=2, ensure_ascii=False) + "\n"
    if args.check:
        if not OUT_PATH.exists():
            print("ERROR: docs/data/skills.json does not exist. Run: python scripts/build_catalog.py", file=sys.stderr)
            return 1
        existing = OUT_PATH.read_text(encoding="utf-8")
        if existing != payload:
            print("ERROR: docs/data/skills.json is stale. Run: python scripts/build_catalog.py", file=sys.stderr)
            return 1
        print("OK: docs/data/skills.json is up to date.")
        return 0

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(payload, encoding="utf-8", newline="\n")
    print(f"Wrote {OUT_PATH.relative_to(ROOT)} ({len(payload)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

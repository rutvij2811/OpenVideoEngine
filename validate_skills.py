#!/usr/bin/env python3
"""Validate all skill bundles, metadata sync, catalog freshness, and docs for OpenVideoEngine."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SKILLS_DIR = ROOT / "skills"
README_PATH = ROOT / "README.md"
DOCS_DIR = ROOT / "docs"
CATALOG_SCRIPT = ROOT / "scripts" / "build_catalog.py"

REQUIRED_FILES = [
    "SKILL.md",
    "scripts/setup.ps1",
    "scripts/render.ps1",
    "scripts/setup.sh",
    "scripts/render.sh",
    "scripts/verify.py",
    "scripts/gen_audio.py",
    "references/cheatsheet.md",
]
REQUIRED_DIRS = ["templates", "examples"]
FORBIDDEN_PATTERNS = [
    (re.compile(r"E:\\Antigravity", re.IGNORECASE), "hardcoded E:\\Antigravity path"),
    (re.compile(r"E:/Antigravity", re.IGNORECASE), "hardcoded E:/Antigravity path"),
    (re.compile(r"C:\\Users\\rutvi", re.IGNORECASE), "hardcoded user home path"),
    (re.compile(r"C:/Users/rutvi", re.IGNORECASE), "hardcoded user home path"),
    (re.compile(r"videoEngine-tools", re.IGNORECASE), "hardcoded videoEngine-tools dir"),
    (re.compile(r"F:\\\\?videoEngine", re.IGNORECASE), "hardcoded F:\\ drive path"),
    (re.compile(r"r['\"]<VE_TOOLS_ROOT>", re.IGNORECASE), "unreplaced <VE_TOOLS_ROOT> path in code"),
]
DOC_JARGON_PATTERNS = [
    (re.compile(r"(?i)\bsprint\s*\d+\b"), "internal Sprint label"),
    (re.compile(r"(?i)\bS\d{1,2}\s*[-–]\s*S\d{1,2}\b"), "internal sprint range label"),
    (re.compile(r"(?i)\bverify_render\.py\b"), "stale verify_render.py reference"),
    (re.compile(r"(?i)\bcanary_beats\.wav\b"), "stale canary_beats.wav reference"),
    (re.compile(r"(?i)engines[\\/][a-z0-9-]+"), "stale internal engines/ path"),
    (re.compile(r"(?i)custom-engine-blueprint\.md"), "broken internal blueprint link"),
    (re.compile(r"(?i)\bcustom-engine-poc\b"), "stale internal custom-engine-poc name"),
]


def check_frontmatter(text: str) -> list[str]:
    errs = []
    if not text.startswith("---\n"):
        return ["missing YAML frontmatter opening ---"]
    end = text.find("\n---\n", 4)
    if end == -1:
        return ["missing YAML frontmatter closing ---"]
    fm = text[4:end]
    for key in ("name:", "description:", "version:", "license:"):
        if key not in fm:
            errs.append(f"frontmatter missing '{key[:-1]}'")
    return errs


def parse_readme_metrics() -> dict[str, dict[str, str]]:
    text = README_PATH.read_text(encoding="utf-8").replace("\r\n", "\n")
    metrics: dict[str, dict[str, str]] = {}
    for line in text.splitlines():
        if not (line.startswith("| **") and "skills/" in line):
            continue
        cols = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cols) < 7:
            continue
        m_slug = re.search(r"\[`([^`]+)`\]\(skills/[^)]+\)", cols[1])
        if not m_slug:
            continue
        slug = m_slug.group(1)
        metrics[slug] = {
            "time": re.sub(r"\*", "", cols[3]).strip(),
            "size": re.sub(r"\*", "", cols[4]).strip(),
            "score": re.search(r"([\d.]+)", cols[5]).group(1),
        }
    return metrics


def check_relative_links(md_path: Path) -> list[str]:
    errs = []
    text = md_path.read_text(encoding="utf-8").replace("\r\n", "\n")
    # Strip fenced code blocks before scanning Markdown links
    text_no_code = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
    for m in re.finditer(r"\[[^\]]+\]\(([^)]+)\)", text_no_code):
        target = m.group(1).strip()
        if target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        rel = target.split("#", 1)[0]
        if not rel:
            continue
        if not (md_path.parent / rel).exists():
            errs.append(f"{md_path.relative_to(ROOT)}: broken relative link '{target}'")
    return errs


def main() -> int:
    if not SKILLS_DIR.is_dir():
        print("ERROR: missing skills/ directory", file=sys.stderr)
        return 1
    skill_dirs = sorted(d for d in SKILLS_DIR.iterdir() if d.is_dir() and (d / "SKILL.md").exists())
    if not skill_dirs:
        print("ERROR: no skill folders found under skills/", file=sys.stderr)
        return 1

    readme_metrics = parse_readme_metrics()
    total_errors = 0

    for d in skill_dirs:
        errs: list[str] = []
        for rel in REQUIRED_FILES:
            if not (d / rel).exists():
                errs.append(f"missing file: {rel}")
        for rel in REQUIRED_DIRS:
            if not (d / rel).is_dir() or not any((d / rel).iterdir()):
                errs.append(f"missing/empty dir: {rel}/")

        skill_md_path = d / "SKILL.md"
        skill_md = skill_md_path.read_text(encoding="utf-8").replace("\r\n", "\n")
        errs.extend(check_frontmatter(skill_md))

        # Check README <-> SKILL.md <-> cheatsheet.md metric consistency
        rm = readme_metrics.get(d.name)
        if not rm:
            errs.append("missing from README.md catalog table")
        else:
            m_sc = re.search(r"\*\*Score\*\*:\s*\*\*([\d.]+)/5\*\*", skill_md)
            if not m_sc or m_sc.group(1) != rm["score"]:
                errs.append(f"SKILL.md score ({m_sc.group(1) if m_sc else 'missing'}) != README ({rm['score']})")

            cs_path = d / "references" / "cheatsheet.md"
            if cs_path.exists():
                cs_text = cs_path.read_text(encoding="utf-8").replace("\r\n", "\n")
                m_cs = re.search(r"Score\s*\*\*`([\d.]+)/5`\*\*", cs_text)
                if not m_cs or m_cs.group(1) != rm["score"]:
                    errs.append(f"cheatsheet.md score ({m_cs.group(1) if m_cs else 'missing'}) != README ({rm['score']})")

        # Enforce LF endings on all .sh files
        for sh in d.rglob("*.sh"):
            if b"\r\n" in sh.read_bytes():
                errs.append(f"{sh.relative_to(d)}: CRLF line endings (must be LF)")

        # Check all text files for leaked local paths
        for f in d.rglob("*"):
            if f.is_file() and f.suffix.lower() in {".md", ".py", ".mjs", ".js", ".ts", ".rs", ".json", ".toml", ".ps1", ".sh", ".gd", ".typ", ".html"}:
                if any(part in {"node_modules", ".venv", "__pycache__", "target"} for part in f.parts):
                    continue
                content = f.read_text(encoding="utf-8", errors="ignore")
                for rx, label in FORBIDDEN_PATTERNS:
                    if rx.search(content):
                        errs.append(f"{f.relative_to(d)}: {label}")
                if f.name in {"SKILL.md", "cheatsheet.md"}:
                    for rx, label in DOC_JARGON_PATTERNS:
                        if rx.search(content):
                            errs.append(f"{f.relative_to(d)}: {label}")

        status = "PASS" if not errs else f"FAIL ({len(errs)})"
        print(f"  [{status}] {d.name}")
        for e in errs:
            print(f"         - {e}")
        total_errors += len(errs)

    # Root-level checks
    root_errs: list[str] = []
    root_install_sh = ROOT / "install.sh"
    if root_install_sh.exists() and b"\r\n" in root_install_sh.read_bytes():
        root_errs.append("install.sh: CRLF line endings (must be LF)")

    for doc in (README_PATH, ROOT / "CONTRIBUTING.md"):
        if doc.exists():
            root_errs.extend(check_relative_links(doc))

    # Catalog freshness & staged media check (when docs/data/skills.json exists)
    if (DOCS_DIR / "data" / "skills.json").exists() and CATALOG_SCRIPT.exists():
        res = subprocess.run([sys.executable, str(CATALOG_SCRIPT), "--check"], capture_output=True, text=True)
        if res.returncode != 0:
            root_errs.append((res.stderr or res.stdout).strip())

        for slug in sorted(readme_metrics):
            for rel in (f"media/videos/{slug}.mp4", f"media/posters/{slug}.jpg", f"media/sheets/{slug}.png"):
                if not (DOCS_DIR / rel).exists():
                    root_errs.append(f"docs/{rel}: missing showcase media asset")

    if root_errs:
        print("  [FAIL] repo-checks")
        for e in root_errs:
            print(f"         - {e}")
        total_errors += len(root_errs)
    else:
        print("  [PASS] repo-checks (LF, links, catalog sync, media)")

    print(f"\nValidated {len(skill_dirs)} skills | errors={total_errors}")
    return 1 if total_errors else 0


if __name__ == "__main__":
    raise SystemExit(main())

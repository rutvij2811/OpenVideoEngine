#!/usr/bin/env python3
"""Validate all skill bundles under skills/ for OpenVideoEngine open-source readiness."""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SKILLS_DIR = ROOT / "skills"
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


def main() -> int:
    if not SKILLS_DIR.is_dir():
        print("ERROR: missing skills/ directory", file=sys.stderr)
        return 1
    skill_dirs = sorted(d for d in SKILLS_DIR.iterdir() if d.is_dir() and (d / "SKILL.md").exists())
    if not skill_dirs:
        print("ERROR: no skill folders found under skills/", file=sys.stderr)
        return 1

    total_errors = 0
    for d in skill_dirs:
        errs = []
        for rel in REQUIRED_FILES:
            if not (d / rel).exists():
                errs.append(f"missing file: {rel}")
        for rel in REQUIRED_DIRS:
            if not (d / rel).is_dir() or not any((d / rel).iterdir()):
                errs.append(f"missing/empty dir: {rel}/")

        errs.extend(check_frontmatter((d / "SKILL.md").read_text(encoding="utf-8")))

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

        status = "PASS" if not errs else f"FAIL ({len(errs)})"
        print(f"  [{status}] {d.name}")
        for e in errs:
            print(f"         - {e}")
        total_errors += len(errs)

    print(f"\nValidated {len(skill_dirs)} skills | errors={total_errors}")
    return 1 if total_errors else 0


if __name__ == "__main__":
    raise SystemExit(main())

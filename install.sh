#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILLS_ROOT="${REPO_ROOT}/skills"
TARGET="${HOME}/.agents/skills"
INSTALL_ALL=0
SKILL=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --all) INSTALL_ALL=1; shift ;;
    --skill) SKILL="$2"; shift 2 ;;
    --target) TARGET="$2"; shift 2 ;;
    *) echo "Unknown flag: $1" >&2; exit 1 ;;
  esac
done

if [[ "$INSTALL_ALL" -eq 0 && -z "$SKILL" ]]; then
  echo "Available OpenVideoEngine skills:"
  for d in "$SKILLS_ROOT"/*/; do
    [[ -f "${d}SKILL.md" ]] && echo "  - $(basename "$d")"
  done
  echo ""
  echo "Usage: ./install.sh --skill <name> [--target <dir>]  OR  ./install.sh --all [--target <dir>]"
  exit 0
fi

mkdir -p "$TARGET"
if [[ "$INSTALL_ALL" -eq 1 ]]; then
  for d in "$SKILLS_ROOT"/*/; do
    if [[ -f "${d}SKILL.md" ]]; then
      name="$(basename "$d")"
      rm -rf "${TARGET:?}/$name"
      cp -R "$d" "${TARGET}/$name"
      echo "Installed $name -> ${TARGET}/$name"
    fi
  done
else
  src="${SKILLS_ROOT}/${SKILL}"
  [[ -f "${src}/SKILL.md" ]] || { echo "Skill not found: $SKILL" >&2; exit 1; }
  rm -rf "${TARGET:?}/$SKILL"
  cp -R "$src" "${TARGET}/$SKILL"
  echo "Installed $SKILL -> ${TARGET}/$SKILL"
fi

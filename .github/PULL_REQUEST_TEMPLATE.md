## Summary
<!-- Briefly describe what this PR adds, fixes, or improves. -->

## Affected Area
- [ ] Skill bundle(s) under `skills/`
- [ ] GitHub Pages showcase (`docs/`)
- [ ] Documentation (`README.md`, `CONTRIBUTING.md`, `CHANGELOG.md`)
- [ ] Tooling / CI (`scripts/`, `validate_skills.py`, `.github/`)

## Checklist
- [ ] No hardcoded local paths (`C:\Users\...`, secondary drive letters, etc.)
- [ ] All `.sh` scripts use LF line endings
- [ ] If benchmark numbers or skill metadata changed, `README.md` and `SKILL.md` / `cheatsheet.md` match
- [ ] Ran `python scripts/build_catalog.py` (if skill metadata or media changed)
- [ ] Ran `python validate_skills.py` with `errors=0`

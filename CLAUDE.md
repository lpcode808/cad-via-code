# CLAUDE.md

`AGENTS.md` is the canonical project instruction file for this repository. Read it first, then `README.md`, `CONTRIBUTING.md`, and `appendix.md`.

Key checks before calling work done:

```sh
python3 site/check_sync.py --code-only
python3 -m pytest -q tests
python3 site/check_sync.py
python3 site/build_site.py
python3 site/test_shortcuts.py
```

`.github/workflows/checks.yml` enforces both the `code` and `site` jobs on pull requests and pushes to `main`, while `.github/workflows/pages.yml` runs the `site` checks before GitHub Pages deployment.

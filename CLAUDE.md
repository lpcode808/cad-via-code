# CLAUDE.md

`AGENTS.md` is the canonical project instruction file for this repository. Read it first, then `README.md`, `CONTRIBUTING.md`, and `appendix.md`.

Key checks before calling work done:

```sh
python3 site/check_sync.py
python3 site/build_site.py
python3 site/test_shortcuts.py
```

All three are enforced in `.github/workflows/pages.yml` prior to GitHub Pages deployment.

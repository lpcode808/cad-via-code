# cad-via-code — agent notes

Read `README.md`, `CONTRIBUTING.md`, and `appendix.md` before editing lessons or site code.

## Role in the 4-repo CAD suite (keep separate)

- **`cad-via-code` (this repo, public):** IP-scrubbed code-first CAD playbook and agent lookup KB (code: MIT; text: CC BY 4.0).
- **`CAD-in-the-Cloud` (private repo, public Pages):** archival R&D log of 27+ real agentic CAD/3D-printing builds and process videos.
- **`CAD-History` (public):** foundational K–12 curve math explorable.
- **`CAD-Intuition-Gym` (public):** interactive GUI parametric modeling judgment transferring to Onshape.

### Lab → Textbook graduation rule

Messy builds, raw chat timelines, project stories, renders, and videos live in private `CAD-in-the-Cloud`. Only **anonymized, generalizable rules** with confidence tags graduate into `lessons.json` here. Never copy personal names, school names, private project names, character/franchise IP, or raw transcripts into this repo.

## Single-source-of-truth & sync rules

- **`lessons.json` is canonical** for the 189 notes (`id`, `stage`, `tool`, `conf`, `instruction`, `why`, `tested_on`).
- Keep `guide/01..09-*.md` and `tools/*.md` strictly synced with `lessons.json` (instruction + confidence tag + metadata).
- Keep `for-humans.md` byte-identical to `README.md`'s `<!-- for-humans:start -->` … `<!-- for-humans:end -->` block.
- `site/build_site.py` generates HTML stage/tool pages directly from `lessons.json` (`guide/0N-*.md` → `guide/N-*.html`) and rewrites `guide/0N-*.md` and `tools/*.md` links via `fix_md_links()`.
- Self-hosted OFL fonts live in `site/fonts/` — keep the built site zero-CDN / offline-ready.
- Repo-local keyboard-navigation skill lives in `.agents/skills/interaction-shortcuts/`.

## Epistemic & safety rules

- Every note carries a confidence tag: `confirmed`, `tentative`, or `contested` (plus `claimed` in `tested_on` when a number came from assistant prose rather than inspected tool output).
- When sources disagree, keep both sides in `appendix.md` as `contested` instead of deleting the original note.
- Never claim a mesh-checked or sliced part was physically printed.
- **Agents never start a print.** A person decides to print.

## Verification & CI

Run before committing:

```sh
python3 site/check_sync.py             # lessons.json ↔ guide/0*.md ↔ tools/*.md, for-humans.md, embedded scripts, link rewrites
python3 site/check_sync.py --code-only # code/docs sync without markdown package
python3 -m pytest -q tests             # tests/test_code.py + tests/test_matrix.py (check_stl.py, find_holes.py, sample scripts)
python3 site/build_site.py             # builds 31 pages into site/_site/
python3 site/test_shortcuts.py         # validates search anchors + Playwright keyboard/mobile UI
```

- `.github/workflows/checks.yml` runs `check_sync.py --code-only`, `pytest -q tests`, `check_sync.py`, `build_site.py`, and `test_shortcuts.py` on PRs and pushes to `main`.
- `.github/workflows/pages.yml` deploys `site/_site` to `https://lpcode808.github.io/cad-via-code/`.

## Open work

- Hardware-only: printed friction-fit dovetail clearance gauge plate (`appendix.md` #7) and other single-printer clearance calibrations.
- Optional render check: shader-vs-geometry bevel comparison on one part (`appendix.md` #12).
- Completed (Dec 2026): end-to-end validation of `prompts/01-prompt-card.md` (mesh-checked and rendered, not printed) and the 3-part `CadQuery 2.8.0` vs. `build123d 0.15.0` pass-rate test (`appendix.md` #1).

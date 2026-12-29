#!/usr/bin/env python3
"""Verify lessons.json stays in sync with guide/0*.md, tools/*.md, README.md, the scripts in code/, and build_site.py link rewriting.
--code-only skips the link-rewrite part, which needs the markdown package."""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
LESSONS = json.loads((ROOT / "lessons.json").read_text())
BYID = {item["id"]: item for item in LESSONS}

LINE_RE = re.compile(r"^- \*\*(.+)\*\* `\[(confirmed|tentative|contested)\]` \((L\d{2,3})\)$")


def parse_md_lessons(paths):
    found = {}
    for p in paths:
        for line in p.read_text().splitlines():
            m = LINE_RE.match(line.strip())
            if m:
                ins, conf, lid = m.group(1), m.group(2), m.group(3)
                assert lid not in found, f"Duplicate {lid} in {p}"
                found[lid] = (ins, conf, p.name)
    return found


def check_code_blocks():
    """A python block in the docs that starts like a script in code/ must equal that script."""
    scripts = {p.read_text().splitlines()[0]: p for p in sorted((ROOT / "code").rglob("*.py"))}
    n = 0
    for name in ["README.md", "for-humans.md", "recipes.md", "under-the-hood.md"]:
        for block in re.findall(r"```python\n(.*?)\n```", (ROOT / name).read_text(), re.S):
            p = scripts.get(block.splitlines()[0])
            if p:
                assert block.strip() == p.read_text().strip(), f"{name}: the copy of {p.relative_to(ROOT)} has drifted"
                n += 1
    assert n >= 6, f"expected at least 6 embedded scripts, found {n}"
    return n


def main():
    guide_files = sorted((ROOT / "guide").glob("0[1-9]-*.md"))
    tool_files = sorted((ROOT / "tools").glob("*.md"))

    for label, files in [("guide/0*.md", guide_files), ("tools/*.md", tool_files)]:
        parsed = parse_md_lessons(files)
        missing = sorted(set(BYID) - set(parsed))
        extra = sorted(set(parsed) - set(BYID))
        assert not missing, f"{label} missing lessons: {missing}"
        assert not extra, f"{label} has extra lessons not in lessons.json: {extra}"
        for lid, item in BYID.items():
            ins, conf, fname = parsed[lid]
            assert ins == item["instruction"], f"{label} ({fname}) {lid} instruction drift:\n  md:   {ins}\n  json: {item['instruction']}"
            assert conf == item["conf"], f"{label} ({fname}) {lid} conf drift: {conf} != {item['conf']}"

    readme = (ROOT / "README.md").read_text()
    m = re.search(r"<!-- for-humans:start -->\n(.*?)\n<!-- for-humans:end -->", readme, re.S)
    assert m, "README.md missing for-humans markers"
    for_humans = (ROOT / "for-humans.md").read_text().strip()
    assert m.group(1).strip() == for_humans, "README.md for-humans block drifted from for-humans.md"

    blocks = check_code_blocks()
    for lid, item in BYID.items():
        for label, files in [("guide", guide_files), ("tools", tool_files)]:
            text = next(p.read_text() for p in files if f"({lid})\n" in p.read_text())
            assert item["why"] in text and item["tested_on"] in text, f"{label}: {lid} why or tested_on drift"
    if "--code-only" in sys.argv:
        print(f"PASS: {len(BYID)} lessons and {blocks} embedded scripts in sync")
        return

    sys.path.insert(0, str(ROOT / "site"))
    import build_site
    assert build_site.fix_md_links('<a href="guide/01-plan-the-part.md#L01">x</a>') == '<a href="guide/1-plan-the-part.html#L01">x</a>'
    assert build_site.fix_md_links('<a href="../guide/04-check-the-mesh.md">x</a>') == '<a href="../guide/4-check-the-mesh.html">x</a>'
    assert build_site.fix_md_links('<a href="assets/figures/">x</a>') == '<a href="https://github.com/lpcode808/cad-via-code/tree/main/assets/figures">x</a>'
    assert build_site.fix_md_links('<a href="tools/blender.md">x</a>') == '<a href="tools/blender.html">x</a>'
    assert build_site.fix_md_links('<a href="../tools/mesh.md#L77">x</a>') == '<a href="../tools/mesh.html#L77">x</a>'

    print(f"PASS: {len(BYID)} lessons synced across lessons.json, guide/0*.md, tools/*.md; for-humans.md matches README.md; link rewrites ok")


if __name__ == "__main__":
    main()

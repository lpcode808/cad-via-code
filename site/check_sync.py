#!/usr/bin/env python3
"""Verify lessons.json stays in sync with guide/0*.md, tools/*.md, README.md, and build_site.py link rewriting."""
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

    sys.path.insert(0, str(ROOT / "site"))
    import build_site
    assert build_site.fix_md_links('<a href="guide/01-plan-the-part.md#L01">x</a>') == '<a href="guide/1-plan-the-part.html#L01">x</a>'
    assert build_site.fix_md_links('<a href="../guide/04-check-the-mesh.md">x</a>') == '<a href="../guide/4-check-the-mesh.html">x</a>'
    assert build_site.fix_md_links('<a href="tools/blender.md">x</a>') == '<a href="tools/blender.html">x</a>'
    assert build_site.fix_md_links('<a href="../tools/mesh.md#L77">x</a>') == '<a href="../tools/mesh.html#L77">x</a>'

    print(f"PASS: {len(BYID)} lessons synced across lessons.json, guide/0*.md, tools/*.md; for-humans.md matches README.md; link rewrites ok")


if __name__ == "__main__":
    main()

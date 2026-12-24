"""Check an exported STL or 3MF before slicing. It opens the file, not the model in memory.
Install: python -m pip install trimesh numpy scipy networkx lxml
Run:     python check_stl.py part_v1.stl --size 40 20 8
         python check_stl.py part_v1.stl --size 40 20 8 --volume 6173.8 --bodies 1
Units are millimetres. Exit code 0 means every check that ran has passed."""
import argparse
import sys
from pathlib import Path
import numpy as np
import trimesh

NOT_CHECKED = "wall thickness, overhangs, clearance between parts, strength"


def unit_hint(measured, target):
    """Name the usual unit mix-ups when every axis is off by the same factor."""
    ratio = np.sort(measured) / np.sort(target)
    for factor, why in ((25.4, "converted to mm once too often"), (1 / 25.4, "modelled in inches"), (10, "10 times too big: cm and mm"),
                        (0.1, "10 times too small: cm and mm"), (1000, "metres and mm"), (0.001, "metres and mm")):
        if np.allclose(ratio, factor, rtol=0.02):
            return f"  hint: every side is {factor:.4g} times the target ({why})"
    return ""


def check(path, size=None, bodies=1, volume=None, tol=0.05, volume_pct=0.5):
    """Return rows of (name, target, measured, ok). ok is None when there was no target to compare with."""
    try:
        m = trimesh.load(path, force="mesh")
    except Exception as e:                      # a STEP file or half a download each raise something different
        return [("file opens as a mesh", "STL or 3MF", f"no ({type(e).__name__}). Export or download it again", False)]
    if len(m.faces) == 0:
        return [("file has triangles", ">0", 0, False)]
    # repair=False: only count the pieces. The default tries to fill holes, which crashes on an open mesh without networkx.
    pieces = len(m.split(only_watertight=False, repair=False))
    rows = [("watertight", True, bool(m.is_watertight), bool(m.is_watertight)),
            ("winding consistent", True, bool(m.is_winding_consistent), bool(m.is_winding_consistent)),
            ("is a solid volume", True, bool(m.is_volume), bool(m.is_volume)),
            ("body count", bodies, pieces, pieces == bodies),
            ("sits on the bed (min z)", 0.0, round(float(m.bounds[0][2]), 3), abs(float(m.bounds[0][2])) < 1e-3)]
    ext = m.extents
    ok = None if size is None else bool(np.all(np.abs(ext - size) <= tol))
    rows.append(("size X Y Z", size and [float(s) for s in size], [round(float(e), 2) for e in ext], ok))
    if ok is False:
        rows[-1] = (*rows[-1][:2], f"{rows[-1][2]}{unit_hint(ext, np.array(size, float))}", ok)
    v = float(m.volume) if m.is_volume else None
    ok = None if volume is None else v is not None and abs(v - volume) <= volume * volume_pct / 100
    rows.append(("volume mm3", volume, "n/a, not a closed solid" if v is None else round(v, 1), ok))
    return rows


def main(argv=None):
    a = argparse.ArgumentParser(description="Check an exported mesh before slicing.")
    a.add_argument("file", type=Path)
    a.add_argument("--size", nargs=3, type=float, metavar=("X", "Y", "Z"), help="target size from the brief, mm")
    a.add_argument("--bodies", type=int, default=1, help="how many separate pieces you expect (default 1)")
    a.add_argument("--volume", type=float, help="expected volume in mm3, worked out by hand")
    a.add_argument("--tol", type=float, default=0.05, help="allowed size error in mm (default 0.05)")
    a.add_argument("--volume-pct", type=float, default=0.5, help="allowed volume error in percent (default 0.5)")
    o = a.parse_args(argv)
    if not o.file.exists():
        a.error(f"no such file: {o.file}")
    rows = check(o.file, o.size, o.bodies, o.volume, o.tol, o.volume_pct)
    for name, target, measured, ok in rows:
        print(f"{'SKIP' if ok is None else 'PASS' if ok else 'FAIL'} {name:26} target {target}  measured {measured}")
    skipped = [r[0] for r in rows if r[3] is None]
    if skipped:
        print("No target given for:", ", ".join(skipped))
    print("Not checked here:", NOT_CHECKED)
    return 0 if all(r[3] is not False for r in rows) else 1


if __name__ == "__main__":
    sys.exit(main())

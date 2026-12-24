"""Check an exported STL or 3MF before slicing. It opens the file, not the model in memory.
Install: python -m pip install trimesh numpy scipy networkx lxml
Run:     python check_stl.py part_v1.stl --size 40 20 8
         python check_stl.py part_v1.stl --size 40 20 8 --volume 6173.8 --hole 6 0 0
--hole is WIDTH X Y for a round hole that goes right through. Add a DEPTH if it stops: --hole 6 0 0 5 is 5 mm deep from the top,
--hole 6 0 0 -5 is 5 mm up from the bottom. Repeat it for each hole. X and Y are the hole's centre in the file, as in your script.
Units are millimetres. Exit code 0 means every check that ran has passed."""
import argparse
import sys
from pathlib import Path
import numpy as np
import trimesh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

NOT_CHECKED = "wall thickness, overhangs, clearance between parts, strength"


def unit_hint(measured, target):
    """Name the usual unit mix-ups when every axis is off by the same factor."""
    ratio = np.sort(measured) / np.sort(target)
    for factor, why in ((25.4, "converted to mm once too often"), (1 / 25.4, "modelled in inches"), (10, "10 times too big: cm and mm"),
                        (0.1, "10 times too small: cm and mm"), (1000, "metres and mm"), (0.001, "metres and mm")):
        if np.allclose(ratio, factor, rtol=0.02):
            return f"  hint: every side is {factor:.4g} times the target ({why})"
    return ""


def pinched_points(m):
    """Count points where the surface only touches itself. Around a normal corner the triangles make one ring; at a pinch, two."""
    corner = [[pair * 3 + (m.faces[pair] == edge[:, None]).argmax(axis=1) for pair in m.face_adjacency.T] for edge in m.face_adjacency_edges.T]
    a, b = np.hstack(corner)
    n = m.faces.size
    rings = connected_components(coo_matrix((np.ones(len(a)), (a, b)), shape=(n, n)), directed=False)[0]
    return int(rings - len(np.unique(m.faces)))


def curve_loss(m):
    """A curve in an STL is a row of flat strips, so a disc loses a little volume and a hole gains it.
    Returns (net loss, total size of the effect) for fine curves, the same for every bend, and the volume of the round shapes. mm3."""
    edge = np.linalg.norm(np.diff(m.vertices[m.face_adjacency_edges], axis=1)[:, 0], axis=1)
    bend = m.face_adjacency_angles
    strip = 2 * m.area_faces[m.face_adjacency].mean(axis=1) / np.maximum(edge, 1e-9)
    loss = np.where((bend > 1e-4) & (bend < 0.55), edge * strip**2 * bend / 12, 0)
    fine = np.where(strip * bend / 8 < 0.1, loss, 0)                        # a bigger step is a shallow roof, or a curve cut coarsely
    sign = np.where(m.face_adjacency_convex, 1, -1)
    round_part = (6 * fine / np.maximum(bend, 1e-4) ** 2).sum()
    return (fine @ sign, fine.sum()), (loss @ sign, loss.sum()), round_part


def volume_row(m, target, pct):
    """With pct, allow that share of the volume. Without it, allow only what flat strips on curves explain: a fixed share of a big part can hide a hole."""
    if target is None or not m.is_volume:
        v = round(float(m.volume), 1) if m.is_volume else "n/a, not a closed solid"
        return ("volume mm3", target, v, None if target is None else False)
    v = float(m.volume)
    off, (fine, coarse, round_part) = v - target, curve_loss(m)
    if pct is None:                                                         # the volume as it is, or with the curves filled back in
        tries = [(off, fine[1]), (off + fine[0], fine[1]), (off + coarse[0], coarse[1])]
        allowed = [min(0.005 * target, 1 + 0.25 * total + 2e-6 * target) for _, total in tries]
        ok = any(abs(o) <= a for (o, _), a in zip(tries, allowed))
        off, allowed = min((o for o, _ in tries[:2]), key=abs), allowed[0]
    else:
        allowed = target * pct / 100
        ok = abs(off) <= allowed
    if ok:
        return ("volume mm3", target, round(v, 1), True)
    hint = f"  {abs(off):.1f} mm3 too {'much' if off > 0 else 'little'}"
    if abs(off) <= allowed + 0.00055 * round_part:
        hint += ". Did you use 3.14 for pi? Try 3.1416"
    return ("volume mm3", target, f"{v:.1f}{hint}", False)


def inside(point, loop):
    a, b = loop[:-1], loop[1:]
    cross = (a[:, 1] > point[1]) != (b[:, 1] > point[1])
    a, b = a[cross], b[cross]
    return bool((point[0] < a[:, 0] + (point[1] - a[:, 1]) * (b[:, 0] - a[:, 0]) / (b[:, 1] - a[:, 1])).sum() % 2)


def outlines(m, axis, height, cuts=None):
    """Cut the part across the axis. Returns each closed outline as 2D points.
    cuts remembers outlines by height, because the holes in a plate usually share the same cuts."""
    if cuts is not None:
        if height not in cuts:
            cuts[height] = outlines(m, axis, height)
        return cuts[height]
    normal = np.eye(3)[axis]
    cut = m.section(plane_origin=normal * height, plane_normal=normal)
    flat = [i for i in range(3) if i != axis]
    return [np.asarray(loop)[:, flat] for loop in (cut.discrete if cut else []) if len(loop) > 3]


def holes_at(m, axis, height, cuts=None):
    """Every hole in one cut, as (width in both directions, centre). A hole is an outline inside an odd number of others."""
    loops = outlines(m, axis, height, cuts)
    holes = [p for i, p in enumerate(loops) if sum(inside(p[0], q) for j, q in enumerate(loops) if j != i) % 2]
    return [(np.ptp(p, axis=0), (p.min(axis=0) + p.max(axis=0)) / 2) for p in holes]


def three_cuts(m, axis):
    """Heights near the start, in the middle and near the end. The end cuts move closer if the part has a thin floor or lid."""
    level = np.unique(np.round(m.vertices[:, axis], 3))
    skin = min(0.2, (level[-1] - level[0]) * 0.05)
    return min(level[0] + skin, level[:2].mean()), (level[0] + level[-1]) / 2, max(level[-1] - skin, level[-2:].mean())


def hole_row(m, axis, target, tol, cuts):
    """Follow one round hole from end to end. Cuts between every pair of levels near it, so a thin floor or a plug cannot hide."""
    width, x, y, *depth = target
    depth, centre, r = depth[0] if depth else None, np.array([x, y], float), width / 2
    flat = [i for i in range(3) if i != axis]
    near = np.linalg.norm(m.vertices[:, flat] - centre, axis=1) < r + 1
    level = np.unique(np.round(np.append(m.vertices[near, axis], m.bounds[:, axis]), 3))
    if len(level) > 61:                                                     # a curved surface: 60 cuts are enough
        level = level[np.linspace(0, len(level) - 1, 61).astype(int)]
    ring = centre + (r + 0.2) * np.column_stack([np.cos(q := np.arange(24) * np.pi / 12), np.sin(q)])
    spans = []
    for lo, hi in zip(level[:-1], level[1:]):
        loops = outlines(m, axis, (lo + hi) / 2, cuts)
        solid = lambda p: sum(inside(p, q) for q in loops) % 2 == 1
        kind = "blocked" if solid(centre) else "air"
        for p in loops:
            if not inside(centre, p):
                continue
            mid, wide = (p.min(axis=0) + p.max(axis=0)) / 2, np.ptp(p, axis=0)
            a, step = p[:-1] - centre, np.diff(p, axis=0)
            along = np.clip(-(a * step).sum(axis=1) / np.maximum((step**2).sum(axis=1), 1e-12), 0, 1)
            clear = np.linalg.norm(a + along[:, None] * step, axis=1).min()     # nearest the wall comes to the target centre
            if sum(inside(p[0], q) for q in loops if q is not p) % 2 == 0:
                continue                                                    # the outside of something, not a hole
            if np.abs(mid - centre).max() <= tol and np.abs(wide - width).max() <= tol and np.linalg.norm(p - mid, axis=1).max() <= r + tol:
                kind = "good"
                break
            if kind == "air":
                kind = "wide" if clear >= r - tol else "tight"
        if kind == "air" and any(around := [solid(q) for q in ring]):
            kind = "open" if not all(around) else "wide"
        spans.append((kind, lo, hi))
    name = f"hole {width:g} at ({x:g}, {y:g})"
    want = "right through" if depth is None else f"{abs(depth):g} deep from the {'top' if depth > 0 else 'bottom'}"
    long = {k: sum(hi - lo for kind, lo, hi in spans if kind == k) for k in ("good", "wide", "tight", "open", "blocked")}
    clear = [(lo, hi) for kind, lo, hi in spans if kind in ("good", "wide", "open")]
    shut = [(lo, hi) for kind, lo, hi in spans if kind in ("blocked", "tight")]
    if not long["good"]:
        why = "cuts through a side" if long["open"] else "wrong width, shape or centre" if long["tight"] or long["wide"] else "no hole there"
        return name, want, why, False
    bottom, top = clear[0][0], clear[-1][1]
    plugged = [(lo, hi) for lo, hi in shut if bottom < hi and lo < top]
    if plugged:
        return name, want, f"blocked from {plugged[0][0]:.2f} to {plugged[-1][1]:.2f}", False
    if long["open"] > long["good"] + long["wide"]:
        return name, want, "cuts through a side", False
    if not shut:
        got, ok = "right through", depth is None or abs(top - bottom - abs(depth)) <= tol
    else:
        end = "top" if shut[-1][1] <= bottom else "bottom" if shut[0][0] >= top else "neither end"
        got, ok = f"{top - bottom:.2f} deep from the {end}", depth is not None and end == ("top" if depth > 0 else "bottom") and abs(top - bottom - abs(depth)) <= tol
    return name, want, got, bool(ok)


def hole_rows(m, axis, targets, tol, cuts):
    """One row per hole in the brief, then a SKIP row naming any hole the brief did not mention."""
    if not m.is_volume:
        return [(f"hole {t[0]:g} at ({t[1]:g}, {t[2]:g})", "a hole", "n/a, not a closed solid", False) for t in targets]
    found = {(*np.round(w, 2) + 0.0, *np.round(c, 2) + 0.0) for h in three_cuts(m, axis) for w, c in holes_at(m, axis, h, cuts)}
    other = [f for f in sorted(found) if not any(np.hypot(f[2] - t[1], f[3] - t[2]) <= tol for t in targets)]
    text = "; ".join(f"{a:.2f} x {b:.2f} wide at ({c:.2f}, {d:.2f})" for a, b, c, d in other[:6]) + (f"; and {len(other) - 6} more" if len(other) > 6 else "")
    return [hole_row(m, axis, t, tol, cuts) for t in targets] + ([("holes not in your list", None, text, None)] if other else [])


def check(path, size=None, bodies=1, volume=None, tol=0.05, volume_pct=None, holes=(), axis=2):
    """Return rows of (name, target, measured, ok). ok is None when there was no target to compare with."""
    try:
        m = trimesh.load(path, force="mesh")
    except Exception as e:                      # a STEP file or half a download each raise something different
        return [("file opens as a mesh", "STL or 3MF", f"no ({type(e).__name__}). Export or download it again", False)]
    if len(m.faces) == 0:
        return [("file has triangles", ">0", 0, False)]
    # CadQuery writes a triangle with two equal corners at the tip of a cone or the pole of a sphere. It has no size, so ignore it.
    f = m.faces
    real = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])
    m.update_faces(real)
    ignored = f", ignoring {np.sum(~real)} zero-size triangles" if not real.all() else ""
    # repair=False: only count the pieces. The default tries to fill holes, which crashes on an open mesh without networkx.
    pieces = len(m.split(only_watertight=False, repair=False))
    rows = [("watertight", True, f"{m.is_watertight}{ignored}", bool(m.is_watertight)),
            ("winding consistent", True, bool(m.is_winding_consistent), bool(m.is_winding_consistent)),
            ("is a solid volume", True, bool(m.is_volume), bool(m.is_volume)),
            ("body count", bodies, pieces, pieces == bodies),
            ("sits on the bed (min z)", 0.0, round(float(m.bounds[0][2]), 3), abs(float(m.bounds[0][2])) < 1e-3)]
    ext = m.extents
    ok = None if size is None else bool(np.all(np.abs(ext - size) <= tol))
    rows.append(("size X Y Z", size and [float(s) for s in size], [round(float(e), 2) for e in ext], ok))
    if ok is False:
        rows[-1] = (*rows[-1][:2], f"{rows[-1][2]}{unit_hint(ext, np.array(size, float))}", ok)
    if m.is_volume:
        pinched = pinched_points(m)
        rows.insert(4, ("pinched points", 0, pinched, pinched == 0))
    return rows + [volume_row(m, volume, volume_pct)] + hole_rows(m, axis, holes, tol, {})


def main(argv=None):
    a = argparse.ArgumentParser(description="Check an exported mesh before slicing.")
    a.add_argument("file", type=Path)
    a.add_argument("--size", nargs=3, type=float, metavar=("X", "Y", "Z"), help="target size from the brief, mm")
    a.add_argument("--bodies", type=int, default=1, help="how many separate pieces you expect (default 1)")
    a.add_argument("--volume", type=float, help="expected volume in mm3, worked out by hand")
    a.add_argument("--tol", type=float, default=0.05, help="allowed size error in mm (default 0.05)")
    a.add_argument("--volume-pct", type=float, help="allowed volume error in percent (default: only what curves made of flat strips explain)")
    a.add_argument("--hole", nargs="+", type=float, action="append", default=[], metavar=("WIDTH", "X Y [DEPTH]"), help="a round hole from the brief; repeat for each")
    a.add_argument("--axis", choices="xyz", default="z", help="which way the --hole holes run (default z, up and down)")
    o = a.parse_args(argv)
    if any(len(h) not in (3, 4) for h in o.hole):
        a.error("--hole needs WIDTH X Y, and a DEPTH only if the hole stops")
    if not o.file.exists():
        a.error(f"no such file: {o.file}")
    rows = check(o.file, o.size, o.bodies, o.volume, o.tol, o.volume_pct, o.hole, "xyz".index(o.axis))
    for name, target, measured, ok in rows:
        print(f"{'SKIP' if ok is None else 'PASS' if ok else 'FAIL'} {name:26} target {target}  measured {measured}")
    skipped = [r[0] for r in rows if r[3] is None]
    if skipped:
        print("No target given for:", ", ".join(skipped))
    print("Not checked here:", NOT_CHECKED)
    return 0 if all(r[3] is None or r[3] for r in rows) else 1


if __name__ == "__main__":
    sys.exit(main())

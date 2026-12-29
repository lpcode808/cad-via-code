"""Check an exported STL or 3MF before slicing. It opens the file, not the model in memory.
Install: python -m pip install trimesh numpy scipy networkx lxml
Run:     python check_stl.py part_v1.stl --size 40 20 8
         python check_stl.py part_v1.stl --size 40 20 8 --volume 6173.8 --hole 6 0 0
--hole is WIDTH X Y for a round hole that goes right through. Add a DEPTH if it stops: --hole 6 0 0 5 is 5 mm deep from the top,
--hole 6 0 0 -5 is 5 mm up from the bottom. If only one wall of a bracket or a box has the hole, DEPTH is the thickness of that wall.
Repeat it for each hole. X and Y are the hole's centre in the file, as in your script.
Units are millimetres. Exit code 0 means every check that ran has passed."""
import argparse
import sys
from pathlib import Path
import numpy as np
import trimesh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

NOT_CHECKED = "wall thickness (only necks, the edges of holes and sheets that join two blocks are), overhangs, clearance between parts, strength"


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


class Cuts(dict):
    """The outlines at each height. Remembers them, because the holes in a plate usually share the same cuts, and sets up the cutter only once."""
    def __init__(self, m, axis):
        self.turn = [*(i for i in range(3) if i != axis), axis]             # the two directions across the holes, then the one along them
        self.m, self.cut = m, slicer(m, np.eye(3)[self.turn]) if m.is_volume else None
        self.at = np.asarray(m.vertices)[:, self.turn]
        self.triangle = self.at[np.asarray(m.faces)]
        self.low, self.high = self.triangle[:, :, :2].min(axis=1), self.triangle[:, :, :2].max(axis=1)

    def __missing__(self, height):
        self[height] = found = trace(self.m, self.turn, height, self.cut)
        return found


def outlines(m, axis, height, cuts=None):
    """Cut the part across the axis. Returns each closed outline as 2D points."""
    return (Cuts(m, axis) if cuts is None else cuts)[height]


def trace(m, turn, height, cut):
    if cut:
        _, p, _, after, group, _ = cut(height)
        first, after, loops = np.unique(group, return_index=True)[1], after.tolist(), []
        for start in first.tolist():
            walk, i = [start], after[start]
            while i != start:
                walk.append(i)
                i = after[i]
            loops.append(p[walk + [start]])
        return [q for q in loops if len(q) > 3 and np.ptp(q, axis=0).max() > 1e-3]        # a pinch gives an outline with no size
    normal = np.eye(3)[turn[2]]
    path = m.section(plane_origin=normal * height, plane_normal=normal)
    return [np.asarray(loop)[:, turn[:2]] for loop in (path.discrete if path else []) if len(loop) > 3]


def around(loops):
    """How many other outlines go round each one. Compares boxes first: a plate with 72 holes has 5000 pairs and only 72 matter."""
    low, high, first = (np.array([g(p) for p in loops]).reshape(-1, 2) for g in (lambda p: p.min(axis=0), lambda p: p.max(axis=0), lambda p: p[0]))
    near = ((first[:, None] >= low) & (first[:, None] <= high)).all(axis=2)
    return [sum(inside(first[i], loops[j]) for j in np.flatnonzero(near[i]) if j != i) for i in range(len(loops))]


def holes_at(m, axis, height, cuts=None):
    """Every hole in one cut, as (width in both directions, centre). A hole is an outline inside an odd number of others."""
    loops = outlines(m, axis, height, cuts)
    holes = [p for p, n in zip(loops, around(loops)) if n % 2]
    return [(np.ptp(p, axis=0), (p.min(axis=0) + p.max(axis=0)) / 2) for p in holes]


def three_cuts(m, axis):
    """Heights near the start, in the middle and near the end. The end cuts move closer if the part has a thin floor or lid."""
    level = np.unique(np.round(m.vertices[:, axis], 3))
    skin = min(0.2, (level[-1] - level[0]) * 0.05)
    return min(level[0] + skin, level[:2].mean()), (level[0] + level[-1]) / 2, max(level[-1] - skin, level[-2:].mean())


def in_the_way(cuts, centre, r):
    """Heights where 13 lines down the bore meet the surface. None, if the hole is clear. A skin inside a dome or an arm nobody drilled
    can have all its corners far from the hole, so looking at the corners near it is not enough."""
    near = ((cuts.low < centre + r) & (cuts.high > centre - r)).all(axis=1)
    a, b, c = (cuts.triangle[near] - (*centre, 0)).transpose(1, 0, 2)
    turn = np.arange(12) * np.pi / 6
    line = r * np.vstack([(0, 0), np.column_stack([np.cos(turn), np.sin(turn)])])[:, None]
    cross = lambda p, q: p[..., 0] * q[..., 1] - p[..., 1] * q[..., 0]
    with np.errstate(divide="ignore", invalid="ignore"):
        size = cross(b - a, c - a)                                          # 0 for an upright wall, which these lines run along
        u, v = cross(line - a[:, :2], c - a) / size, cross(b - a, line - a[:, :2]) / size
        hit = (np.abs(size) > 1e-12) & (u > -1e-9) & (v > -1e-9) & (u + v < 1 + 1e-9)
        return (a[:, 2] + u * (b - a)[:, 2] + v * (c - a)[:, 2])[hit]


def hole_row(m, axis, target, tol, cuts):
    """Follow one round hole from end to end. Cuts between every pair of levels near it, so a thin floor or a plug cannot hide."""
    width, x, y, *depth = target
    depth, centre, r = depth[0] if depth else None, np.array([x, y], float), width / 2
    near = np.linalg.norm(cuts.at[:, :2] - centre, axis=1) < r + 1
    level = np.unique(np.round(np.append(cuts.at[near, 2], m.bounds[:, axis]), 3))
    if len(level) > 61:                                                     # a curved surface: 60 cuts are enough
        level = level[np.linspace(0, len(level) - 1, 61).astype(int)]
    level = np.unique(np.append(level, np.round(in_the_way(cuts, centre, max(r - 2 * tol, r / 2)), 3)))
    ring = centre + (r + 0.2) * np.column_stack([np.cos(q := np.arange(24) * np.pi / 12), np.sin(q)])
    spans = []
    for lo, hi in zip(level[:-1], level[1:]):
        loops = outlines(m, axis, (lo + hi) / 2, cuts)
        loops = [p for p in loops if (np.abs((p.min(axis=0) + p.max(axis=0)) / 2 - centre) <= np.ptp(p, axis=0) / 2 + r + 0.3).all()]      # the rest cannot matter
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
        if kind == "air" and any(rim := [solid(q) for q in ring]):
            kind = "open" if not all(rim) else "wide"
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
        if depth is None and (shut[-1][1] < bottom - 0.01 if end == "top" else shut[0][0] > top + 0.01):
            got += f", then a gap, then solid from {shut[0][0]:.2f} to {shut[-1][1]:.2f}. If only this wall has the hole, add the DEPTH {(top - bottom) * (1 if end == 'top' else -1):.4g}"
    return name, want, got, bool(ok)


def hole_rows(m, axis, targets, tol, cuts):
    """One row per hole in the brief, then a SKIP row naming any hole the brief did not mention."""
    if not m.is_volume:
        return [(f"hole {t[0]:g} at ({t[1]:g}, {t[2]:g})", "a hole", "n/a, not a closed solid", False) for t in targets]
    found = {(*np.round(w, 2) + 0.0, *np.round(c, 2) + 0.0) for h in three_cuts(m, axis) for w, c in holes_at(m, axis, h, cuts)}
    other = [f for f in sorted(found) if not any(np.hypot(f[2] - t[1], f[3] - t[2]) <= tol for t in targets)]
    text = "; ".join(f"{a:.2f} x {b:.2f} wide at ({c:.2f}, {d:.2f})" for a, b, c, d in other[:6]) + (f"; and {len(other) - 6} more" if len(other) > 6 else "")
    return [hole_row(m, axis, t, tol, cuts) for t in targets] + ([("holes not in your list", None, text, None)] if other else [])


def first_hit(m, start, look, skip, limit):
    """How far each line of sight goes inside the part before it meets a triangle, and which one. Infinite when nothing is within the limit."""
    order = np.lexsort(np.round(start / 2).T)                               # neighbours together, so each batch needs few triangles
    low, high = m.triangles.min(axis=1), m.triangles.max(axis=1)
    least, most = np.minimum(start, start + limit * look) - 1e-6, np.maximum(start, start + limit * look) + 1e-6
    far, face = np.full(len(start), np.inf), np.zeros(len(start), int)
    touching = lambda rays, tris: tris[((low[tris] <= most[rays].max(axis=0, initial=-np.inf)) & (high[tris] >= least[rays].min(axis=0, initial=np.inf))).all(axis=1)]
    big = [(rays, touching(rays, np.arange(len(low)))) for rays in np.array_split(order, len(order) // 1500 + 1)]
    for part, close in ((part, touching(part, tris)) for rays, tris in big for part in np.array_split(rays, len(rays) // 50 + 1)):
        i, j = np.nonzero(((low[close] <= most[part][:, None]) & (high[close] >= least[part][:, None])).all(axis=2))      # only pairs whose boxes touch
        ray, tri = part[i], close[j]
        v0, v1, v2 = m.triangles[tri].transpose(1, 0, 2)
        d, e, f, s = look[ray], v1 - v0, v2 - v0, start[ray] - v0
        p, q = np.cross(d, f), np.cross(s, e)                               # where each line of sight meets each triangle (Moller-Trumbore)
        with np.errstate(divide="ignore", invalid="ignore"):
            det = (p * e).sum(axis=1)
            u, v, t = (s * p).sum(axis=1) / det, (q * d).sum(axis=1) / det, (q * f).sum(axis=1) / det
            hit = (np.abs(det) > 1e-9) & (u > -1e-6) & (v > -1e-6) & (u + v < 1 + 1e-6) & (t > 1e-4) & (t < limit - 1e-3)
        hit &= (tri != skip[ray, 0]) & (tri != skip[ray, 1])
        ray, tri, t = ray[hit], tri[hit], t[hit]
        last = np.argsort(-t, kind="stable")                                # farthest first, so the nearest is written last
        far[ray[last]], face[ray[last]] = t[last], tri[last]
    return far, face


def thinnest_neck(m, limit):
    """Look into the part from every inside corner. Where two blocks only overlap by a hair, the far side is right there."""
    corner = ~m.face_adjacency_convex & (m.face_adjacency_angles > 0.5)
    pair, (a, b) = m.face_adjacency[corner], m.vertices[m.face_adjacency_edges[corner]].transpose(1, 0, 2)
    look = -m.face_normals[pair].sum(axis=1)
    look /= np.maximum(np.linalg.norm(look, axis=1), 1e-9)[:, None]
    start = np.vstack([a + (b - a) * k for k in (0.1, 0.5, 0.9)])
    far, _ = first_hit(m, start, np.tile(look, (3, 1)), np.tile(pair, (3, 1)), limit)
    return [(float(far[i]), "a corner at ({:.1f}, {:.1f}, {:.1f})".format(*(start[i] + 0.0))) for i in np.flatnonzero(np.isfinite(far))]


def is_strip(p, q, inward, mine, limit):
    """The least thickness of one outline that is thin all along, or None if it is thick somewhere. Only its two ends may read longer."""
    size, wide, seen = np.linalg.norm(q - p, axis=1), 0.0, []
    for part in np.array_split(mine, len(mine) // 200 + 1):
        o, d, s, e = (p[part] + q[part]) / 2, inward[part], p, q - p
        with np.errstate(divide="ignore", invalid="ignore"):
            det = d[:, :1] * e[:, 1] - d[:, 1:] * e[:, 0]
            gx, gy = s[:, 0] - o[:, :1], s[:, 1] - o[:, 1:]
            t, u = (gx * e[:, 1] - gy * e[:, 0]) / det, (gx * d[:, 1:] - gy * d[:, :1]) / det
            t = np.where((np.abs(det) > 1e-12) & (u > -1e-6) & (u < 1 + 1e-6) & (t > 1e-6), t, np.inf).min(axis=1, initial=np.inf)
        wide += size[part][t >= limit - 1e-3].sum()
        if wide > 2 * limit:
            return None
        seen.append(t)
    return float(np.concatenate(seen).min())


def thin_sheets(m, limit):
    """A sheet that is all that holds two blocks together. Cut it where it meets a block. If the part falls in two and both pieces are thicker
    than the limit, the sheet is a joint. When a fin, a lip or a thin wall is cut off, the piece that falls is thin itself, so those never count."""
    corner = ~m.face_adjacency_convex & (m.face_adjacency_angles > 0.5)
    v, f, normal = np.asarray(m.vertices), np.asarray(m.faces), np.asarray(m.face_normals)
    face, edge = np.asarray(m.face_adjacency)[corner].T.ravel(), np.tile(np.asarray(m.face_adjacency_edges)[corner], (2, 1))
    a, along, n = v[edge[:, 0]], v[edge[:, 1]] - v[edge[:, 0]], normal[face]
    along = along / np.maximum(np.linalg.norm(along, axis=1), 1e-9)[:, None]
    away = np.cross(n, along)                                               # along the sheet, away from the block
    away *= np.sign(((v[f[face]].mean(axis=1) - a) * away).sum(axis=1))[:, None]
    start = (a + v[edge[:, 1]]) / 2 + 0.02 * away
    far, back = first_hit(m, start, -n, np.column_stack([face, face]), limit)
    thin = np.flatnonzero(np.isfinite(far) & ((normal[back] * n).sum(axis=1) < -0.5))
    plane = np.round(np.column_stack([away, (start * away).sum(axis=1)])[thin], 3) + 0.0
    planes, which = np.unique(plane, axis=0, return_inverse=True)
    found = []
    longest = np.argsort(-np.bincount(which.ravel(), np.linalg.norm(v[edge[thin, 1]] - v[edge[thin, 0]], axis=1), len(planes)), kind="stable")
    for k in longest[:20]:                                                  # a real sheet has long roots; the facets round a small boss have short ones
        here = thin[which.ravel() == k]
        i = here[0]
        frame, height = np.array([along[i], n[i], away[i]]), start[i] @ away[i]
        crossed, p, q, _, group, _ = slicer(m, frame)(height)
        step = (q - p) / np.maximum(np.linalg.norm(q - p, axis=1), 1e-12)[:, None]
        inward = np.linalg.det(frame) * np.column_stack([-step[:, 1], step[:, 0]])
        strips = {g: w for g in np.unique(group[np.isin(crossed, face[here])]) if (w := is_strip(p, q, inward, np.flatnonzero(group == g), limit))}
        if strips:
            thick, label = pieces_after_cut(m, v @ away[i] - height, crossed[np.isin(group, list(strips))], start[i], limit)
            for g, w in strips.items():
                ends = label[f[crossed[group == g][0]]]
                if ends.min() != ends.max() and thick[ends].all():
                    middle = (p[group == g].min(axis=0) + p[group == g].max(axis=0)) / 2 @ frame[:2] + height * away[i]
                    wide = float(np.ptp(p[group == g], axis=0).max())
                    kind, w = ("sheet", w) if wide >= limit else ("neck", wide)      # narrow both ways: a wire
                    found.append((w, "a {} at ({:.1f}, {:.1f}, {:.1f})".format(kind, *(middle + 0.0))))
    return found


def pieces_after_cut(m, z, cut, origin, limit):
    """Cut the surface through these triangles at z = 0. Returns whether each piece is thicker than the limit, and the piece each corner belongs to."""
    v, f, edges = np.asarray(m.vertices) - origin, np.asarray(m.faces), np.asarray(m.edges_unique)
    gone = np.unique(np.asarray(m.faces_unique_edges)[cut])
    gone = gone[(z[edges[gone]] > 0).sum(axis=1) == 1]
    keep = np.delete(edges, gone, axis=0)
    count, label = connected_components(coo_matrix((np.ones(len(keep)), keep.T), shape=(len(v),) * 2), directed=False)
    size = np.column_stack([(v[f[:, 0]] * np.cross(v[f[:, 1]], v[f[:, 2]])).sum(axis=1) / 6, m.area_faces])      # volume (seen from a point on the cut) and area
    total = np.zeros((count, 2))
    up = z[f[cut]] > 0
    tip = np.where(up.sum(axis=1) == 1, up.argmax(axis=1), (~up).argmax(axis=1))      # the corner on its own side of the cut
    a, b, c = (f[cut, (tip + k) % 3] for k in range(3))
    share = (z[a] ** 2 / ((z[a] - z[b]) * (z[a] - z[c])))[:, None]
    np.add.at(total, label[a], share * size[cut])
    np.add.at(total, label[b], (1 - share) * size[cut])
    whole = np.delete(np.arange(len(f)), cut)
    np.add.at(total, label[f[whole, 0]], size[whole])
    return 2 * total[:, 0] > limit * total[:, 1], label                     # a plate of thickness t has volume = t x area / 2


def nearest(p, q, limit):
    """The least distance between two outlines, or infinite when it is well over the limit. The nearest point can be a corner of either one.
    Takes a few points at a time with only the edges near them: all points with all edges needs gigabytes on a long outline."""
    best = np.inf
    for a, b in ((p, q), (q, p)):
        start, step = b[:-1], np.diff(b, axis=0)
        low, high = np.minimum(start, b[1:]) - limit, np.maximum(start, b[1:]) + limit
        for part in np.array_split(a, len(a) // 50 + 1):
            near = ((low <= part.max(axis=0)) & (high >= part.min(axis=0))).all(axis=1)
            if near.any():
                d, look = step[near], part[:, None] - start[near]
                along = np.clip((look * d).sum(axis=2) / np.maximum((d**2).sum(axis=1), 1e-12), 0, 1)
                best = min(best, np.linalg.norm(look - along[:, :, None] * d, axis=2).min())
    return best


def webs(loops, limit):
    """Thin material between a hole and the outside, or between two holes, in one cut. Returns (thickness, hole centre)."""
    box = [(p.min(axis=0), p.max(axis=0)) for p in loops]
    best = []
    for i, (p, n) in enumerate(zip(loops, around(loops))):
        if n % 2 == 0:
            continue                                                        # not a hole
        for j, q in enumerate(loops):
            if j == i or (box[j][0] > box[i][1] + limit).any() or (box[j][1] < box[i][0] - limit).any():
                continue
            if inside(q[0], p):
                continue                                                    # a loose piece in the hole: the space between is air
            if (gap := nearest(p, q, limit)) < limit - 1e-3:
                best.append((float(gap), tuple(((box[i][0] + box[i][1]) / 2).round(1) + 0.0)))
    return best


def thinnest_web(cuts, limit):
    """Only count a web that stays thin over some height. Just under a rounded rim every cut is thin, and that is fine."""
    best, run = [], {}                                                      # run: hole centre -> (where it got thin, thinnest so far)
    for height in sorted(cuts):
        now = {}
        for gap, centre in webs(cuts[height], limit):
            start, least = run.get(centre, (height, gap))
            now[centre] = min(start, now.get(centre, (height, gap))[0]), min(least, gap, now.get(centre, (height, gap))[1])
        run = now
        best += [(least, "the hole at ({:.1f}, {:.1f})".format(*c)) for c, (start, least) in run.items() if height - start >= limit]
    return best


def slicer(m, frame):
    """Returns cut(height), quick enough to call hundreds of times on a big mesh. Closed meshes only. The last row of frame points up.
    Plain arrays on purpose: trimesh hashes the whole mesh again each time one of its own arrays has been sliced."""
    f, side = np.asarray(m.faces), np.asarray(m.faces_unique_edges)
    at = np.asarray(m.vertices) @ np.asarray(frame, float).T
    z, turn = at[:, 2][f], np.sign(np.linalg.det(frame))
    low, high, owner = z.min(axis=1), z.max(axis=1), np.zeros(side.max() + 1, int)

    def cut(height):
        """Every triangle that crosses this height: (its number, where the outline enters and leaves it, the next triangle along, which outline)."""
        face = np.flatnonzero((low <= height) & (high > height))
        up = z[face] > height
        ahead = np.roll(up, -1, axis=1)
        ends, edge = [], []
        for corner in ((up & ~ahead).argmax(axis=1), (~up & ahead).argmax(axis=1)):      # each triangle has one edge going down and one going up
            a, b = at[f[face, corner]], at[f[face, (corner + 1) % 3]]
            ends.append((a + (b - a) * ((height - a[:, 2]) / (b[:, 2] - a[:, 2]))[:, None])[:, :2])
            edge.append(side[face, corner])
        owner[edge[0]] = np.arange(len(face))                               # two triangles share an edge, so the way out of one is the way into the next
        after = owner[edge[1]]
        count, group = connected_components(coo_matrix((np.ones(len(face)), (np.arange(len(face)), after)), shape=(len(face),) * 2), directed=False)
        return face, *ends, after, group, count

    def spots(height):
        """The outer outlines in one cut, as (low corners, high corners)."""
        face, p, q, _, group, count = cut(height)
        area = turn * np.bincount(group, p[:, 0] * q[:, 1] - p[:, 1] * q[:, 0], count)
        a, b = np.full((count, 2), np.inf), np.full((count, 2), -np.inf)
        np.minimum.at(a, group, np.minimum(p, q))
        np.maximum.at(b, group, np.maximum(p, q))
        return a[area > 0], b[area > 0]                                     # a hole runs the other way round

    def same_until(height):
        """If every wall is upright here, the outline stays the same up to this height."""
        now = (low <= height) & (high > height)
        return min(high[now].min(), low[low > height].min(initial=np.inf)) if now.any() and (np.abs(upright[now]) < 1e-9).all() else height

    upright = np.asarray(m.face_normals) @ np.asarray(frame, float)[2]
    cut.spots, cut.same_until = spots, same_until
    return cut


def thinnest_waist(m, limit):
    """Slice the part in all three directions. A tiny outline that grows on both sides is a neck. If it ends on one side it is only a tip."""
    best = []
    for axis in range(3):
        cut, same = slicer(m, np.eye(3)[[*(i for i in range(3) if i != axis), axis]]), -np.inf
        level = np.unique(np.round(m.vertices[:, axis], 2))
        between = (level[:-1] + level[1:]) / 2                              # one cut per change of shape, so a short wire is not stepped over
        between = between[np.linspace(0, len(between) - 1, min(32, len(between))).astype(int)]
        even = level[0] + (np.arange(32) + 0.5) * (level[-1] - level[0]) / 32
        for height in np.unique(np.append(between, even)) + 1.3e-4:
            if height < same:
                continue                                                    # the same outline as the last cut, and nothing in it was tiny
            lows, highs = cut.spots(height)
            tiny = (highs - lows).max(axis=1, initial=0) < limit - 1e-3
            if not tiny.any():
                same = cut.same_until(height)
            for low, high in zip(lows[tiny], highs[tiny]):
                grows = 0
                for step in (limit, -limit):
                    a, b, h = low, high, height
                    for _ in range(60):                                     # follow it for up to 60 small steps
                        h += step
                        lo, hi = cut.spots(h)
                        near = np.flatnonzero(((lo <= b + 1.5 * limit) & (hi >= a - 1.5 * limit)).all(axis=1))
                        if not len(near):
                            grows -= 1
                            break
                        i = near[(hi - lo)[near].max(axis=1).argmax()]
                        a, b = lo[i], hi[i]
                        if (b - a).max() >= limit:
                            break
                    grows += 1
                if grows == 2:
                    place = np.insert((low + high) / 2, axis, height) + 0.0
                    best.append((float((high - low).max()), "a neck at ({:.1f}, {:.1f}, {:.1f})".format(*place)))
    return best


def thin_row(m, min_wall, cuts):
    """A sheet can be a mistake or a hinge, and the file cannot say which. So without a --min-wall it is a SKIP, not a FAIL."""
    limit = 0.4 if min_wall is None else min_wall
    joints = thin_sheets(m, limit)
    sheet = min((j for j in joints if j[1].startswith("a sheet")), default=None)
    sure = joints if min_wall else [j for j in joints if j[1].startswith("a neck")]      # a wire is never a hinge
    thin = min(thinnest_neck(m, limit) + thinnest_web(cuts, limit) + thinnest_waist(m, limit) + sure, default=None)
    if sheet and not thin:
        return ("thinnest spot", None, f"{sheet[0]:.2f} at {sheet[1]}, which is all that joins two blocks. A hinge? Add --min-wall {np.floor(sheet[0] * 100 + 0.1) / 100:g}. If not, make it thicker", None)
    return ("thinnest spot", f"{limit:g} or more", f"{thin[0]:.2f} at {thin[1]}" if thin else "nothing thinner found", thin is None)


def load(path):
    """Open a file in millimetres. Returns the mesh, how many zero-size triangles were left out, and a note if the file uses another unit.
    CadQuery writes a triangle with two equal corners at the tip of a cone or the pole of a sphere. It has no size, so ignore it."""
    m = trimesh.load(path, force="mesh")
    unit, scale = m.units, trimesh.units.unit_conversion(m.units, "mm") if m.units else 1
    if abs(scale - 1) > 1e-9:                                               # a 3MF names its unit, and a slicer goes by it
        m.apply_scale(scale)
    f = m.faces
    real = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2]) if len(f) else np.ones(0, bool)
    m.update_faces(real)
    return m, int(np.sum(~real)), f", converted: the file says its unit is the {unit}" if abs(scale - 1) > 1e-9 else ""


def check(path, size=None, bodies=1, volume=None, tol=0.05, volume_pct=None, holes=(), axis=2, min_wall=None):
    """Return rows of (name, target, measured, ok). ok is None when there was no target to compare with."""
    try:
        m, dropped, unit = load(path)
    except Exception as e:                      # a STEP file or half a download each raise something different
        return [("file opens as a mesh", "STL or 3MF", f"no ({type(e).__name__}). Export or download it again", False)]
    ignored = f", ignoring {dropped} zero-size triangles" if dropped else ""
    if len(m.faces) == 0:
        return [("file has triangles", ">0", f"0{ignored}", False)]
    # Count the pieces by shared edges. m.split() would also build each one, and by default tries to repair it, which crashes on an open mesh without networkx.
    pieces = connected_components(coo_matrix((np.ones(len(m.face_adjacency)), m.face_adjacency.T), shape=(len(m.faces),) * 2), directed=False)[0]
    rows = [("watertight", True, f"{m.is_watertight}{ignored}", bool(m.is_watertight)),
            ("winding consistent", True, bool(m.is_winding_consistent), bool(m.is_winding_consistent)),
            ("is a solid volume", True, bool(m.is_volume), bool(m.is_volume)),
            ("body count", bodies, pieces, pieces == bodies),
            ("sits on the bed (min z)", 0.0, round(float(m.bounds[0][2]), 3), abs(float(m.bounds[0][2])) < 1e-3)]
    ext = m.extents
    ok = None if size is None else bool(np.all(np.abs(ext - size) <= tol))
    measured = [round(float(e), 2) for e in ext]
    rows.append(("size X Y Z", size and [float(s) for s in size], f"{measured}{unit}" if unit else measured, ok))
    if ok is False:
        rows[-1] = (*rows[-1][:2], f"{rows[-1][2]}{unit_hint(ext, np.array(size, float))}", ok)
    if m.is_volume:
        pinched = pinched_points(m)
        rows.insert(4, ("pinched points", 0, pinched, pinched == 0))
    cuts = Cuts(m, axis)
    rows += [volume_row(m, volume, volume_pct)] + hole_rows(m, axis, holes, tol, cuts)
    return rows + ([thin_row(m, min_wall, cuts)] if m.is_volume and (min_wall is None or min_wall > 0) else [])


def number(text):
    """nan compares as False with everything, so --min-wall nan would quietly turn the check off."""
    if not np.isfinite(value := float(text)):
        raise ValueError
    return value


def main(argv=None):
    a = argparse.ArgumentParser(description="Check an exported mesh before slicing.")
    a.add_argument("file", type=Path)
    a.add_argument("--size", nargs=3, type=number, metavar=("X", "Y", "Z"), help="target size from the brief, mm")
    a.add_argument("--bodies", type=int, default=1, help="how many separate pieces you expect (default 1)")
    a.add_argument("--volume", type=number, help="expected volume in mm3, worked out by hand")
    a.add_argument("--tol", type=number, default=0.05, help="allowed size error in mm (default 0.05)")
    a.add_argument("--volume-pct", type=number, help="allowed volume error in percent (default: only what curves made of flat strips explain)")
    a.add_argument("--hole", nargs="+", type=number, action="append", default=[], metavar=("WIDTH", "X Y [DEPTH]"), help="a round hole from the brief; repeat for each")
    a.add_argument("--min-wall", type=number, help="least material allowed at a neck, beside a hole or in a sheet that joins two blocks, mm. Left out: 0.4, and a sheet is only reported. 0 turns it off")
    a.add_argument("--axis", choices="xyz", default="z", help="which way the --hole holes run (default z, up and down)")
    o = a.parse_args(argv)
    if any(len(h) not in (3, 4) for h in o.hole):
        a.error("--hole needs WIDTH X Y, and a DEPTH only if the hole stops")
    if not o.file.exists():
        a.error(f"no such file: {o.file}")
    rows = check(o.file, o.size, o.bodies, o.volume, o.tol, o.volume_pct, o.hole, "xyz".index(o.axis), o.min_wall)
    for name, target, measured, ok in rows:
        print(f"{'SKIP' if ok is None else 'PASS' if ok else 'FAIL'} {name:26} target {target}  measured {measured}")
    skipped = [r[0] for r in rows if r[3] is None]
    if skipped:
        print("No target given for:", ", ".join(skipped))
    print("Not checked here:", NOT_CHECKED)
    return 0 if all(r[3] is None or r[3] for r in rows) else 1


if __name__ == "__main__":
    sys.exit(main())

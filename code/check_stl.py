"""Check an exported STL or 3MF before slicing. It opens the file, not the model in memory.
Install: python -m pip install trimesh numpy scipy networkx lxml
Run:     python check_stl.py part_v1.stl --size 40 20 8
         python check_stl.py part_v1.stl --size 40 20 8 --volume 6173.8 --hole 6 0 0
--hole is WIDTH X Y for a round hole that goes right through. Add a DEPTH if it stops: --hole 6 0 0 5 is 5 mm deep from the top,
--hole 6 0 0 -5 is 5 mm up from the bottom. If only one wall of a bracket or a box has the hole, DEPTH is the thickness of that wall.
Repeat it for each hole. X and Y are the hole's centre in the file, as in your script.
--hinge is THICKNESS for a sheet thinner than 0.4 mm that is meant to bend or snap off: --hinge 0.3. Add a COUNT if there are more: --hinge 0.3 4.
--wire is the same for a wire or a small tab, thinner than 0.4 mm in both directions: --wire 0.3 4.
Units are millimetres. Exit code 0 means every check that ran has passed."""
import argparse
import sys
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import trimesh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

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


def crossings(point, a, b):
    """How many of the edges from a to b a line from the point to the right goes through. Odd means the point is inside."""
    cross = (a[:, 1] > point[1]) != (b[:, 1] > point[1])
    a, b = a[cross], b[cross]
    return (point[0] < a[:, 0] + (point[1] - a[:, 1]) * (b[:, 0] - a[:, 0]) / (b[:, 1] - a[:, 1])).sum()


def inside(point, loop):
    return bool(crossings(point, loop[:-1], loop[1:]) % 2)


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


class Boxes:
    """Finds which boxes touch without trying every pair. Eight boxes that are alike in size and close together go in a bigger box, eight of those in the
    next one, and so on. What misses the big box misses everything in it."""
    def __init__(self, low, high):
        middle, code = (low + high) / 2, np.zeros(len(low), np.int64)
        cell = ((middle - middle.min(axis=0, initial=np.inf)) / max(np.ptp(middle, axis=0).max() if len(low) else 0, 1e-9) * 1023).astype(np.int64)
        for bit in range(10):                                               # one number for each place, with neighbours mostly close together
            for axis in range(3):
                code |= (cell[:, axis] >> bit & 1) << 3 * bit + axis
        self.order = np.lexsort((code, np.ceil(np.log2(np.maximum((high - low).max(axis=1, initial=0), 1e-3)))))
        self.low, self.high = low, high
        self.levels = [(low[self.order].T, high[self.order].T)]
        while self.levels[-1][0].shape[1] > 8:
            low, high = self.levels[-1]
            first = np.arange(0, low.shape[1], 8)
            self.levels.append((np.minimum.reduceat(low, first, axis=1), np.maximum.reduceat(high, first, axis=1)))

    def pairs(self, low, high, most=1_000_000):
        """Yields (number of the box asked about, number of the box here) for all that touch, some at a time."""
        low, high, top = low.T, high.T, self.levels[-1][0].shape[1]
        todo = [(len(self.levels) - 1, np.repeat(np.arange(low.shape[1]), top), np.tile(np.arange(top), low.shape[1]))]
        while todo:
            level, i, j = todo.pop()
            if len(i) > most:
                todo += [(level, i[most:], j[most:])]
                i, j = i[:most], j[:most]
            for a, b, c, d in zip(*self.levels[level], low, high):
                near = (a[j] <= d[i]) & (b[j] >= c[i])
                i, j = i[near], j[near]
            if not len(i):
                continue
            if level:
                j = (j[:, None] * 8 + np.arange(8)).ravel()
                real = j < self.levels[level - 1][0].shape[1]
                todo.append((level - 1, np.repeat(i, 8)[real], j[real]))
            else:
                yield i, self.order[j]


def boxes(m):
    """The boxes round the triangles of a mesh, kept with it, because every look through the part needs them."""
    if not hasattr(m, "boxes"):
        corners = np.asarray(m.triangles)
        m.boxes = Boxes(corners.min(axis=1), corners.max(axis=1))
        m.boxes.square = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]).T      # the way each triangle faces, and how far out it is
        m.boxes.out = (m.boxes.square * corners[:, 0].T).sum(axis=0)
    return m.boxes


def meets(m, start, go):
    """Where straight lines from start to start + go meet the triangles of a mesh. Yields (line, triangle, how far along the line from 0 to 1), some at a time."""
    near, corners = boxes(m), np.asarray(m.triangles)
    if not len(start) or not len(corners):
        return
    bit = max(2, (near.high.max(axis=0) - near.low.min(axis=0)).max() / 50)      # test a long line in short bits: the box round it would hold half the part
    bits = np.maximum(np.ceil(np.linalg.norm(go, axis=1) / bit), 1).astype(int)
    line = np.repeat(np.arange(len(start)), bits)
    k = np.arange(len(line)) - np.repeat(np.cumsum(bits) - bits, bits)
    a, b = (start[line] + go[line] * ((k + end) / bits[line])[:, None] for end in (0, 1))
    size = np.linalg.norm(go, axis=1)
    for i, tri in near.pairs(np.minimum(a, b) - 1e-6, np.maximum(a, b) + 1e-6):
        i = line[i]
        above, rise = -near.out[tri], np.zeros(len(tri))                    # quick first: most lines stay on one side of the triangle
        for axis in range(3):
            square = near.square[axis][tri]
            above += square * start[i, axis]
            rise += square * go[i, axis]
        slack = 1e-8 * np.abs(rise) + 1e-9
        cross = (np.minimum(above, above + rise) < slack) & (np.maximum(above, above + rise) > -slack)
        i, tri = i[cross], tri[cross]
        v0, v1, v2 = corners[tri].transpose(1, 0, 2)
        d, e, f, s = go[i], v1 - v0, v2 - v0, start[i] - v0                 # Moller-Trumbore
        p, q = np.cross(d, f), np.cross(s, e)
        with np.errstate(divide="ignore", invalid="ignore"):
            det = (p * e).sum(axis=1)
            u, v, t = (s * p).sum(axis=1) / det, (q * d).sum(axis=1) / det, (q * f).sum(axis=1) / det
            hit = (np.abs(det) > 1e-9 * size[i]) & (u > -1e-6) & (v > -1e-6) & (u + v < 1 + 1e-6) & (t > -1e-9) & (t < 1 + 1e-9)
        yield i[hit], tri[hit], t[hit]


def first_hit(m, start, look, skip, limit):
    """How far each line of sight goes inside the part before it meets a triangle, and which one. Infinite when nothing is within the limit."""
    far, face = np.full(len(start), np.inf), np.zeros(len(start), int)
    for ray, tri, t in meets(m, start, look * limit):
        t = t * limit
        hit = (t > 1e-4) & (t < limit - 1e-3) & (tri != skip[ray, 0]) & (tri != skip[ray, 1]) & (t < far[ray])
        ray, tri, t = ray[hit], tri[hit], t[hit]
        last = np.argsort(-t, kind="stable")                                # farthest first, so the nearest is written last
        far[ray[last]], face[ray[last]] = t[last], tri[last]
    return far, face


def thinnest_neck(m, limit, joined):
    """Look into the part from every inside corner. Where two blocks only overlap by a hair, the far side is right there.
    Leaves out the corners of the sheets that join two blocks: those have their own check."""
    corner = ~m.face_adjacency_convex & (m.face_adjacency_angles > 0.5)
    pair, (a, b) = m.face_adjacency[corner], m.vertices[m.face_adjacency_edges[corner]].transpose(1, 0, 2)
    look = -m.face_normals[pair].sum(axis=1)
    look /= np.maximum(np.linalg.norm(look, axis=1), 1e-9)[:, None]
    start = np.vstack([a + (b - a) * k for k in (0.1, 0.5, 0.9)])
    far, _ = first_hit(m, start, np.tile(look, (3, 1)), np.tile(pair, (3, 1)), limit)
    seen = np.flatnonzero(np.isfinite(far))
    seen = seen[~touching(start[seen], joined)]
    return [(float(far[i]), "a corner", start[i]) for i in seen]


class Round:
    """The round shape a mesh stands for. A curve in an STL is a row of flat triangles with only their corners on it. So a 0.4 mm wall round a cylinder can
    measure less, and a 0.35 mm one a little more. This says how far the curve is outside a triangle at any point (less than 0 on the inside of a bend)."""
    def __init__(self, m):
        pair, ends, bend = np.asarray(m.face_adjacency), np.asarray(m.face_adjacency_edges), np.asarray(m.face_adjacency_angles)
        gentle = bend < 0.55                                                # a bigger bend is a corner that is meant
        pair, ends, bend = pair[gentle], ends[gentle], bend[gentle]
        faces, self.corners = np.asarray(m.faces), np.asarray(m.triangles)
        same = np.vstack([np.column_stack([t * 3 + (faces[t] == end[:, None]).argmax(axis=1) for t in pair.T]) for end in ends.T])
        patch = groups(same, faces.size)[1]                                 # the corners that meet at one point without a sharp edge in between
        share = np.repeat(np.asarray(m.face_normals), 3, axis=0) * np.asarray(m.face_angles).reshape(-1, 1)
        self.normal = unit(np.column_stack([np.bincount(patch, x) for x in share.T]))[patch].reshape(-1, 3, 3)
        flat = groups(pair[bend < 1e-3], len(faces))[1]                     # triangles that lie in one plane make one strip of the curve
        area = np.bincount(flat, np.asarray(m.area_faces))
        side, which = pairs_of(*flat[pair].T)
        long = np.bincount(which, np.linalg.norm(np.diff(np.asarray(m.vertices)[ends], axis=1)[:, 0], axis=1))
        most = np.zeros(len(area))                                          # the curve is this far out at most: a big flat face next to a rounded edge is not round
        np.maximum.at(most, side[which].ravel(), np.repeat(2 * area[side].min(axis=1)[which] / np.maximum(long, 1e-9)[which] * bend / 8, 2))
        self.most = most[flat]

    def outside(self, face, point):
        to = self.corners[face] - point[:, None]
        a, b, c = (np.linalg.norm(np.cross(to[:, i], to[:, (i + 1) % 3]), axis=1) for i in (1, 2, 0))
        share = np.column_stack([a, b, c]) / np.maximum(a + b + c, 1e-12)[:, None]
        return np.clip((share * (to * self.normal[face]).sum(axis=2)).sum(axis=1) / 2, -self.most[face], self.most[face])

    def thickness(self, flat, *spots):
        """The thickness of the round shape, from that of the mesh and the (triangle, point) at each end. The two ends of a tube wall nearly cancel out.
        A difference of more than 0.05 mm is no longer a detail of the file: it is there in the print too."""
        return flat + np.clip(sum(self.outside(*spot) for spot in spots), -0.05, 0.05)


def sight(m, start, look, face, limit, curve):
    """How thick the part is from each start to the far side: (as the mesh is, as the round shape is). Infinite when that is well over the limit.
    Face is the triangle each start is on."""
    far, back = first_hit(m, start, look, np.column_stack([face, face]), limit + 0.1)
    hit = np.flatnonzero(np.isfinite(far))
    hit = hit[(np.asarray(m.face_normals)[back[hit]] * look[hit]).sum(axis=1) > 0.1]
    flat, real = np.full((2, len(start)), np.inf)
    flat[hit] = far[hit]
    real[hit] = curve.thickness(far[hit], (face[hit], start[hit]), (back[hit], start[hit] + look[hit] * far[hit, None]))
    return flat, real


def in_short(a, b, limit):
    """Cut lines into pieces no longer than the limit. Returns (which line, number of the piece on it, the middle of the piece, half its length)."""
    size = np.linalg.norm(b - a, axis=1)
    count = np.where(size > 1e-6, np.ceil(size / limit), 0).astype(int)
    line = np.repeat(np.arange(len(a)), count)
    piece = np.arange(len(line)) - np.repeat(np.cumsum(count) - count, count)
    half = size[line] / count[line] / 2
    return line, piece, a[line] + unit(b - a)[line] * ((2 * piece + 1) * half)[:, None], half


def ways_out(m, start, along, faces, limit):
    """The shortest way through the part from each point on an inside corner, square to the corner: straight down through a sheet, or across to the bottom of a
    groove on the far side that does not line up. For each of the two faces that meet at the corner, one way that goes into it: (direction, all 0 if there
    is none; a point just past the edge it may end at)."""
    normal, corners = np.asarray(m.face_normals), np.asarray(m.triangles)
    least, way, aim = np.full((2, len(start)), np.inf), np.zeros((2, len(start), 3)), np.zeros((2, len(start), 3))
    inner = ~m.face_adjacency_convex & (m.face_adjacency_angles > 1e-3)
    pair, ends, f = np.asarray(m.face_adjacency)[inner], np.asarray(m.face_adjacency_edges)[inner], np.asarray(m.faces)
    groove = np.zeros(f.shape, bool)                                        # is the edge across from each corner of each triangle the bottom of a groove?
    for t in pair.T:
        groove[t, ((f[t] != ends[:, :1]) & (f[t] != ends[:, 1:])).argmax(axis=1)] = True
    for i, tri in boxes(m).pairs(start - limit, start + limit):
        to = corners[tri] - start[i, None]                                  # where does each triangle cross the plane square to the corner?
        off = (to * along[i, None]).sum(axis=2)
        up = off > 0
        cross = up.any(axis=1) & ~up.all(axis=1)
        i, tri, to, off, up = i[cross], tri[cross], to[cross], off[cross], up[cross]
        k = np.arange(len(i))
        lone = np.where(up.sum(axis=1) == 1, up.argmax(axis=1), (~up).argmax(axis=1))      # the corner on its own side of the plane
        a, b = (to[k, lone] + (to[k, o] - to[k, lone]) * (off[k, lone] / (off[k, lone] - off[k, o]))[:, None] for o in ((lone + 1) % 3, (lone + 2) % 3))
        d = b - a
        long = np.maximum(np.linalg.norm(d, axis=1), 1e-12)
        share = np.clip(-(a * d).sum(axis=1) / long**2, 0, 1)
        past = np.clip(share, *np.minimum(0.005 / long, 0.5) * [[1], [-1]] + [[0], [1]])
        go = a + d * share[:, None]
        size = np.maximum(np.linalg.norm(go, axis=1), 1e-9)
        out = (normal[tri] * go).sum(axis=1) / size
        # the shortest way ends square to the surface or at the bottom of a groove. Elsewhere the next triangle is closer
        ends_well = (out > 0.999) | (share > 0) & (share < 1) | (share == 0) & groove[tri, (lone + 2) % 3] | (share == 1) & groove[tri, (lone + 1) % 3]
        for side in (0, 1):
            k = np.flatnonzero(ends_well & (size < limit) & (out > 0.1) & ((normal[faces[i, side]] * go).sum(axis=1) < -0.05 * size))
            rank = size[k] - 1e-4 * out[k]                                  # at the edge between two triangles, take the one it goes through most squarely
            last = np.argsort(-rank, kind="stable")
            last = last[rank[last] < least[side, i[k[last]]]]
            k, n = k[last], i[k[last]]
            least[side, n], way[side, n], aim[side, n] = rank[last], go[k] / size[k, None], start[n] + a[k] + d[k] * past[k, None]
    return way, aim


def thin_starts(m, limit, curve):
    """Short lines on the surface where thin material starts: (which edge of the mesh, number of the piece on it, its middle, half its length, the way it runs,
    the way through the part, the triangle, slack). A sheet starts at an inside corner. A blended sheet has no corner, so follow the line where it gets thinner
    than the limit. Also returns the thin corners of the bends: (corner, thickness)."""
    v, f, normal = np.asarray(m.vertices), np.asarray(m.faces), np.asarray(m.face_normals)
    pair, ends, bend = np.asarray(m.face_adjacency), np.asarray(m.face_adjacency_edges), np.asarray(m.face_adjacency_angles)
    sharp, smooth = (~m.face_adjacency_convex & (bend > low) & (bend <= high) for low, high in ((0.5, 9), (1e-3, 0.5)))
    a, b = v[ends[sharp]].transpose(1, 0, 2)
    line, piece, middle, half = in_short(a, b, limit)
    along, faces = unit(b - a)[line], pair[sharp][line]
    sides, both = [], []
    for face, look, aim in zip(faces.T, *ways_out(m, middle, along, faces, limit + 0.1)):
        off = np.cross(normal[face], along)
        off *= 0.005 * np.sign(((v[f[face]].mean(axis=1) - middle) * off).sum(axis=1))[:, None]      # a hair away from the corner, on this face
        thick, some = np.full(len(look), np.inf), look.any(axis=1)
        for again in (False, True):                                         # from one pointed groove to another, a line beside the first point can miss the second
            go = np.flatnonzero(some & np.isinf(thick))
            look[go] = unit(aim[go] - middle[go] - off[go]) if again else look[go]
            real = sight(m, middle[go] + off[go], look[go], face[go], limit, curve)[1]
            thick[go] = np.where(real < limit - 1e-3, real, np.inf)
        sides.append([line, piece, middle + off, half, along, look, face])
        both.append(thick)
    twice = (both[0] < both[1] + 1e-3) & (both[1] < both[0] + 1e-3) & ((sides[0][5] * sides[1][5]).sum(axis=1) < 0.9)      # one cut for each corner, on its thinner side
    first = both[0] <= both[1] + 1e-3
    lines = []
    for i, keep in enumerate((first, ~first | twice)):                      # both sides, if the two ways are different and as thin as each other
        sides[i][0] = line + i * sharp.sum()
        sides[i][5] = np.where((keep & np.isfinite(both[i]))[:, None], sides[i][5], 0)
        lines.append(sides[i])
    near, known, thin, through, far_side = np.zeros(len(f), bool), np.zeros(len(v), bool), np.zeros(len(v), bool), np.zeros_like(v), np.zeros(len(v))
    near[pair[smooth]] = True
    gentle, face = pair[bend <= 0.5], np.flatnonzero(near)
    while True:                                                             # is the part thin at the corners of each bend? Then look at the triangles round there too
        fresh = np.zeros(len(v), bool)
        fresh[f[face]] = True
        at = np.flatnonzero(fresh & ~known)                                 # all the triangles looked at round these are new too, so leave out the rest
        if not len(at):
            break
        corner, own = f[face].ravel(), np.repeat(face, 3)
        look, middle = (np.column_stack([np.bincount(corner, x, len(v)) for x in y[own].T])[at] for y in (-normal, v[f].mean(axis=1)))
        look, inward = unit(look), middle / np.bincount(corner, minlength=len(v))[at, None] - v[at]
        inward -= (inward * look).sum(axis=1)[:, None] * look               # along the surface: on a waist, straight to the middle of the triangles goes outside the part
        inward *= np.minimum(1, 0.01 / np.maximum(np.linalg.norm(inward, axis=1), 1e-9))[:, None]
        begin = v[at] + inward + 0.005 * look                               # just inside the part
        far, back = first_hit(m, begin, look, np.full((len(at), 2), -1), limit + 0.1)
        ok = np.isfinite(far) & ((normal[back] * look).sum(axis=1) > 0.1)
        far[ok] = curve.thickness(far[ok] + 0.005, (back[ok], begin[ok] + look[ok] * far[ok, None]))
        ok &= far < limit - 1e-3
        known[at], thin[at], through[at], far_side[at] = True, ok, look, far
        spread, last = near & thin[f].any(axis=1), near.copy()
        near[gentle[spread[gentle].any(axis=1)]] = True
        face = np.flatnonzero(near & ~last)
    face = np.flatnonzero(near)
    face = face[thin[f[face]].any(axis=1) & ~thin[f[face]].all(axis=1)]
    lone = np.where(thin[f[face]].sum(axis=1) == 1, thin[f[face]].argmax(axis=1), (~thin[f[face]]).argmax(axis=1))      # the corner that differs from the other two
    tip, *rest = (v[f[face, (lone + i) % 3]] for i in range(3))
    is_thin = thin[f[face, lone]][:, None]
    ends = [np.where(is_thin, tip, p) + unit(np.where(is_thin, p - tip, tip - p)) * np.minimum(0.005, np.linalg.norm(p - tip, axis=1)[:, None] / 2) for p in rest]
    line, piece, middle, half = in_short(*ends, limit)
    look = unit((through[f[face]] * thin[f[face]][:, :, None]).sum(axis=1))
    lines.append([line + 2 * sharp.sum(), piece, middle, half, unit(ends[1] - ends[0])[line], look[line], face[line]])
    slack = np.repeat([0, 0.02], [2 * len(lines[0][0]), len(line)])         # just past a thin corner, the part may already be a hair over the limit
    at = np.flatnonzero(thin)
    return [np.concatenate(x) for x in zip(*lines)] + [slack], (at, far_side[at])


def unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)


def groups(pairs, n):
    """Things 0 to n - 1, some in pairs. Returns how many groups that makes and which group each thing is in."""
    return connected_components(coo_matrix((np.ones(len(pairs)), pairs.T), shape=(n, n)), directed=False)


class ThinCuts:
    """Short straight cuts through the part, side by side along every line where thin material starts. Each goes from the surface to the far side."""
    def __init__(self, m, limit):
        self.limit, self.curve = limit, (curve := Round(m))
        (line, piece, start, half, along, look, face, slack), self.bend = thin_starts(m, limit, curve)
        thick, real = np.full((2, len(line)), np.inf)
        go = np.flatnonzero(look.any(axis=1))
        flat, true = sight(m, start[go], look[go], face[go], limit, curve)
        go, flat, true = (x[np.where(slack[go] > 0, np.minimum(flat, true), true) < limit + slack[go] - 1e-3] for x in (go, flat, true))
        thick[go], real[go] = flat, true
        self.close_corners(line, piece, start, half, along, look, thick, real)
        start, self.half, self.along, self.look, self.thick, self.real = (x[np.isfinite(thick)] for x in (start, half, along, look, thick, real))
        self.across = unit(np.cross(self.along, self.look))
        self.start = start
        if len(start):
            self.join()

    def join(self):
        """Two cuts side by side can lean a little differently, and then there is a gap between their far ends. So where the ends of cuts meet, make them the same."""
        side = self.along * self.half[:, None]
        end, look, deep = np.stack([self.start - side, self.start + side], axis=1).reshape(-1, 3), np.repeat(self.look, 2, axis=0), np.repeat(self.thick, 2)
        a, b = cKDTree(end).query_pairs(0.015, output_type="ndarray").T
        close = np.linalg.norm(end[a] - end[b], axis=1) < np.minimum(self.half[a // 2], self.half[b // 2])      # on a fine wire the cuts are only 0.002 mm wide
        same = close & ((look[a] * look[b]).sum(axis=1) > 0.7)
        many, near = groups(np.column_stack([a, b])[same], len(end))
        end, shared = (np.column_stack([np.bincount(near, x) for x in y.T])[near] / np.bincount(near)[near, None] for y in (end, look))
        shared, most = unit(shared), np.zeros(many)
        np.maximum.at(most, near, deep / np.maximum((look * shared).sum(axis=1), 0.7))      # at a corner the shared way leans, so it is longer
        end, look, deep = end.reshape(-1, 2, 3), shared.reshape(-1, 2, 3), most[near].reshape(-1, 2, 1)
        self.edge = np.concatenate([end, end + look * deep], axis=1)        # the four corners: two on the near side, two on the far side
        self.middle = self.edge.mean(axis=1)
        free, out = np.ones(len(near), bool), np.stack([-self.along, self.along], axis=1).reshape(-1, 3)
        goes_on = same & ((out[a] * out[b]).sum(axis=1) < -0.5)
        free[a[goes_on]] = free[b[goes_on]] = False
        free, number = free.reshape(-1, 2), np.arange(len(end))
        flat = (look[:, 0] * look[:, 1]).sum(axis=1) > 0.995
        level = [end - 0.03 * look, end, end + look * deep, end + (deep + 0.03) * look]      # a little past the part on both sides
        past = [np.stack(x, axis=1) for way, i in ((-0.02, 0), (0.02, 1)) for x in [(y[:, i] + way * self.along, y[:, i]) for y in (level[0], level[3])]]
        quads = [(level[0], level[3], flat), *((level[i], level[i + 1], ~flat) for i in range(3)),      # a twisted cut needs an edge right along the surface
                 (past[0], past[1], free[:, 0]), (past[2], past[3], free[:, 1])]      # and past an end where no other cut carries on
        self.skin = SimpleNamespace(triangles=np.vstack([np.stack(t, axis=1)[some] for a, b, some in quads for t in ((a[:, 0], a[:, 1], b[:, 0]), (a[:, 1], b[:, 1], b[:, 0]))]))
        self.of = np.concatenate([number[some] for *_, some in quads for _ in range(2)])      # which cut each triangle belongs to

    def close_corners(self, line, piece, start, half, along, look, thick, real):
        """At the corner of a square tube you look along the next wall, not through this one. So when two thin lines meet, carry both on up to the corner."""
        seen = np.flatnonzero(np.isfinite(thick))
        many = line.max(initial=-1) + 1
        low, high = np.full(many, len(line)), np.full(many, -1)
        np.minimum.at(low, line[seen], seen)
        np.maximum.at(high, line[seen], seen)
        k = np.flatnonzero(high >= 0)                                       # the pieces of a line come one after the other, so these are the first and last of it
        low, high, first = low[k], high[k], np.searchsorted(line, k)
        last = np.searchsorted(line, k, side="right") - 1
        size = 2 * half[low]
        near = np.column_stack([low - first, last - high]) * size[:, None]
        points = np.stack([start[first] - along[first] * half[first, None], start[last] + along[last] * half[last, None]], axis=1)
        k, end = np.nonzero(near <= self.limit)
        if len(k) > 1:
            meets = np.unique([j for pair in cKDTree(points[k, end]).query_pairs(0.03) if k[pair[0]] != k[pair[1]] for j in pair]).astype(int)
            for j in meets[near[k[meets], end[meets]] > 0]:
                here, like = (slice(first[k[j]], low[k[j]]), low[k[j]]) if end[j] == 0 else (slice(high[k[j]] + 1, last[k[j]] + 1), high[k[j]])
                look[here], thick[here], real[here] = look[like], thick[like], real[like]

    def sheets(self, k):
        """These cuts as triangles, two for each."""
        a, b, c, d = self.edge[k].transpose(1, 0, 2)
        return np.stack([a, b, c], axis=1), np.stack([b, d, c], axis=1)

    def between(self, p, q, which=False):
        """Is there a cut between p and q? With which, also returns every (line, cut, how far along) that meet."""
        out, seen = np.zeros(len(p), bool), [(np.zeros(0, int), np.zeros(0, int), np.zeros(0))]
        for line, tri, t in meets(self.skin, p, q - p):
            out[line] = True
            seen.append((line, self.of[tri], t))
        return (out, *(np.concatenate(x) for x in zip(*seen))) if which else out


def pairs_of(a, b):
    """Each pair of corners once, whichever way round it was given, and which of those every (a, b) is."""
    low, high = np.minimum(a, b).astype(np.int64), np.maximum(a, b).astype(np.int64)
    key, which = np.unique(low << 32 | high, return_inverse=True)           # one number for each pair sorts much faster than two columns
    return np.column_stack([key >> 32, key & 0xFFFFFFFF]), which


def refine(v, f, cuts, size):
    """Halve the triangles close to a cut until their sides are short. A big flat face has too few corners to show on which side of a cut it is.
    Returns the corners, the triangles, and which triangle each one was a part of."""
    done, total, own = [], len(v), np.arange(len(f))
    while len(f):
        p = v[f]
        side = np.linalg.norm(p - np.roll(p, -1, axis=1), axis=2)
        long, split = np.flatnonzero(side.max(axis=1) > size), np.zeros(len(f), bool)
        for _, i in Boxes(p[long].min(axis=1), p[long].max(axis=1)).pairs(cuts.edge.min(axis=1) - 0.03, cuts.edge.max(axis=1) + 0.03):
            split[long[i]] = True
        done.append(np.column_stack([f, own])[~split])
        f, own, longest = f[split], np.tile(own[split], 2), side[split].argmax(axis=1)
        a, b, c = (f[np.arange(len(f)), (longest + i) % 3] for i in range(3))
        ends, new = pairs_of(a, b)
        v, new = np.vstack([v, v[ends].mean(axis=1)]), len(v) + new
        f = np.vstack([np.column_stack([a, new, c]), np.column_stack([new, b, c])])
    _, first, same = np.unique(v[total:], axis=0, return_index=True, return_inverse=True)      # neighbours halved in different rounds make the same point twice
    done = np.vstack(done)
    return v, np.append(np.arange(total), total + first[same.ravel()])[done[:, :3]], done[:, 3]


def links_inside(cuts, mesh, start, look, limit):
    """Look through the solid from each start. Returns (number of the start, corner of the triangle it sees), when no cut is in between."""
    v, f, normal = mesh.vertices, mesh.faces, mesh.normal
    far, face = first_hit(mesh, start, look, np.full((len(start), 2), -1), limit)
    ok = np.flatnonzero(np.isfinite(far) & ((normal[face] * look).sum(axis=1) > 0))      # it has to leave the solid there, not enter it
    end = start[ok] + look[ok] * far[ok, None]
    clear = ~cuts.between(start[ok], end)
    ok, end = np.repeat(ok[clear], 3), np.repeat(end[clear], 3, axis=0)
    corner = f[face[ok[::3]]].ravel()
    clear = ~cuts.between(end, v[corner])
    return np.column_stack([ok, corner])[clear]


def joints(m, limit, every=False):
    """Find where something thinner than the limit is all that joins two blocks. Cut the part at every place where thin material starts, whatever the shape
    of the sheet: flat, round a hub, a tube, or blended into the blocks. A fin, a lip or a thin wall falls off and is thin itself, so it never counts.
    Only when two pieces thicker than the limit come apart is the thin material between them a joint. Returns (thickness, kind, place, its triangles).
    Also lists each wire that has something stronger beside it, as the kind "a wire". Without every, it stops after a rough look if nothing comes apart."""
    cuts = ThinCuts(m, limit)
    if not len(cuts.start) or not every and not take_apart(m, cuts, 2 * limit):      # a rough look is quick, and more likely to see too many joints than too few
        return []
    return take_apart(m, cuts, limit / 2, True)


def take_apart(m, cuts, size, wires=False):
    """Cut the part, see which pieces are left, and list the joints between those thicker than the limit. Size is how finely to split the triangles near a cut.
    With wires, also list the wires that go from a piece back to the same piece."""
    limit, many = cuts.limit, len(cuts.start)
    v, f, origin = refine(np.asarray(m.vertices), np.asarray(m.faces), cuts, size)
    p, q, r = v[f].transpose(1, 0, 2)
    normal = np.cross(q - p, r - p)
    split = SimpleNamespace(vertices=v, faces=f, triangles=v[f], normal=unit(normal))
    whole = SimpleNamespace(vertices=v, faces=np.asarray(m.faces), triangles=np.asarray(m.triangles), normal=np.asarray(m.face_normals))
    edge, which = pairs_of(f.ravel(), np.roll(f, -1, axis=1).ravel())
    parted, line, cut, along = cuts.between(v[edge[:, 0]], v[edge[:, 1]], which=True)
    where = np.full(len(edge), 0.5)
    where[line] = along
    where = np.where(edge[which, 0] == f.ravel(), where[which], 1 - where[which]).reshape(-1, 3)      # how far along each side of each triangle the cut is
    tip = where * (1 - np.roll(where, 1, axis=1))                           # the share of a triangle that a cut takes off at each corner
    links, across, total = [edge[~parted]], edge[line], len(v)              # two corners belong together when no cut goes between them

    for way in (-1, 1):                                                     # and so do the near and the far surface on one side of a cut
        beside = cuts.middle + way * 0.0025 * cuts.across
        links += [links_inside(cuts, split, beside, look, limit) + [total, 0] for look in (cuts.look, -cuts.look)]
        total += many

    def pieces():
        """Which piece each point is in, the pieces on both sides of each cut edge, and whether each piece is thicker than the limit."""
        count, label = groups(np.vstack(links), total)
        side = label[across]
        many = np.maximum(np.bincount(side.ravel(), minlength=count), 1)    # measure volume from the middle of a piece's own cuts, so its open ends add nothing
        centre = np.column_stack([np.bincount(side.ravel(), np.repeat(x, 2), count) for x in cuts.middle[cut].T]) / many[:, None]
        of = label[f]
        odd = of != np.roll(of, -1, axis=1)
        lone = odd & np.roll(odd, 1, axis=1)                                # a corner on its own side of a cut gets the tip, its neighbour the rest
        share = np.where(lone, tip, np.where(np.roll(lone, 1, axis=1), 1 - np.roll(tip, 1, axis=1), 0))
        share[~odd.any(axis=1)] = 1, 0, 0
        share[odd.all(axis=1)] = 1 / 3
        area = np.linalg.norm(normal, axis=1)[:, None] / 2 * share
        volume = ((p[:, None] - centre[of]) * normal[:, None]).sum(axis=2) / 6 * share
        area, volume = (np.bincount(of.ravel(), x.ravel(), count) for x in (area, volume))
        return label, side, 2 * volume > limit * area                       # a plate of thickness t has volume = t x area / 2

    label, side, solid = pieces()
    apart = np.unique(side[solid[side]])
    if len(apart) < (1 if wires else 2):
        return []
    rng, of, seen, roomy = np.random.default_rng(0), label[f[:, 0]], [], []
    walls = np.vstack([whole.triangles, *cuts.sheets(np.arange(many))])
    for piece in apart:                                                     # before calling them separate, try to see from one to the other through the solid
        face = np.flatnonzero(of == piece)
        area = np.cumsum(np.linalg.norm(normal[face], axis=1))
        face = np.repeat(face[np.searchsorted(area, (np.arange(50) + 0.5) / 50 * area[-1])], 4)
        look = unit(rng.normal(size=(len(face), 3)) * (np.arange(len(face)) % 4 > 0)[:, None] - 1.5 * split.normal[face])
        start, here = split.triangles[face].mean(axis=1), np.arange(len(face)) + total
        own = np.column_stack([np.repeat(here, 3), f[face].ravel()])
        links += [links_inside(cuts, whole, start, look, float(np.linalg.norm(m.extents)) + 1) + [total, 0], own[~cuts.between(np.repeat(start, 3, axis=0), v[own[:, 1]])]]
        seen.append(here[::4])                                              # a block has room for a ball as wide as the limit, clear of the surface and the cuts
        roomy.append(~touching(start[::4] - split.normal[face[::4]] * (limit / 2 + 0.002), walls, limit / 2))
        total += len(face)
    label, side, solid = pieces()
    solid &= np.bincount(label[np.concatenate(seen)], np.concatenate(roomy), len(solid)) > 0
    return name_joints(m, cuts, cut, side, solid, label, split, origin, wires)


def name_joints(m, cuts, cut, side, solid, label, split, origin, wires):
    """Turn the pieces on both sides of each cut edge into a list of joints. Two tabs between the same two blocks are two joints."""
    v, f, rows = split.vertices, split.faces, []
    parted = side[:, 0] != side[:, 1]
    side, cut = side[parted], cut[parted]
    at_block = np.unique(cut[solid[side].any(axis=1)])                      # the others are creases in the middle of a sheet or along a wire

    def strips(k):
        """The rows of cuts among these, and how wide the widest one is: from the end that is farthest out to the one farthest from that."""
        middle, half = cuts.middle[k], cuts.along[k] * cuts.half[k, None]
        strip, wide = groups(cKDTree(middle).query_pairs(1.2 * cuts.limit, output_type="ndarray"), len(k))[1], 0
        for one in np.unique(strip):
            ends = np.vstack([middle[strip == one] - half[strip == one], middle[strip == one] + half[strip == one]])
            out = ends[np.linalg.norm(ends - ends.mean(axis=0), axis=1).argmax()]
            wide = max(wide, np.linalg.norm(ends - out, axis=1).max())
        return strip, wide

    def add(k, thin, kind=None):
        """One more joint: these cuts, and the thin pieces that go with them."""
        k = k[np.isin(k, at_block)]
        (strip, wide), middle = strips(k), cuts.middle[k]
        kind = kind or ("a sheet" if wide >= cuts.limit else "a neck")
        here = np.flatnonzero(strip == strip[cuts.real[k].argmin()])
        place = middle[here[np.linalg.norm(middle[here] - middle[here].mean(axis=0), axis=1).argmin()]]
        least, (corner, far) = cuts.real[k].min(), cuts.bend
        waist = np.flatnonzero(thin[label[corner]] & (far < least - 1e-3))  # a blended sheet is thinnest somewhere between its cuts
        if len(waist):
            least, place = far[waist].min(), v[corner[waist[far[waist].argmin()]]]
        skin = np.flatnonzero(thin[label[f]].any(axis=1))
        if kind != "a sheet" and len(skin):                                 # a wire that leaves a block at an edge looks too thin there, so measure across the wire
            face, one = np.unique(origin[skin], return_index=True)
            start, look = split.triangles[skin[one]].mean(axis=1), -split.normal[skin[one]]
            across = sight(m, start, look, face, cuts.limit, cuts.curve)[1]
            if np.isfinite(across).any():
                least, i = across.min(), across.argmin()
                place = start[i] + look[i] * least / 2
        rows.append((float(least), kind, place, np.vstack([split.triangles[skin], *cuts.sheets(k)])))

    if wires:                                                               # those that go from a block back to the same block
        sheet, end = groups(side[~solid[side].any(axis=1)], len(solid))[1], solid[side].sum(axis=1) == 1
        block, wire = (np.where(solid[side[end]] == is_block, side[end], 0).sum(axis=1) for is_block in (True, False))
        for name in np.unique(sheet[wire]):
            k = np.unique(cut[end][sheet[wire] == name])
            strip, wide = strips(k)
            if len(np.unique(block[sheet[wire] == name])) == 1 and strip.any() and wide < 1.5 * cuts.limit:      # a slanted one is wider at its ends
                add(k, (sheet == name) & ~solid, "a wire")
    while len(cut):                                                         # a fin on a hinge, or a pane in a frame, hangs from one piece only: leave it out
        pairs = np.unique(np.sort(side, axis=1), axis=0)
        loose = ((np.bincount(pairs.ravel(), minlength=len(solid)) == 1) & ~solid)[side].any(axis=1)
        if not loose.any():
            break
        side, cut = side[~loose], cut[~loose]
    sheet = groups(side[~solid[side].any(axis=1)], len(solid))[1]
    held = {}                                                               # each sheet, or line where two blocks meet -> the blocks it holds and its cuts
    for (a, b), i in zip(side.tolist(), cut.tolist()):
        blocks, mine = held.setdefault((min(a, b), max(a, b)) if solid[a] and solid[b] else sheet[b] if solid[a] else sheet[a], (set(), set()))
        blocks.update(x for x in (a, b) if solid[x])
        mine.add(i)
    found = {}
    for name, (blocks, mine) in held.items():
        if len(blocks) > 1:
            found.setdefault(frozenset(blocks), {})[name] = np.array(sorted(mine))
    for names in found.values():
        used = np.unique(np.concatenate([*names.values()]))
        same = [cKDTree(cuts.middle[used]).query_pairs(3 * cuts.limit, output_type="ndarray")]      # cuts side by side belong to one joint
        for name, mine in names.items():
            if not isinstance(name, tuple):                                 # and so do all the cuts round one sheet
                at = np.searchsorted(used, mine)
                same.append(np.column_stack([at, np.full(len(at), at[0])]))
        many, joint = groups(np.vstack(same), len(used))
        for k in (used[joint == number] for number in range(many)):
            thin = [name for name, mine in names.items() if not isinstance(name, tuple) and np.isin(mine, k).any()]
            add(k, np.isin(sheet, thin) & ~solid)
    return rows


def touching(points, triangles, reach=0.05):
    """Which of these points lie on these triangles."""
    on = np.zeros(len(points), bool)
    for i, j in Boxes(triangles.min(axis=1) - reach, triangles.max(axis=1) + reach).pairs(points, points):
        on[i[np.linalg.norm(trimesh.triangles.closest_point(triangles[j], points[i]) - points[i], axis=1) < reach]] = True
    return on


def close_calls(p, q, limit):
    """How far the corners of two outlines are from the other outline, and which corners. Leaves out those well over the limit.
    Takes a few points at a time with only the edges near them: all points with all edges needs gigabytes on a long outline."""
    far, corner = [np.zeros(0)], [np.zeros((0, 2))]
    for a, b in ((p, q), (q, p)):
        start, step = b[:-1], np.diff(b, axis=0)
        low, high = np.minimum(start, b[1:]) - limit, np.maximum(start, b[1:]) + limit
        for part in np.array_split(a, len(a) // 50 + 1):
            near = ((low <= part.max(axis=0)) & (high >= part.min(axis=0))).all(axis=1)
            if near.any():
                d, look = step[near], part[:, None] - start[near]
                along = np.clip((look * d).sum(axis=2) / np.maximum((d**2).sum(axis=1), 1e-12), 0, 1)
                far.append(np.linalg.norm(look - along[:, :, None] * d, axis=2).min(axis=1))
                corner.append(part)
    return np.concatenate(far), np.vstack(corner)


def nearest(p, q, limit):
    """The least distance between two outlines, or infinite when it is well over the limit. The nearest point is always a corner of one of them."""
    return float(close_calls(p, q, limit)[0].min(initial=np.inf))


def webs(loops, limit, skip=None):
    """Thin material between a hole and the outside, or between two holes, in one cut. Returns (thickness, hole centre).
    skip says which points to leave out."""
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
            far, corner = close_calls(p, q, limit)
            close = far < limit - 1e-3
            if skip and close.any():
                close[close] = ~skip(corner[close])
            if close.any():
                best.append((float(far[close].min()), tuple(((box[i][0] + box[i][1]) / 2).round(1) + 0.0)))
    return best


def thinnest_web(cuts, limit, joined):
    """Only count a web that stays thin over some height. Just under a rounded rim every cut is thin, and that is fine.
    The blades of a flexure lie between two holes too, so leave out the sheets that join two blocks: those have their own check."""
    def on_a_sheet(corner):
        return touching(np.column_stack([corner, np.full(len(corner), height)])[:, np.argsort(cuts.turn)], joined)

    best, run = [], {}                                                      # run: hole centre -> (where it got thin, thinnest so far)
    for height in sorted(cuts):
        now = {}
        for gap, centre in webs(cuts[height], limit, on_a_sheet if len(joined) else None):
            start, least = run.get(centre, (height, gap))
            now[centre] = min(start, now.get(centre, (height, gap))[0]), min(least, gap, now.get(centre, (height, gap))[1])
        run = now
        best += [(least, "the hole", c) for c, (start, least) in run.items() if height - start >= limit]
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

    def solid_near(height, point, reach):
        """Is there material this close to the point in one cut? The box round a ring or a slanted disc also covers the air beside it."""
        p, q = cut(height)[1:3]
        a, d = p - point, q - p
        along = np.clip(-(a * d).sum(axis=1) / np.maximum((d**2).sum(axis=1), 1e-12), 0, 1)
        return np.linalg.norm(a + along[:, None] * d, axis=1).min(initial=np.inf) <= reach or crossings(point, p, q) % 2 == 1

    def same_until(height):
        """If every wall is upright here, the outline stays the same up to this height."""
        now = (low <= height) & (high > height)
        return min(high[now].min(), low[low > height].min(initial=np.inf)) if now.any() and (np.abs(upright[now]) < 1e-9).all() else height

    upright = np.asarray(m.face_normals) @ np.asarray(frame, float)[2]
    cut.spots, cut.same_until, cut.solid_near = spots, same_until, solid_near
    return cut


def thinnest_waist(m, limit, joined):
    """Slice the part in all three directions. A tiny outline that grows on both sides is a neck. If it ends on one side it is only a tip.
    Leaves out the wires that join two blocks: those have their own check."""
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
                        if not len(near) or not cut.solid_near(h, (a + b) / 2, 1.5 * limit + (b - a).max() / 2):
                            grows -= 1
                            break
                        i = near[(hi - lo)[near].max(axis=1).argmax()]
                        a, b = lo[i], hi[i]
                        if (b - a).max() >= limit:
                            break
                    grows += 1
                if grows == 2:
                    place = np.insert((low + high) / 2, axis, height) + 0.0
                    best.append((float((high - low).max()), "a neck", place))
    return [spot for spot, on in zip(best, touching(np.reshape([spot[2] for spot in best], (-1, 3)), joined, 0.6 * limit)) if not on]


def thin_rows(m, min_wall, hinges, wires, tol, cuts):
    """One row per hinge and wire in the brief, then one for the thinnest spot. A sheet or a wire that is all that joins two blocks can be a mistake or meant,
    and the file cannot say which. So it fails until the brief names it. What the brief names leaves the limit for the rest of the part as it was."""
    limit, seen, rows, wanted, option = 0.4 if min_wall is None else min_wall, {}, [], {}, {"a sheet": "hinge", "a neck": "wire", "a wire": "wire"}
    for name, asked in (("hinge", hinges), ("wire", wires)):                # --hinge 0.3 twice means the same as --hinge 0.3 2
        for thick, *count in asked:
            wanted[name, thick] = wanted.get((name, thick), 0) + (int(count[0]) if count else 1)

    def found_at(deep, every=bool(wires)):
        if (deep, every) not in seen:
            seen[deep, every] = joints(m, deep, every) if deep > 0 else []
        return seen[deep, every]

    def named(joint):
        """Which hinge or wire of the brief this joint is, or None."""
        near = [(abs(joint[0] - thick), (name, thick)) for name, thick in wanted if name == option[joint[1]]]
        return min(near)[1] if near and min(near)[0] <= tol + 1e-3 else None

    for (name, thick), count in wanted.items():
        for deep in (limit, max(limit, thick + tol + 0.1)):                 # a hinge can be thicker than the limit, so look deeper if it is not there
            found = [joint for joint in found_at(deep) if named(joint) == (name, thick)]
            if len(found) >= count:
                break
        text = "; ".join("{:.2f} at ({:.1f}, {:.1f}, {:.1f})".format(t, *(at + 0.0)) for t, _, at, _ in found[:4]) + (f"; and {len(found) - 4} more" if len(found) > 4 else "")
        rows.append((f"{name} {thick:g}", f"joins two blocks, {count} of them", f"{len(found)} found{': ' * bool(found)}{text}", len(found) == count))
    if limit <= 0:
        return rows
    known = [joint for joint in found_at(limit) if joint[1] != "a wire" or named(joint)]
    joined = np.vstack([np.zeros((0, 3, 3)), *(joint[3] for joint in known)])
    waists, rest = thinnest_waist(m, limit, joined), thinnest_neck(m, limit, joined) + thinnest_web(cuts, limit, joined)
    loose = [joint for joint in found_at(limit) or found_at(limit, bool(waists)) if named(joint) is None]
    bad = [joint for joint in loose if joint[1] != "a wire"]
    for joint in loose:                                                     # nothing falls apart without a wire beside something stronger, so that is bad only if the slices see it too
        if joint[1] == "a wire":
            on = touching(np.reshape([spot[2] for spot in waists], (-1, 3)), joint[3], 0.6 * limit)
            waists = [spot for spot, here in zip(waists, on) if not here]
            bad += [joint] * bool(on.any())
    say = lambda t, kind, at: f"{t:.2f} at {kind} at ({', '.join(f'{x:.1f}' for x in np.asarray(at) + 0.0)})"
    text = []
    for name in ("hinge", "wire"):
        if mine := [joint for joint in bad if option[joint[1]] == name]:
            least, kind, place, _ = min(mine, key=lambda joint: joint[0])
            same = sum(abs(joint[0] - least) <= tol and option[joint[1]] == name for joint in loose)
            text.append((least, f"{say(least, kind, place)}{'' if kind == 'a wire' else ', which is all that joins two blocks'}. Make it thicker. "
                         f"Only if it is meant to {'be that thin' if kind == 'a wire' else 'bend or snap off'}, add --{name} {least:.2f}{f' {same}' if same > 1 else ''}"))
    if rest := rest + waists:
        thin = min(rest, key=lambda spot: spot[0])
        text.append((thin[0], say(*thin)))
    return rows + [("thinnest spot", f"{limit:g} or more", "; also ".join(t for _, t in sorted(text)) or f"nothing{' else' * bool(wanted)} thinner found", not text)]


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


def check(path, size=None, bodies=1, volume=None, tol=0.05, volume_pct=None, holes=(), axis=2, min_wall=None, hinges=(), wires=()):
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
    if not m.is_volume:
        return rows + [(f"{name} {t[0]:g}", "joins two blocks", "n/a, not a closed solid", False) for name, asked in (("hinge", hinges), ("wire", wires)) for t in asked]
    return rows + thin_rows(m, min_wall, hinges, wires, tol, cuts)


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
    a.add_argument("--min-wall", type=number, help="least material allowed at a neck, beside a hole or in a sheet that joins two blocks, mm (default 0.4). 0 turns it off")
    a.add_argument("--hinge", nargs="+", type=number, action="append", default=[], metavar=("THICKNESS", "COUNT"), help="a thin sheet that is meant to bend or snap off, and how many there are (default 1). The rest of the part keeps --min-wall")
    a.add_argument("--wire", nargs="+", type=number, action="append", default=[], metavar=("THICKNESS", "COUNT"), help="the same for a wire or a small tab, thinner than --min-wall in both directions")
    a.add_argument("--axis", choices="xyz", default="z", help="which way the --hole holes run (default z, up and down)")
    o = a.parse_args(argv)
    if any(len(h) not in (3, 4) for h in o.hole):
        a.error("--hole needs WIDTH X Y, and a DEPTH only if the hole stops")
    for name, asked in (("--hinge", o.hinge), ("--wire", o.wire)):
        if any(len(t) > 2 or t[0] <= 0 or (t[1:] and (t[1] < 1 or t[1] % 1)) for t in asked):
            a.error(f"{name} needs a THICKNESS above 0, and a whole COUNT only if there is more than one")
    if not o.file.exists():
        a.error(f"no such file: {o.file}")
    rows = check(o.file, o.size, o.bodies, o.volume, o.tol, o.volume_pct, o.hole, "xyz".index(o.axis), o.min_wall, o.hinge, o.wire)
    for name, target, measured, ok in rows:
        print(f"{'SKIP' if ok is None else 'PASS' if ok else 'FAIL'} {name:26} target {target}  measured {measured}")
    skipped = [r[0] for r in rows if r[3] is None]
    if skipped:
        print("No target given for:", ", ".join(skipped))
    print("Not checked here:", NOT_CHECKED)
    return 0 if all(r[3] is None or r[3] for r in rows) else 1


if __name__ == "__main__":
    sys.exit(main())

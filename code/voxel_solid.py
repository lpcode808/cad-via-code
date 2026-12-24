"""Voxel solid -> manifold STL, with a well-composed repair pass and a validator.
Install: python -m pip install numpy scipy trimesh
Run:     python voxel_solid.py
Units are millimetres. X length, Y width, Z up. Pitch matches a 0.4 mm nozzle and 0.2 mm layers."""
from pathlib import Path
import collections, json
import numpy as np
from scipy import ndimage as ndi
import trimesh

OUT = Path(__file__).resolve().parent
PITCH = np.array([.4, .4, .2])
SHAPE = (60, 30, 40)                       # 24.0 x 12.0 x 8.0 mm
MAX_BRIDGE_MM = 1.6                        # longest unsupported reach allowed in one layer. Settle it on your printer.
FACE6 = ndi.generate_binary_structure(3, 1)  # 6-connectivity

def make_voxels():
    x, y, z = np.meshgrid((np.arange(SHAPE[0]) + .5) * PITCH[0],
                          (np.arange(SHAPE[1]) + .5) * PITCH[1] - SHAPE[1] * PITCH[1] / 2,
                          (np.arange(SHAPE[2]) + .5) * PITCH[2], indexing='ij')
    body = (np.abs(y) < 4.8) & (z < 3.2)                       # low block
    cab = (np.abs(y) < 3.6) & (z < 6.0) & (x > 6) & (x < 17)   # raised block
    ball = ((x - 20)**2 + (y * 1.0)**2 + (z - 3.2)**2) < 2.8**2 # a round feature
    occ = body | cab | ball
    # one more block that touches only along an edge: this is the trap
    occ |= (np.abs(y - 5.4) < 0.6) & (np.abs(x - 3) < 1.0) & (z > 3.2) & (z < 4.4)
    return occ

def well_compose(occ, envelope=None, max_iter=32):
    """Fill 2x2x2 blocks whose filled or empty cells are not 6-connected."""
    bad = np.zeros(256, bool)
    for code in range(1, 255):
        c = np.array([(code >> i) & 1 for i in range(8)], bool).reshape(2, 2, 2)
        bad[code] = ndi.label(c, FACE6)[1] > 1 or ndi.label(~c, FACE6)[1] > 1
    sl = [(slice(a, occ.shape[0] - 1 + a), slice(b, occ.shape[1] - 1 + b), slice(c, occ.shape[2] - 1 + c))
          for a in (0, 1) for b in (0, 1) for c in (0, 1)]
    filled = 0
    for _ in range(max_iter):
        codes = np.zeros(tuple(s - 1 for s in occ.shape), np.uint8)
        for bit, s in enumerate(sl):
            codes |= occ[s].astype(np.uint8) << bit
        amb = bad[codes]
        if not amb.any():
            return occ, filled
        before = int(occ.sum())
        for s in sl:
            occ[s] |= amb if envelope is None else (amb & envelope[s])
        filled += int(occ.sum()) - before
        if int(occ.sum()) == before:
            raise ValueError('repair would grow past the solid envelope')
    raise ValueError('repair did not converge')

def boundary_mesh(occ):
    """One quad (two triangles) per exposed voxel face, vertices shared on the lattice."""
    p = np.pad(occ, 1)
    verts, faces, index = [], [], {}
    def vid(ix):
        if ix not in index:
            index[ix] = len(verts); verts.append(ix)
        return index[ix]
    for axis in range(3):
        for sign in (-1, 1):
            nb = np.roll(p, -sign, axis=axis)
            exposed = np.argwhere(p & ~nb)
            for cell in exposed:
                c = cell - 1                                   # undo padding
                u, v = [a for a in range(3) if a != axis]
                base = c.copy(); base[axis] += (1 if sign > 0 else 0)
                q = []
                for du, dv in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    k = base.copy(); k[u] += du; k[v] += dv
                    q.append(vid(tuple(k)))
                # orient so the normal points out
                n = np.zeros(3); n[axis] = sign
                a, b, c2 = [np.array(verts[i], float) for i in q[:3]]
                flip = np.dot(np.cross(b - a, c2 - a), n) < 0
                tri = [(q[0], q[2], q[1]), (q[0], q[3], q[2])] if flip else [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
                faces += tri
    v = np.array(verts, float) * PITCH
    v[:, 1] -= occ.shape[1] * PITCH[1] / 2
    return trimesh.Trimesh(v, np.array(faces), process=True)

def validate(mesh, occ):
    if not mesh.is_watertight: raise ValueError('not watertight')
    if not mesh.is_winding_consistent or not mesh.is_volume: raise ValueError('winding or signed volume failed')
    if len(mesh.split(only_watertight=False, repair=False)) != 1: raise ValueError('more than one body')
    adj = mesh.face_adjacency
    nbr = collections.defaultdict(set)
    for a, b in adj: nbr[int(a)].add(int(b)); nbr[int(b)].add(int(a))
    for inc in mesh.vertex_faces:                 # a vertex link must be one connected fan
        inc = {int(i) for i in inc if i >= 0}
        if not inc: continue
        seen = {next(iter(inc))}; todo = list(seen)
        while todo:
            for n in (nbr[todo.pop()] & inc) - seen: seen.add(n); todo.append(n)
        if seen != inc: raise ValueError('non-manifold vertex fan')
    if abs(mesh.bounds[0, 2]) > 1e-9: raise ValueError('base is not on z = 0')
    islands, bridge = 0, 0.0
    for k in range(1, occ.shape[2]):              # layer-by-layer print check
        lab, n = ndi.label(occ[:, :, k])
        for i in range(1, n + 1):
            if not np.any((lab == i) & occ[:, :, k - 1]): islands += 1
        new = occ[:, :, k] & ~occ[:, :, k - 1]
        if new.any():
            d = ndi.distance_transform_edt(~occ[:, :, k - 1], sampling=PITCH[:2])
            bridge = max(bridge, float(d[new].max()))
    return dict(islands=islands, max_bridge_mm=round(bridge, 3))

if __name__ == '__main__':
    occ = make_voxels()
    occ, filled = well_compose(occ, None)
    if ndi.label(occ, FACE6)[1] != 1: raise ValueError('not one 6-connected component')
    mesh = boundary_mesh(occ)
    rep = validate(mesh, occ)
    if rep['islands']: raise ValueError(f"{rep['islands']} new islands")
    if rep['max_bridge_mm'] > MAX_BRIDGE_MM: raise ValueError(f"bridge {rep['max_bridge_mm']} mm is over the {MAX_BRIDGE_MM} mm limit")
    mesh.export(OUT / 'voxel_solid.stl')
    back = trimesh.load(OUT / 'voxel_solid.stl')   # re-open and gate again
    assert back.is_watertight and back.is_volume
    report = dict(cells_filled_by_repair=filled, size_mm=[round(float(e), 3) for e in back.extents],
                  volume_mm3=round(float(back.volume), 2), triangles=len(back.faces), **rep)
    (OUT / 'voxel_report.json').write_text(json.dumps(report, indent=1)); print(report)

"""Show a bad mesh failing the check and the fixed mesh passing it. Writes mesh_check.png.
Install: python -m pip install numpy trimesh matplotlib manifold3d scipy
Run:     python mesh_check_demo.py
The bad mesh is two blocks that touch only along one edge. A slicer cannot tell which side is inside.
The fix is a 0.4 mm overlap so the blocks share a real face, then a boolean union."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np
import trimesh

HERE = Path(__file__).resolve().parent
BOX = 10.0


def block(x, z):
    m = trimesh.creation.box(extents=(BOX, BOX, BOX))
    m.apply_translation((x, 0, z))
    return m


bad = trimesh.util.concatenate([block(0, 0), block(BOX, BOX)])        # corners meet on one edge
bad.merge_vertices()                                                  # shared edge now has 4 faces
good = trimesh.boolean.union([block(0, 0), block(BOX - 0.4, BOX - 0.4)], engine="manifold")


def report(m):
    return [("watertight", m.is_watertight), ("winding consistent", m.is_winding_consistent),
            ("is a solid volume", m.is_volume), ("one body", len(m.split(only_watertight=False, repair=False)) == 1)]


fig = plt.figure(figsize=(12, 5.2), facecolor="#0f1722")
for i, (title, m, color) in enumerate([("Before: blocks touch along one edge", bad, "#e8805f"),
                                       ("After: 0.4 mm overlap, one union", good, "#7fb7a4")]):
    ax = fig.add_subplot(1, 2, i + 1, projection="3d", facecolor="#0f1722")
    tri = m.vertices[m.faces]
    n = m.face_normals
    shade = 0.45 + 0.55 * np.clip(n @ np.array([0.4, -0.5, 0.75]), 0, 1)
    base = np.array(matplotlib.colors.to_rgb(color))
    pc = Poly3DCollection(tri, facecolors=[tuple(base * s) for s in shade], edgecolors="#0f1722", linewidths=0.3)
    ax.add_collection3d(pc)
    ax.set_xlim(-6, 16); ax.set_ylim(-11, 11); ax.set_zlim(-6, 16)
    ax.set_box_aspect((1, 1, 1)); ax.view_init(22, -58); ax.set_axis_off()
    ax.set_title(title, color="#efe9dc", fontsize=13, pad=0)
    rows = report(m)
    for j, (name, ok) in enumerate(rows):
        ax.text2D(0.05, 0.16 - j * 0.045, ("PASS  " if ok else "FAIL  ") + name, transform=ax.transAxes,
                  color="#7fb7a4" if ok else "#f08a6c", fontsize=10.5, family="monospace")
    print(title, "->", {k: v for k, v in rows})
fig.subplots_adjust(left=0, right=1, top=0.95, bottom=0, wspace=0)
fig.savefig(HERE / "mesh_check.png", dpi=110, facecolor=fig.get_facecolor())
print("wrote", HERE / "mesh_check.png")

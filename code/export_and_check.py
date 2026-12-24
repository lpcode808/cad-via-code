"""Build a part with CadQuery, export an STL, re-open the file and check the mesh.
Install: python -m pip install cadquery trimesh numpy
Run:     python export_and_check.py
Units are millimetres. Edit TARGET, EXPECT_VOLUME and the part, then run again. Raises an error on any failed check."""
import cadquery as cq
import numpy as np
import trimesh

TARGET = (40.0, 20.0, 8.0)          # expected X, Y, Z size in mm
TOL = 0.05                          # allowed size error in mm
EXPECT_VOLUME = 6173.8              # mm3, by hand: 40 x 20 x 8 = 6400, minus the 6 mm hole (226.2)

part = (cq.Workplane("XY").box(*TARGET, centered=(True, True, False))
        .faces(">Z").workplane().hole(6.0))
cq.exporters.export(part, "part.stl", tolerance=0.01, angularTolerance=0.05)

mesh = trimesh.load("part.stl")      # re-open the file, not the CadQuery object
mesh.update_faces((mesh.faces != mesh.faces[:, [1, 2, 0]]).all(axis=1))      # drop the zero-size triangles CadQuery leaves on domes and cones
size = mesh.extents
checks = {
    "watertight": bool(mesh.is_watertight),
    "winding consistent": bool(mesh.is_winding_consistent),
    "is a solid volume": bool(mesh.is_volume),
    "one body": len(mesh.split(only_watertight=False, repair=False)) == 1,
    "size matches target": bool(np.allclose(size, TARGET, atol=TOL)),
    "sits on the bed (min z = 0)": abs(mesh.bounds[0][2]) < 1e-6,
    "volume matches the hand sum": bool(mesh.is_volume and abs(mesh.volume - EXPECT_VOLUME) < 0.001 * EXPECT_VOLUME),
}
for name, ok in checks.items():
    print(("PASS " if ok else "FAIL ") + name)
print(f"size {size.round(2).tolist()} mm, volume {mesh.volume:.1f} mm3")
print("not checked here: where the holes are, wall thickness, overhangs, clearance, strength")
if not all(checks.values()):
    raise SystemExit("mesh check failed: fix the model before slicing")

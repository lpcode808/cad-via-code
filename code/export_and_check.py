"""Build a part with CadQuery, export an STL, re-open the file and check the mesh.
Install: python -m pip install cadquery trimesh numpy
Run:     python export_and_check.py
Units are millimetres. Edit TARGET and the part, then run again. Raises an error on any failed check."""
import cadquery as cq
import numpy as np
import trimesh

TARGET = (40.0, 20.0, 8.0)          # expected X, Y, Z size in mm
TOL = 0.05                          # allowed size error in mm

part = (cq.Workplane("XY").box(*TARGET, centered=(True, True, False))
        .faces(">Z").workplane().hole(6.0))
cq.exporters.export(part, "part.stl", tolerance=0.01, angularTolerance=0.1)

mesh = trimesh.load("part.stl")      # re-open the file, not the CadQuery object
size = mesh.extents
checks = {
    "watertight": bool(mesh.is_watertight),
    "winding consistent": bool(mesh.is_winding_consistent),
    "is a solid volume": bool(mesh.is_volume),
    "one body": len(mesh.split(only_watertight=False)) == 1,
    "size matches target": bool(np.allclose(size, TARGET, atol=TOL)),
    "sits on the bed (min z = 0)": abs(mesh.bounds[0][2]) < 1e-6,
    "volume is positive": mesh.volume > 0,
}
for name, ok in checks.items():
    print(("PASS " if ok else "FAIL ") + name)
print(f"size {size.round(2).tolist()} mm, volume {mesh.volume:.1f} mm3")
if not all(checks.values()):
    raise SystemExit("mesh check failed: fix the model before slicing")

"""List the holes in an exported STL or 3MF: how wide, where, and whether they go all the way through.
Install: python -m pip install trimesh numpy scipy networkx lxml
Run:     python find_holes.py part_v1.stl             holes that run up and down
         python find_holes.py part_v1.stl --axis x    holes that run left to right
It cuts the part near the bottom, in the middle and near the top. A through hole shows in all three cuts.
Positions use the coordinates in the file, the same ones your script uses. Millimetres.
Keep check_stl.py in the same folder: this script uses its measuring code. To get PASS or FAIL, use check_stl.py --hole."""
import sys
from pathlib import Path
import trimesh
from check_stl import holes_at, three_cuts

path = sys.argv[1] if len(sys.argv) > 1 else "part_v1.stl"
if not Path(path).exists():
    sys.exit(f"no such file: {path}")
axis = "xyz".index(sys.argv[sys.argv.index("--axis") + 1]) if "--axis" in sys.argv else 2
mesh = trimesh.load(path, force="mesh")
mesh.update_faces((mesh.faces != mesh.faces[:, [1, 2, 0]]).all(axis=1))       # drop zero-size triangles
for name, height in zip(("near the start", "middle", "near the end"), three_cuts(mesh, axis)):
    print(f"{name}, {'xyz'[axis]} = {height:.2f}")
    holes = holes_at(mesh, axis, height)
    for wide, centre in holes:
        print("  hole {:.2f} x {:.2f} wide, centre at ({:.2f}, {:.2f})".format(*wide, *(centre + 0.0)))
    if not holes:
        print("  no hole here")

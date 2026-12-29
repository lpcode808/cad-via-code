"""List the holes in an exported STL or 3MF: how wide, where, and whether they go all the way through.
Install: python -m pip install trimesh numpy scipy networkx lxml
Run:     python find_holes.py part_v1.stl             holes that run up and down
         python find_holes.py part_v1.stl --axis x    holes that run left to right
It cuts the part near the bottom, in the middle and near the top. A through hole shows in all three cuts.
Positions use the coordinates in the file, the same ones your script uses. Millimetres.
Keep check_stl.py in the same folder: this script uses its measuring code. To get PASS or FAIL, use check_stl.py --hole."""
import argparse
import sys
from pathlib import Path
from check_stl import holes_at, load, three_cuts

a = argparse.ArgumentParser(description="List the holes in an exported mesh.")
a.add_argument("file", nargs="?", default="part_v1.stl")
a.add_argument("--axis", choices="xyz", default="z", help="which way the holes run (default z, up and down)")
o = a.parse_args()
if not Path(o.file).exists():
    sys.exit(f"no such file: {o.file}")
try:
    mesh, _, unit = load(o.file)
except Exception as e:                          # a STEP file or half a download each raise something different
    sys.exit(f"{o.file} does not open as a mesh ({type(e).__name__}). Export or download it again")
if not len(mesh.faces):
    sys.exit(f"{o.file} has no triangles in it. Export it again")
if unit:
    print("sizes in mm" + unit)
if not mesh.is_volume:
    print("careful: this file is not a closed solid, so this list can miss a hole. Run check_stl.py on it first")
axis = "xyz".index(o.axis)
for name, height in zip(("near the start", "middle", "near the end"), three_cuts(mesh, axis)):
    print(f"{name}, {o.axis} = {height:.2f}")
    holes = holes_at(mesh, axis, height)
    for wide, centre in holes:
        print("  hole {:.2f} x {:.2f} wide, centre at ({:.2f}, {:.2f})".format(*wide, *(centre + 0.0)))
    if not holes:
        print("  no hole here")

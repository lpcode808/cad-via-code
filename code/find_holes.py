"""List the holes in an exported STL or 3MF: how wide, where, and whether they go all the way through.
Install: python -m pip install trimesh numpy scipy networkx lxml
Run:     python find_holes.py part_v1.stl             holes that run up and down
         python find_holes.py part_v1.stl --axis x    holes that run left to right
It cuts the part near the bottom, in the middle and near the top. A through hole shows in all three cuts.
Positions use the coordinates in the file, the same ones your script uses. Millimetres."""
import sys
from pathlib import Path
import trimesh

path = sys.argv[1] if len(sys.argv) > 1 else "part_v1.stl"
if not Path(path).exists():
    sys.exit(f"no such file: {path}")
axis = "xyz".index(sys.argv[sys.argv.index("--axis") + 1]) if "--axis" in sys.argv else 2
flat = [i for i in range(3) if i != axis]           # the two directions you see when you look along the axis
mesh = trimesh.load(path, force="mesh")
low, high = mesh.bounds[0][axis], mesh.bounds[1][axis]
skin = min(0.2, (high - low) * 0.05)
normal = [float(i == axis) for i in range(3)]
for name, height in (("near the start", low + skin), ("middle", (low + high) / 2), ("near the end", high - skin)):
    cut = mesh.section(plane_origin=[height * n for n in normal], plane_normal=normal)
    boxes = [(loop[:, flat].min(axis=0), loop[:, flat].max(axis=0)) for loop in (cut.discrete if cut else [])]
    print(f"{name}, {'xyz'[axis]} = {height:.2f}")
    holes = 0
    for lo, hi in boxes:
        around = sum(bool((a < lo).all() and (b > hi).all()) for a, b in boxes)
        if around % 2:                              # inside one outline: a hole. Inside a hole: a loose piece.
            holes += 1
            print("  hole {:.2f} x {:.2f} wide, centre at ({:.2f}, {:.2f})".format(*(hi - lo), *((hi + lo) / 2)))
    if not holes:
        print("  no hole here")

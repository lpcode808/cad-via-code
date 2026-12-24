"""CadQuery sample: a box with a through-hole and an edge fillet.

Dimensions are in millimeters (STL units). Export goes to outputs/.
"""

from pathlib import Path

import cadquery as cq

OUT = Path(__file__).resolve().parent / "outputs"
OUT.mkdir(parents=True, exist_ok=True)

# 40 x 30 x 12 mm block, an 8 mm hole through the top face, 2 mm fillet on the four vertical edges
part = (
    cq.Workplane("XY")
    .box(40, 30, 12, centered=(True, True, False))   # bottom face on z = 0, the print bed
    .faces(">Z")
    .workplane()
    .hole(8)
    .edges("|Z")
    .fillet(2)
)

stl_path = OUT / "box_with_hole.stl"
cq.exporters.export(part, str(stl_path))
print(f"wrote {stl_path}")

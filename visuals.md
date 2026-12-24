# Visuals

Every picture here was made on one Linux box from the scripts in `code/`. None is a photo, and none shows a printed part. The spinner and the plate are simplified shapes written for this page.

## A glass of liquid

![A tumbler of amber liquid with condensation droplets on a dark table, rendered in headless Blender with Cycles on the CPU](assets/glass_scene.png "Re-rendered from code/glass_scene.py: 960 by 540 pixels, 48 samples, no denoising, about 10 s on CPU.")

`code/glass_scene.py` builds the tumbler, the liquid and the droplets. It was re-run for this page and gave the same picture as before. The grain is visible because denoising is off. The recipe is [recipe 10](recipes.md).

## A 608 spinner, exploded

![An exploded bearing spinner. A three-lobed coral body with a large centre seat sits below a pale round cap with a short peg pointing down at the seat.](assets/spinner_family.png "code/spinner_family.py writes the STL files. code/render_stills.py renders them.")

The seat is 22.0 mm for a 608 bearing (22 mm outside, 8 mm bore, 7 mm wide). The cap is turned over in the render so its peg points at the seat. The mesh check on the three exported files gave: body watertight, 1 body, 9679.2 mm3. Cap 1 body, 1753.2 mm3. This is an illustration. It is not the part that was printed.

## A clearance plate

![A pale rectangular plate with four round pins in four holes. The gap around each pin grows from left to right: 0.30, 0.40, 0.50 and 0.60 mm.](assets/clearance_plate.png "Four pins in four holes. Only the gap changes. The dots count which gap is which.")

The plate is 2.4 mm thick with 6 mm pins. The four pins are loose bodies, so the mesh check reports 5 bodies for this file, which is correct here. Print a plate like this, find the gap that moves freely without rattling, and write that number into the script (L91). The plate has not been printed.

## A bad mesh and the fixed one

![Two renders side by side. Left: two blocks that touch along one edge fail the watertight, solid volume and one-body checks. Right: the same blocks with a 0.4 mm overlap and a union pass all four checks.](assets/mesh_check.png "code/mesh_check_demo.py: the PASS and FAIL lines are the real trimesh output.")

Two blocks that touch only along an edge look fine in a render. A slicer cannot tell which side of that edge is inside. The fix is a small overlap and a boolean union, so the blocks share a real face. The check that catches this is `is_watertight`, and `is_volume` agrees.

## Regenerate

Each script writes next to itself. Copy the PNG files into `assets/` to update this page.

```bash
python -m pip install cadquery trimesh numpy scipy matplotlib manifold3d bpy   # bpy needs Python 3.13 exactly
python code/spinner_family.py       # writes the three STL files and prints the checks
python code/render_stills.py        # renders the spinner and the plate
python code/mesh_check_demo.py      # writes mesh_check.png
python code/glass_scene.py          # writes glass_scene.png
```

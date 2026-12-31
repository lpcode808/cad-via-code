# Prompt card (tested end to end)

Make **[part]** for **[printer, nozzle, layer height]**. Final size **[W x D x H] mm**, one body, no supports, printed in this orientation: **[face down]**.

Use CadQuery (or build123d if it is already installed) for the solid and keep the script as the master. Put every dimension in one constants block.

Done means, in this order:
1. The script asserts size, single solid and validity, and prints the measured numbers beside the targets.
2. The exported STL is watertight, one body, sits on the bed (minimum Z equal to 0), matches target size, passes the volume check, has every expected round hole in place, and has no neck, hole edge or sheet joining two blocks thinner than the nozzle, except a hinge or a wire the brief names. `code/check_stl.py` in this repository checks these (`--size`, `--volume`, `--hole WIDTH X Y`, `--min-wall 0.4`, `--hinge THICKNESS COUNT` for a sheet that is meant to bend, `--wire THICKNESS COUNT` for a thin wire that is meant; it uses a curve-aware volume allowance by default, or pass `--volume-pct 0.5` for a flat 0.5 percent rule). Say so if you have no slicer to check for empty layers at 0.2 mm.
3. Overhangs stay within 40 degrees, or the report lists each one (checked separately from `code/check_stl.py`).
4. A render from the side the faces point toward, plus one from above.

Stop after three refinement passes and report which check still fails. End the report with three lists: requested, verified, not verified. Do not print or send anything to a printer.

*Tested on (Dec 2026):* a 50 × 30 × 10 mm mounting plate with two 5 mm through-holes and a 1 mm top chamfer, using `CadQuery 2.8.0`, `code/check_stl.py`, `code/find_holes.py`, `trimesh 5.2.6`, and headless `Blender 4.0.2` (Cycles CPU; apt builds without OpenImageDenoiser need `scene.cycles.use_denoising = False`). Mesh-checked and rendered only — not physically printed.

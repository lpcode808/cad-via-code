# Prompt card (not yet tested end to end)

Make **[part]** for **[printer, nozzle, layer height]**. Final size **[W x D x H] mm**, one body, no supports, printed in this orientation: **[face down]**.

Use CadQuery (or build123d if it is already installed) for the solid and keep the script as the master. Put every dimension in one constants block.

Done means, in this order:
1. The script asserts size, single solid and validity, and prints the measured numbers beside the targets.
2. The exported STL is watertight, one body, volume within 0.5 percent of a hand calculation, and minimum Z equal to 0. `code/check_stl.py` in this repository checks these. Say so if you have no slicer to check for empty layers at 0.2 mm.
3. Overhangs stay within 40 degrees, or the report lists each one.
4. A render from the side the faces point toward, plus one from above.

Stop after three refinement passes and report which check still fails. End the report with three lists: requested, verified, not verified. Do not print or send anything to a printer.

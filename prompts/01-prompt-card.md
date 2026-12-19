# Prompt card (not yet tested end to end)

Make **[part]** for **[printer, nozzle, layer height]**. Final size **[W x D x H] mm**, one body, no supports, printed in this orientation: **[face down]**.

Use build123d (or CadQuery if it is already installed) for the solid and keep the script as the master. Put every dimension in one constants block.

Done means, in this order:
1. The script asserts size, single solid and validity, and prints the measured numbers beside the targets.
2. The exported STL is watertight, one body, volume within 0.1 percent of the solid, minimum Z equal to 0, and no empty layers in a slice at 0.2 mm.
3. Overhangs stay within 40 degrees, or the report lists each one.
4. A render from the side the faces point toward, plus one from above.

Stop after three refinement passes and report which check still fails. End the report with three lists: requested, verified, not verified. Do not print or send anything to a printer.

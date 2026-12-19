# Slicing (Orca, Creality CLI)

11 lessons, grouped by stage.

## Stage 8: Slice, colour, hand off

- **A gcode file alone is enough to rebuild a simple part, but a 3MF (model, slicer settings and scale) is better. Cross-check the two, and match the existing profile and spacing when adding a feature.** `[tentative]` (L100)
  - Why: It lets an agent extend a part it never modelled.
  - Tested on: one bracket, rebuilt from gcode and then from a 3MF.
- **Bake a thumbnail after a CLI slice, and insert printer_model, printer_settings_id, filament_type, time and grams above HEADER_BLOCK_END before uploading to a cloud library.** `[tentative]` (L101)
  - Why: CLI slices keep printer_model only at the end. The cloud reads the top, so the card showed no thumbnail and Print warned "Unable to recognize the printer type".
  - Tested on: verified on one cloud.
- **Write time, grams and maximum Z into the lineage row for every slice, and state printer, filament, time, grams, max Z and supports before any upload.** `[confirmed]` (L102)
  - Why: It catches the wrong profile before plastic is used.
  - Tested on: three projects.
- **For headless Creality slicing run with no DISPLAY, use --export-3mf before --slice, and slice a union STL instead of two bodies with --ensure-on-bed (it drops the upper body onto the bed).** `[tentative]` (L103)
  - Why: Re-slicing a 3MF through the CLI can also crash.
  - Tested on: one slicer build.
- **Treat a cloud-library upload as not sent. A person at the printer presses Start. An agent never does.** `[confirmed]` (L104)
  - Why: A library card is not a job on the machine.
  - Tested on: three sources.
- **Upload the source STL next to the gcode so you can reslice without asking an agent.** `[tentative]` (L105)
  - Why: It saves a round trip.
  - Tested on: one workflow.
- **Take plastic weight and time from the slicer, not from solid volume. A solid-volume equivalent in grams is only an upper bound for a part that prints with walls and sparse infill.** `[tentative]` (L158)
  - Why: The number is easy to misquote.
  - Tested on: one part.
- **Confirm that a 3MF opens in the slicer with separate pieces, millimetres, 100 percent scale, position and orientation intact before trusting the plate.** `[tentative]` (L159)
  - Why: A plate that imports as one body or at the wrong scale wastes a print.
  - Tested on: plan only.
- **As of mid 2026, a cloud-only slicer view may hide the support controls. Use the desktop slicer (Process, then Support, then Enable support, tree supports for small uneven overhangs) when you need them.** `[tentative]` (L160)
  - Why: One chat found a cloud slicer with only move, clone, delete and rotate.
  - Tested on: reported, not run. As of 2026.
- **Ironing is a slicer pass over flat top surfaces. It does not smooth vertical side layers or curves, and Orca, Creality Print, Cura and PrusaSlicer all have it.** `[tentative]` (L161)
  - Why: Set expectations before spending print time on it.
  - Tested on: reported, not run.
- **After a failed print, read the gcode (or its layer preview) for mid-air starts before blaming bed adhesion. Glue will not hold geometry that begins over empty space. Do not rerun the same gcode: get the model and fix the orientation, the supports, or the solid.** `[tentative]` (L231)
  - Why: One print failed twice, the second time with glue on the bed. The gcode was sliced for PLA with a 0.4 mm nozzle and already had a 5 mm brim. Up to 3 mm it printed only three narrow strips. From 3.2 mm up, new regions started over empty space, and there were no support toolpaths. A photo of the failed print agreed.
  - Tested on: one failed print, inspected from its gcode and a photo.

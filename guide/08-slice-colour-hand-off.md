# Stage 8: Slice, colour, hand off

Lessons are grouped by the stage where you will need them. Each has a confidence tag and a note on what it was tested on.

## Lessons

### Agent workflow

- **Printed drawings and paper templates: dashed means fold only. Draw a shelf line in dash-dot, show a see-through wall as light grey, label parts on the part (for example BASE on the flanges), and put a 1 in scale check on the page with "print at 100 percent, Fit to Page off".** `[tentative]` (L226)
  - Why: A reviewer found each of these as an assembly error. The scale check proves the print was not shrunk.
  - Tested on: claimed: one drawing set, three review rounds.

### Slicing (Orca, Creality CLI)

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

### Multi-colour 3MF and SVG extrude

- **Choose colour by layer (height bands), by part (distinct bodies when two colours share a layer), or by painting (only when you cannot split a single body).** `[tentative]` (L106)
  - Why: Each costs a different number of filament changes and purge.
  - Tested on: one printer.
- **Put a height-band colour change at the first artwork-only layer (layer 3.4 mm on 0.20 mm layers), not at the last full-silhouette layer (3.2 mm), and never delete a layer.** `[tentative]` (L107)
  - Why: The last full cap would otherwise print in the wrong colour.
  - Tested on: one plaque.
- **For an Illustrator EPS: skip any binary header, truncate at the first %%EOF, run gs pdfwrite with -dEPSCrop -dNoOutputFonts, then pdftocairo -svg, then flatten with Inkscape (select all, object to path, stroke to path, path-flatten).** `[confirmed]` (L108)
  - Why: The PostScript has a binary TIFF tail that Ghostscript chokes on, and the extruder refuses clip paths, text, use, masks and images. A second source also converts text and strokes to outlines before CAD import.
  - Tested on: two logos.
- **Write a 3MF with one object per fill so the slicer can assign a filament each, and do not call it ready until the file opens with separate colour bodies.** `[tentative]` (L109)
  - Why: A single merged mesh cannot be coloured later.
  - Tested on: one workflow.
- **Count the T0 and T1 lines and the total filament changes before calling a job a colour-on-every-layer job.** `[tentative]` (L110)
  - Why: A height-band job has a handful of changes. A true per-layer rainbow dumps filament into the wipe tower.
  - Tested on: one printer.
- **Do not mistake layer-interleaved colour mixing for a mixing hotend. It blends optically and is a slicer feature, not a hardware one.** `[tentative]` (L111)
  - Why: Set expectations before choosing it.
  - Tested on: one comparison.
- **When you export SVG or DXF to a CAD program, fix one unit (millimetres), expect the import to arrive at an arbitrary size, and convert text and strokes to outlines first. A small browser tool can do SVG to DXF.** `[confirmed]` (L156)
  - Why: An imported drawing arrives at whatever size the file implies, and text objects are not geometry.
  - Tested on: one SVG-to-CAD workflow plus the extrude skill.
- **QR code on a print: flush or recessed 0.4 to 0.8 mm on the bottom face of a flat disk, or raised 0.6 to 1.0 mm face-up on a 2 mm tile. A 38.1 mm (1.5 in) code is the first size to try. Print it face up first, check the sliced preview, and scan the print with several phones.** `[tentative]` (L157)
  - Why: A relief QR on the bed face leaves bridging problems. Short URLs give bigger squares.
  - Tested on: advice only, not run.

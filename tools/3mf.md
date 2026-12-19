# Multi-colour 3MF and SVG extrude

8 lessons, grouped by stage.

## Stage 8: Slice, colour, hand off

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

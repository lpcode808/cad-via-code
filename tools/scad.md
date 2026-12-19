# OpenSCAD

5 lessons, grouped by stage.

## Stage 2: Pick the tools

- **Pin the OpenSCAD version. Stable 2021.01 and nightlies that carry the Manifold engine behave differently.** `[tentative]` (L17)
  - Why: The same file can render or fail depending on the engine.
  - Tested on: reported, not re-run.

## Stage 3: Model the solid

- **Pick OpenSCAD when someone who does not program must read the source: one module per part and about 90 lines is easy to follow.** `[tentative]` (L40)
  - Why: One note on a large STL library called the OpenSCAD kit the easiest to open and change. This is a judgement from one reviewer.
  - Tested on: one kit.
- **Switch to build123d or CadQuery when you need filleted edges, STEP, or checks measured from faces.** `[confirmed]` (L41)
  - Why: OpenSCAD has no built-in fillets and no selected-edge operations, and its STL is the only honest export.
  - Tested on: three sources.
- **To turn an SVG into a solid, extrude one body per fill with import(): millimetre units, first XY quadrant, binary STL. SVG Y is flipped to match the drawing on the bed.** `[tentative]` (L42)
  - Why: It gives a clean one-body-per-colour set.
  - Tested on: a two-colour plaque.
- **Run OpenSCAD headless (openscad -o out.stl script.scad) and log the toolchain it came from.** `[tentative]` (L44)
  - Why: A repeatable command beats a GUI export, and the header fingerprints the file later.
  - Tested on: one box.

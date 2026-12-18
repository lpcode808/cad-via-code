# build123d

12 lessons, grouped by stage.

## Stage 2: Pick the tools

- **Treat build123d and CadQuery as one kernel with two APIs. Pick the one already installed.** `[confirmed]` (L12)
  - Why: Both sit on OpenCASCADE, so STEP, fillets and exports behave alike. The difference is style (chained workplane versus plain Python with builder or algebra modes).
  - Tested on: read in four places. Neither run compared them head to head.
- **Give build123d its own virtual environment. In one sandbox it could not share one Python environment with CadQuery.** `[tentative]` (L13)
  - Why: Two packages wanted different OCP builds.
  - Tested on: one sandbox.
- **If the CAD phase uses mesh booleans for surface details (plank lines, an emblem, a name), the STEP will not carry them. Keep those details in the script that also writes the STL, or accept that the STEP is the solid and the mesh is the printable part.** `[tentative]` (L187)
  - Why: One boat model wrote plank lines, an emblem and a name as mesh booleans, as the earlier version had done, so the STEP was the body only.
  - Tested on: one boat model, sliced but not printed.

## Stage 3: Model the solid

- **Sketch the 2D profile, place it on the right plane (Plane.XZ * make_face(...)), extrude, and let cutters overshoot by at least 1 mm.** `[tentative]` (L20)
  - Why: Sketches default to XY and a flush cutter leaves skins.
  - Tested on: one small bracket part, build123d 0.13.0.
- **Select edges and faces by geometry (direction, position, face normal), never by list index or a stored selector token such as #o1.2.f1.** `[confirmed]` (L21)
  - Why: An index changes whenever the shape changes. A stored face id also broke a position-anchored fillet after a parameter change.
  - Tested on: one part plus a tool guide.
- **Keep a fillet radius under half the thinnest edge it sits on, or ask max_fillet().** `[tentative]` (L22)
  - Why: A radius of exactly half raised ValueError.
  - Tested on: tested, one part.
- **Use center(CenterOf.MASS) to find a circle's centre. Edge.center() returns a point on the curve by default.** `[tentative]` (L23)
  - Why: Selecting a circular edge by its centre found nothing.
  - Tested on: tested, one part.
- **Export once per shape, or rebuild the shape before re-meshing at another tolerance.** `[tentative]` (L24)
  - Why: OpenCASCADE caches the finest mesh: a coarser export after a finer one returned the finer mesh (520 triangles both times).
  - Tested on: tested, one part.
- **Do not name helper scripts after standard-library modules, and keep each phase's scripts in their own folder.** `[tentative]` (L25)
  - Why: A file called inspect.py broke imports inside a library.
  - Tested on: tested.
- **Check the base volume against a hand calculation before adding finishing features.** `[tentative]` (L26)
  - Why: A wrong base is cheap to find before the fillets and text are on it.
  - Tested on: one part, matched to one part in a million.
- **Hand design intent to the next phase in a small plan file: volume, size, print orientation, probe rays, and regions that are only decorative. Aim each probe at solid material, not through an arch or a hole.** `[confirmed]` (L34)
  - Why: If the mesh phase cannot reproduce a number from the plan, the run fails instead of passing by luck. One probe reported a hit of nothing because the plan aimed it through an arch. Re-aiming at the solid wall fixed it.
  - Tested on: two projects.
- **Make clearance a named parameter in the generator. A text-to-solid tool will not model elephant's foot, shrinkage or undersized holes for you.** `[tentative]` (L182)
  - Why: If clearance is a magic number inside a boolean, you cannot calibrate it from a test piece.
  - Tested on: documented in a tool guide, not run in that chat.

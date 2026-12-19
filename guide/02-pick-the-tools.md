# Stage 2: Pick the tools

Lessons are grouped by the stage where you will need them. Each has a confidence tag and a note on what it was tested on.

## Lessons

### Agent workflow

- **Default to an OpenCASCADE Python kernel (build123d or CadQuery) for any part with dimensions. Use OpenSCAD for quick CSG when it is already installed. Use Blender for organic forms, repair and renders, and trimesh and Manifold for checks and for booleans that do not leave holes.** `[confirmed]` (L10)
  - Why: The tools sit in different layers: B-rep solids, triangle meshes, and glue code. Choosing by layer avoids fighting a tool.
  - Tested on: four sources agree.
- **Remember that STL has no units and slicers read it as millimetres, while 3MF records units and can hold several objects and colours. Model in millimetres and export at scale 1.** `[confirmed]` (L15)
  - Why: A unit mismatch is the classic 25.4 times error.
  - Tested on: three sources, plus a browser CAD export that displayed inches but wrote a millimetre STL at scale 1.
- **A browser CAD tool may display inches in the part studio and still export STL as millimetres. Export a binary STL at scale 1, in millimetres, and do not shrink the part in the slicer to hit a smaller overall size without re-checking wall thickness: scaling thins the walls.** `[tentative]` (L237)
  - Why: One three-part export used millimetre units at scale 1 even though the studio was shown in inches. Walls measured from the mesh were already several millimetres thick. Shrinking to a smaller overall size would have thinned them for no reason. Nothing from that export was printed in these notes.
  - Tested on: one three-part export. Walls measured on the mesh, not printed.

### build123d

- **Treat build123d and CadQuery as one kernel with two APIs. Pick the one already installed.** `[confirmed]` (L12)
  - Why: Both sit on OpenCASCADE, so STEP, fillets and exports behave alike. The difference is style (chained workplane versus plain Python with builder or algebra modes).
  - Tested on: read in four places. Neither run compared them head to head.
- **Give build123d its own virtual environment. In one sandbox it could not share one Python environment with CadQuery.** `[tentative]` (L13)
  - Why: Two packages wanted different OCP builds.
  - Tested on: one sandbox.
- **If the CAD phase uses mesh booleans for surface details (plank lines, an emblem, a name), the STEP will not carry them. Keep those details in the script that also writes the STL, or accept that the STEP is the solid and the mesh is the printable part.** `[tentative]` (L187)
  - Why: One boat model wrote plank lines, an emblem and a name as mesh booleans, as the earlier version had done, so the STEP was the body only.
  - Tested on: one boat model, sliced but not printed.

### OpenSCAD

- **Pin the OpenSCAD version. Stable 2021.01 and nightlies that carry the Manifold engine behave differently.** `[tentative]` (L17)
  - Why: The same file can render or fail depending on the engine.
  - Tested on: reported, not re-run.

### Headless Blender

- **Do not originate a dimensioned part in Blender.** `[confirmed]` (L11)
  - Why: No kernel, no STEP, and its bevels are mesh-only.
  - Tested on: three sources agree.

### trimesh and Manifold

- **Fingerprint an STL before guessing its toolchain: OpenSCAD writes "OpenSCAD Model", OpenCASCADE writes "STL Exported by Open CASCADE Technology", Blender writes "Exported from Blender", and a blank header means a custom writer.** `[tentative]` (L14)
  - Why: It answers "what made this file" in seconds when the source is missing.
  - Tested on: a large STL library.
- **If the sandbox has no real CAD library, install one (or use Manifold) rather than letting the agent write its own mesh CSG.** `[tentative]` (L16)
  - Why: A hand-rolled CSG kernel left leftover caps or slivers in 6 of 25 files. The CadQuery run was clean on all 20.
  - Tested on: one comparison.
- **Choose the file format by destination: STL or 3MF to the slicer, OBJ or GLB to Blender or a viewer. STL carries no units, colour or materials. 3MF is a package with units, objects and colours, and it is still a triangle mesh. GLB carries materials and explicit scale. Packaging a GLB from an existing mesh needs no new modelling.** `[confirmed]` (L140)
  - Why: Format confusion causes the unit and colour mix-ups that L15 describes.
  - Tested on: four chats.
- **Inspect a reference model from another maker before reusing its joints: split bodies and expect small zero-volume debris. A reference articulated animal had seven main solids and tiny debris, and its joints were interlocked loops in perpendicular planes.** `[tentative]` (L141)
  - Why: Debris breaks watertight checks and hides how a joint is captured.
  - Tested on: one reference STL.
- **Treat AI mesh generators as appearance tools. Keep mechanisms as deterministic joint primitives: generate a shape, segment it in Blender, add joints from a fixed recipe, validate the mesh, then slice or render.** `[tentative]` (L164)
  - Why: A generated mesh has no parameter history and no guaranteed clearances.
  - Tested on: opinion from three chats, not run.

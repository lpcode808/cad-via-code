# CadQuery

6 lessons, grouped by stage.

## Stage 3: Model the solid

- **Measure the result, not the message. A boolean that returns without an error can cut nothing.** `[confirmed]` (L27)
  - Why: A CadQuery cut said "done" and the hull was exactly as wide as before. A flush Blender boolean left half the volume missing.
  - Tested on: two tools, two projects.
- **Watch memory on heavy booleans. Split the model or cut simpler pieces if the process nears the limit.** `[tentative]` (L28)
  - Why: Two surfaces meeting at a shallow angle twice made the kernel run out of memory, and one cut silently did nothing.
  - Tested on: one project.
- **Expect zero-area sliver faces at OpenCASCADE sphere poles. After export, check mesh.nondegenerate_faces(), strip the zero-area faces with trimesh if any are false, and re-export.** `[confirmed]` (L29)
  - Why: Ball and socket meshes carried them. A packed plate had them while the standalone part did not. They are harmless to a slicer but trip watertight and manifold checks. Three more projects found the same kind of defect at export.
  - Tested on: two kits.
- **Model what must slide untwisted, then twist the mesh. Build wedges as straight vertical dovetails and apply the twist afterwards.** `[tentative]` (L30)
  - Why: It guarantees the slide still works after twisting. The 0.30 mm gap and the 180 degree twist are predicted: the model was mesh-checked, not printed.
  - Tested on: one print-in-place ball puzzle, not printed.
- **Put every dimension in one constants block, and assert bounds, a single solid, validity, and feature spacing measured from the cylinder faces rather than from your own numbers.** `[confirmed]` (L31)
  - Why: The asserts caught a sketch that silently fell back to the wrong plane.
  - Tested on: a clamp part in build123d and a stand in CadQuery.
- **Pose moving parts at their working angles and measure the intersection volume of each pair. Walk the first few degrees of opening as well as the end poses.** `[confirmed]` (L32)
  - Why: A flat-state gate passed a stand whose prop jammed at 2.5 degrees. A second project walked each joint through plus and minus 5 and 10 degrees.
  - Tested on: one hinged stand, CadQuery 2.8.0. Later digital motion checks on two assemblies (97 poses, and a full rotation in small steps), not printed.

# Stage 3: Model the solid

Lessons are grouped by the stage where you will need them. Each has a confidence tag and a note on what it was tested on.

## Lessons

### build123d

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

### CadQuery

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

### OpenSCAD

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

### Headless Blender

- **Run Blender as blender -b --factory-startup --python-exit-code 1 -P script.py -- args, print one REPORT line, and search the log for "Traceback" and the REPORT. Arguments to the script go after the --.** `[confirmed]` (L50)
  - Why: Without --python-exit-code a Python exception still exits with code 0, and "success" can arrive with no STL. A second project used the same flags and judged every run from the REPORT, a non-zero exit and the PNGs.
  - Tested on: two projects, Blender 5.2.2 LTS and apt 4.0.2.
- **Clear Blender's startup scene (read_factory_settings(use_empty=True)) and export with export_selected_objects=True.** `[confirmed]` (L51)
  - Why: The default cube added 12 triangles and 1 mm of height to an STL.
  - Tested on: tested. A second script does the same.
- **Keep 1 unit equal to 1 mm. Export with global_scale=1.0 and use_scene_unit=False, then read the STL back.** `[confirmed]` (L52)
  - Why: A scene scale of 0.001 exported a 20 mm cube as 0.02. A clearance set in the wrong unit scale was wrong in real millimetres.
  - Tested on: two projects.
- **Match the bpy wheel to your Python (5.2.2 needs 3.13, wheel about 400 MB), or use the Blender app. If the download site is blocked, apt gives an older Blender (4.0.2, Cycles CPU).** `[confirmed]` (L54)
  - Why: pip install bpy finds nothing when the Python version does not match. A third sandbox could not reach the download site and used the apt 4.0.2 package.
  - Tested on: three sandboxes, as of late 2026 (a bpy 5.3.0 wheel later ran on Python 3.13 too).
- **Do booleans with the EXACT or MANIFOLD solver, make cutters overshoot by 1 mm, and compare the volume with the plan.** `[tentative]` (L58)
  - Why: The FLOAT solver with a flush cutter left 6 non-manifold edges and half the volume missing.
  - Tested on: tested.
- **Export 3MF from the CAD phase. In build123d use Mesher(): m = Mesher(). m.add_shape(part). m.write("out.3mf"), which writes unit="millimeter". Blender 5.2's built-in mesh exporters were STL, OBJ and PLY.** `[tentative]` (L59)
  - Why: Colours and units need 3MF. build123d has no export_3mf. The Mesher path was verified to write millimetre units.
  - Tested on: as of Blender 5.2.
- **Build emblems from simple clean shapes. Font outlines overlap themselves and confuse booleans.** `[tentative]` (L60)
  - Why: A text-based emblem failed to stick until it was redrawn from circles and a rounded box.
  - Tested on: one project.
- **For organic forms use a cage plus subdivision, run headless, and write it as a script from the start.** `[tentative]` (L61)
  - Why: If it cannot run with -b -P it is not overnight work.
  - Tested on: one track.
- **After installing a standalone Blender, run it once headless to confirm the version before using it. One archive's first extraction gave an incomplete executable. A clean re-extract fixed it (Blender 4.5.3 here).** `[tentative]` (L137)
  - Why: A broken install fails later in a script, where it looks like a script bug.
  - Tested on: two sandboxes.
- **Do not apply a blanket bevel to a mesh that already has dense fillets: the modifier was reduced to almost nothing. Bevel selected rim and outline edges (68 edges at 0.18 mm here), keep the modifier editable, and keep the previous version hidden in the same .blend for comparison.** `[tentative]` (L138)
  - Why: The bevel needs room to act, and an editable modifier lets you undo it.
  - Tested on: one 120 mm model, Blender 4.5.3.
- **When a feature is removed or moved, change the Python recipe and rebuild, then run Blender again for the bevel, export and renders. Do not hand-edit the mesh in Blender.** `[tentative]` (L139)
  - Why: The recipe stays the master (L06). The final model removed three features in the recipe and used Blender only for rounding and preview.
  - Tested on: one model, four versions.
- **Cut or engrave letters in a level plane, not squared into a sloped face.** `[confirmed]` (L173)
  - Why: Letters squared into a raked face left five mid-air islands (six on the earlier version). Cutting them level cleared the islands. Mesh-checked, not printed.
  - Tested on: two versions of one boat model plus earlier empty-layer work.
- **Build lathe shapes (glasses, vases, cups) by writing the rings of vertices yourself and passing them to mesh.from_pydata with quad faces between rings. Build boxes with a bevel modifier of 3 segments plus a Weighted Normal modifier.** `[tentative]` (L205)
  - Why: No bpy.ops context is needed, so it is quick and deterministic. The bevel gives edges a small highlight.
  - Tested on: claimed: one script read in full.

### trimesh and Manifold

- **For organic shapes use signed distance fields with marching cubes and label the result MESH-ONLY (no STEP), or use a Blender cage with subdivision.** `[tentative]` (L33)
  - Why: A B-rep kernel is the wrong tool for sculpted surfaces.
  - Tested on: one figure.
- **Make the voxel pitch match the print: 0.4 mm in x and y for a 0.4 mm nozzle and 0.2 mm in z for 0.2 mm layers. Make every relief a whole number of cells (0.4 mm is one xy cell or two layers), leave solid backing under a cut, and keep strokes 1.2 mm (three cells) wide.** `[tentative]` (L214)
  - Why: Cells then line up with extrusion lines and layers, so a cut never ends half a cell.
  - Tested on: claimed: one voxel generator, 50.8 mm model, nothing printed in the chat.

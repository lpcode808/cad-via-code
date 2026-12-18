# Headless Blender

28 lessons, grouped by stage.

## Stage 2: Pick the tools

- **Do not originate a dimensioned part in Blender.** `[confirmed]` (L11)
  - Why: No kernel, no STEP, and its bevels are mesh-only.
  - Tested on: three sources agree.

## Stage 3: Model the solid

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
- **Export 3MF from the CAD phase. In build123d use Mesher(): m = Mesher(). M.add_shape(part). M.write("out.3mf"), which writes unit="millimeter". Blender 5.2's built-in mesh exporters were STL, OBJ and PLY.** `[tentative]` (L59)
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

## Stage 7: Render and look

- **Try the Workbench engine first for previews (about 0.5 s a view with no GPU in one sandbox) and fall back to Cycles on CPU with a light if it fails. See the appendix.** `[contested]` (L53)
  - Why: Reports disagree: one sandbox rendered Workbench in half a second. Another said Eevee and Workbench need a GPU and EGL and used Cycles CPU only. A third project on apt Blender 4.0.2 also used Cycles for a 165-frame turntable. A fourth sandbox on apt 4.0.2 also found Eevee and Workbench fail without libEGL, and used Cycles on CPU only.
  - Tested on: two sandboxes, different Blender versions.
- **Render a low camera from the side that faces point toward when showing overhangs, and trust the number over the picture.** `[confirmed]` (L55)
  - Why: Down-facing faces are invisible from above.
  - Tested on: two projects.
- **Use one shared render script (same camera, lights, material, scale) for every version so stills compare one to one, and keep it read-only on geometry.** `[confirmed]` (L56)
  - Why: Different lighting hides or invents defects.
  - Tested on: three scripts.
- **Clear the materials list before appending your own, and use a saturated colour so a miss is obvious.** `[tentative]` (L57)
  - Why: An imported mesh arrived with empty material slots and the preview rendered grey.
  - Tested on: tested.
- **On the apt Blender 4.0.2 build there is no OIDN denoiser: set cycles.use_denoising = False or the render errors. Use Cycles on CPU. 96 samples was clean, and 16 to 24 is enough for a draft.** `[tentative]` (L194)
  - Why: Eevee and Workbench failed without libEGL in that sandbox. A Blender 4.3.2 scene script also set use_denoising = False, with no reason given in the notes (claimed).
  - Tested on: one sandbox.
- **Start a scene script with bpy.ops.wm.read_factory_settings(use_empty=True), seed a Random instance, and write the PNG next to the script with Path(__file__).resolve().with_suffix(".png"). Run it as blender -b --factory-startup --python-exit-code 1 -P script.py (the same flags as L50). __file__ only exists when the file is run that way.** `[confirmed]` (L200)
  - Why: An empty factory scene and a fixed seed make the run repeatable. The path trick fails in an interactive text editor. A generalised version of this header (factory empty scene, seeded Random, PNG beside the script) ran under the bpy 5.3.0 wheel and wrote its image.
  - Tested on: original claimed on Blender 4.3.2. Generalised script run on bpy 5.3.0.
- **In Blender 4.x and 5.x the Principled BSDF sockets are named "Transmission Weight" and "Coat Weight", not "Transmission" and "Coat". Set sockets by name in a loop, so a wrong name fails loudly at one line.** `[confirmed]` (L201)
  - Why: Older tutorials use the old names and the script errors on the lookup. The same socket names worked in a generalised script on bpy 5.3.0. That build also warns that Material.use_nodes and World.use_nodes are expected to be removed in Blender 6.0.
  - Tested on: claimed on Blender 4.3.2. Run on bpy 5.3.0.
- **Liquid in glass: make the glass a lathe shell with a thickened rolled rim, transmission 1 and roughness about 0.03. Make the liquid a second mesh a little inside the glass, with transmission about 0.9 and a Volume Absorption node (colour and density) wired to the Material Output Volume socket. A slight bulge at the top gives a meniscus.** `[tentative]` (L202)
  - Why: The reply said the liquid absorbs more light through its thick centre than at its thin edges. Density is relative to scene scale: one script used 2.3 on a tumbler about 2 units tall, so scale it with your units.
  - Tested on: claimed original. A generalised version rendered a dark amber liquid in a clear tumbler on bpy 5.3.0 (looked at, not measured).
- **Condensation: scatter a few dozen small squashed spheres on the glass with a seeded Random. Take the radius from the glass taper at that height, keep them to the side facing the light, vary size by a factor of four, stretch them about 1.35 times in z, and give them the glass material. One script used 80.** `[tentative]` (L203)
  - Why: Droplets catch the key light along one side and read as cold glass. The seed keeps the pattern stable between runs.
  - Tested on: claimed original. A generalised version with 60 droplets rendered.
- **A 1920 by 1080 Cycles still on CPU used 64 samples, adaptive threshold 0.035, indirect clamp 4.0 and denoising off. The reply reported 12 min 48 s for five scenes, then a final pass with more samples for glass, mist and metal.** `[tentative]` (L204)
  - Why: Indirect clamping trades a little brightness for fewer fireflies in glass. The last pass was to cut grain. A generalised 960 by 540 render at 48 samples took 9.2 s on a 8-core CPU box and was visibly grainy with denoising off, which fits the final higher-sample pass.
  - Tested on: claimed 12 m 48 s for five 1080p scenes. Generalised test 9.2 s, bpy 5.3.0.
- **A procedural grain without image files: Noise texture on Object coordinates, scaled by a stretch vector (for example small on x, large on y) so it streaks, through a two-stop ColorRamp into Base Color, and the same noise into a Bump node for relief.** `[tentative]` (L206)
  - Why: Stretching the coordinates turns blobs into grain. The same noise feeds colour and height, so the two always line up.
  - Tested on: claimed: one script read. The render was not opened.
- **Aim every camera and area light with (target - location).to_track_quat("-Z", "Y").to_euler(). Use a warm key and a cool rim light of different colours and sizes so the glass edge reads.** `[tentative]` (L207)
  - Why: One helper aims everything and avoids hand-set rotation angles.
  - Tested on: claimed: one script read. Light powers 570 W and 235 W were that script only.
- **Rounding edges for a render: a bevel shader keeps the mesh dimensions and cutouts, while a geometry bevel modifier gives a true silhouette. One brief used the shader on flat plates, another script used the modifier on a desk. See the appendix.** `[contested]` (L208)
  - Why: The shader cannot change the outline. The modifier changes the mesh. Neither was compared on the same part.
  - Tested on: claimed: two scripts read, no side-by-side.

## Stage 9: Verify and report

- **Allow for a slow first run after idle (20 to 25 s here) and do not read it as a hang. EGL Error lines with no GPU are harmless if the PNG was saved.** `[tentative]` (L62)
  - Why: Timeouts set from warm runs fail the first call.
  - Tested on: tested.

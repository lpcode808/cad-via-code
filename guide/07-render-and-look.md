# Stage 7: Render and look

Lessons are grouped by the stage where you will need them. Each has a confidence tag and a note on what it was tested on.

## Lessons

### Agent workflow

- **Judge form from plain matte renders (front, side, three-quarter) without colour. Add colour only after the shape reads right.** `[tentative]` (L135)
  - Why: Colour and eyes hid a head that read as the wrong animal. The uncoloured view showed it.
  - Tested on: one figure, five head revisions.
- **For a product contact sheet, give every part the same orthographic scale, a 3/4 view at the same size, and a scale bar in the unit the reader uses. Say that finish colours are approximate. A flat DXF becomes a part by extruding to the sheet thickness.** `[tentative]` (L209)
  - Why: Same-scale views show true relative size. The labels keep the sheet readable.
  - Tested on: claimed: one request and its reply.

### Headless Blender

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

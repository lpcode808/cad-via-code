# Appendix

## Where the notes disagree

Each item shows both sides, where each comes from, and what would settle it.

**1. build123d or CadQuery as the default.**
- For build123d: reads like plain Python, clean builder and algebra modes, a smaller dependency tree, and an agent-facing CLI built on it.
- For CadQuery: it was already installed and had already produced the parts. The two could not share one environment in one sandbox (one sandbox brief kept build123d in a separate venv). Most solid models in a large STL library were CadQuery.
- The two-phase lab used build123d and described CadQuery in the docs only, not tested there. A later spiral used CadQuery (not printed). A third chat said build123d may suit new agent work, and noted that CadQuery is the more mature. CadQuery 2.8.0 was released Jun 2026 and build123d 0.13.0 was released Sep 2026, with no 1.0 yet. This was reported by an agent web search.
- Both: same OpenCASCADE kernel. A Dec 2026 three-part check (`CadQuery 2.8.0` vs. `build123d 0.15.0`, Linux, Python 3.12) ran a mounting plate (two 6 mm holes, 1 mm top chamfer), an L-bracket (3 mm inner fillet, two 5 mm holes), and a hollowed tray (2 mm walls/floor, 2 mm outer vertical corner fillets). Both scored 2/3 on first write and hit the exact same OpenCASCADE `Standard_ConstructionError` in `MakeThickSolidByJoin` on the tray (inward shell thickness equal to outer corner fillet radius). After switching the tray cavity to a Boolean box cut, both scored 3/3 with 0.03–0.07 s warm build times and identical `code/check_stl.py` passes (mesh-checked only, not printed).

**2. Do Workbench and EEVEE render with no GPU?**
- Yes: one sandbox rendered Workbench in about 0.5 s a view and EEVEE in 40 s for a 200 px image (Blender 5.2.2). A Dec 2026 check on Ubuntu 24.04 apt Blender 4.0.2 (no GPU) also rendered valid non-blank cubes in both Workbench and lit EEVEE (1.75 s at 160 × 120 px, 64 samples).
- No: another said neither works in the apt Blender 4.0.2 build and used Cycles on CPU. A later project on apt 4.0.2, after the download site was unreachable, also used Cycles for a 165-frame turntable. (Note: apt Blender 4.0.2 is built without OpenImageDenoiser, so Cycles scripts need `scene.cycles.use_denoising = False`.)
- Likely a version and driver difference. Test with a one-line render before planning a render step.

**3. A 45 degree bed chamfer: fine or an overhang?**
- Fine: a 45 degree chamfer was accepted and the bottom layer excluded from the overhang test.
- Not fine: use a steeper edge or design to 40 degrees, because exactly 45 flips on float error and facets.
- Both agree the first layer is special. They disagree on how much margin to take.

**4. Where to do booleans.**
- In the CAD kernel: Blender's FLOAT solver left holes and half the volume.
- In Blender: a CadQuery cut silently did nothing and Blender's cut worked.
- Rule that survives both: measure the volume after every boolean.

**5. Is OpenSCAD the beginner choice?**
- Yes: shortest source a non-programmer can follow.
- No: no fillets, no STEP, no face selection. Only use it when a binary is already there.

**6. How much clearance?**
- 0.35 mm printed gap worked on one printer. A print-splitting tool had a default of 0.15 fixed and 0.3 movable. A third-party tolerance reference gave 0.2 to 0.3 per side. Spot-check that one before quoting it. Different joints, different printers. A small articulated figure printed with 0.50 mm body and 0.42 mm small-joint gaps. Predicted starting guesses, not printed: 0.3 to 0.4 mm after a split in a browser CAD tool, and 0.30 mm throughout a sliding spiral. A 0.3 mm pin gap shown in an animation. Always print a test plate. Printed press-fit (one printer, one filament): a 22.15 mm bore was a little loose on a 22 mm bearing. 22.05 mm is the untested next try. A 7.90 mm peg was loose in an 8 mm race. An 8.00 mm peg with crush ribs was the untested fix. All of these are single-printer results.

**7. Friction-fit dovetail clearance (L145).**
- Printed result: 0.25 mm per mating face was too loose. One or two of three mating parts dropped when the assembly was lifted. The fix, 0.05 mm per face on the male part only, has not been printed yet.
- Plans and advice: a gauge set at 0.15, 0.25 and 0.35 mm per side (not printed). And advice to use 0.2 to 0.3 mm per side for removable connections.
- A captive print-in-place gap of 0.35 to 0.5 mm is a different job from a friction fit, so these do not conflict as such, but nobody has yet printed a gauge set to settle the friction number. One printer, one filament.

**8. Fuse add-ons, or print them as separate accessories (L153).**
- Separate: keep the base model intact, print a collar over a post, 0.2 to 0.3 mm per side. Cleaner prints, easy to colour, no supports (advice only).
- Fused: the finished boat model fused its posts and sails with rounded roots and continuous solids. Stronger, no assembly. The fused version was checked by mesh, not by print.

**9. Print a dovetail frame upright or on its side (L147).**
- Upright: cleaner dovetails and no local supports.
- On its side: the long frames are stronger, but the dovetails need local supports, and the triangular openings add a flat ceiling that needs bridging. One design was printed on its side with a finer layer height. The result is not in the notes.
- A cup-and-ball toy kit offered both: upright with no supports, or flat with the long pins along the layers for strength. Nothing printed in the notes.

**10. Volume and size gate tolerances (L171).**
- 0.1 percent volume and 0.1 mm size.
- 0.5 percent volume and 0.05 mm size, written into the plan file of the two-phase lab.
- Both are software gates, not measured print tolerances. Pick one pair and keep it for the run.

**11. When is a face an overhang (L175).**
- Any face steeper than 45 degrees, or n.z below minus 0.708 and not on the bed (L83).
- Only if it is also steeper than 45 degrees and reaches past one extrusion line: 0.45 mm in one later gate, 0.6 mm in the earlier version of that gate. Letter ceilings 0.37 mm wide then passed. Sliced, not printed.
- A related disagreement is already in item 3 (the 45 degree bed chamfer).

**12. Rounding edges for a render: shader or geometry (L208).**
- Shader: a bevel in the material rounds the highlights but leaves the mesh and every cutout at its true size (from an assistant's reply text).
- Geometry: a bevel modifier with three segments plus weighted normals changes the mesh and gives a true silhouette (from a script that was read, while the earlier note L138 beveled only selected edges).
- Two practices for different jobs, never compared on one part. Settle by rendering one part both ways at the same light.

**13. Open question: the bridge allowance in a voxel validator (L215).**
- The first validator allowed 1.6 mm of unsupported span (script read). The reply for the second version reported a largest sampled bridge of 4.0 mm (reply text, the script was not opened).
- Either the allowance changed or the two numbers measure different things. Not settled. Record the allowance in the plan before you run the gate.

## Cost and time data points (all single runs, not benchmarks)

| What | Time | Tool / model class |
|---|---|---|
| First usable version of a toy from a one-line brief | about 8 minutes | Python, Manifold, trimesh in a hosted-chat sandbox |
| One part plus a panel, with asserts, DFM check, drawing, DXF | 8 min 51 s, 70 steps, about 178k tokens | agent CLI with a build123d tool |
| Long articulated-toy build with test-piece prints | several hours of agent time | headless Blender plus scripts |
| A set of 20 small models built by an agent over four turns | 17 s, then 10, 9 and 7 min (about 26 min) | CadQuery in an agent CLI |
| A two-phase lab, warm | Phase 1 about 5 s, Phase 2 about 3 s (first import 13 s, cold start 20 to 25 s) | build123d 0.13.0, bpy 5.2.2, no GPU |
| One boat model, slicer estimate only | about 4 h 27 m, 50 g PLA, supports off | sliced, not printed |
| One idea through a CadQuery plus Blender pipeline | about 4 minutes (96 samples). Drafts about 2 minutes at 16 samples | CadQuery 2.8.0, apt Blender 4.0.2, no GPU |

## Versions and "as of" dates

Blender 5.2.2 LTS, bpy wheel needs Python 3.13. Apt Blender 4.0.2 was used when the download site was unreachable (and tested again Dec 2026 on Ubuntu 24.04). build123d 0.13.0 (0.15.0 tested Dec 2026). CadQuery 2.8.0. OpenSCAD 2021.01 was still the stable release in one brief (nightlies carry the Manifold engine). Re-check before publishing. Every number here ages.

# trimesh and Manifold

27 lessons, grouped by stage.

## Stage 2: Pick the tools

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

## Stage 3: Model the solid

- **For organic shapes use signed distance fields with marching cubes and label the result MESH-ONLY (no STEP), or use a Blender cage with subdivision.** `[tentative]` (L33)
  - Why: A B-rep kernel is the wrong tool for sculpted surfaces.
  - Tested on: one figure.
- **Make the voxel pitch match the print: 0.4 mm in x and y for a 0.4 mm nozzle and 0.2 mm in z for 0.2 mm layers. Make every relief a whole number of cells (0.4 mm is one xy cell or two layers), leave solid backing under a cut, and keep strokes 1.2 mm (three cells) wide.** `[tentative]` (L214)
  - Why: Cells then line up with extrusion lines and layers, so a cut never ends half a cell.
  - Tested on: claimed: one voxel generator, 50.8 mm model, nothing printed in the chat.

## Stage 4: Check the mesh

- **Gate the exported mesh in this order: assert watertight first (volume is meaningless on an open mesh), then winding, is_volume, body count, Euler number equal to 2 minus 2 times the holes, mesh versus exact-solid volume, size, minimum Z equal to 0, and overhang area. The exact volume and size tolerances are contested (see the appendix).** `[confirmed]` (L70)
  - Why: Each row catches a different failure. The volume cross-check finds self-intersections the others miss. Thresholds in use have been 0.1 percent and 0.1 mm in one brief, and 0.5 percent and 0.05 mm in another.
  - Tested on: a stand and a clamp part.
- **Report every check as target, measured, delta and ok. If a number fails, suspect the measurement too. Measure the bounding box from the exact solid, not from the export mesh.** `[confirmed]` (L71)
  - Why: A false Size X failure came from a bounding box padded by the mesh, not from the geometry. A 75 mm part failed Size X at 75.24 mm because the box was padded by the mesh tolerance. BRepBndLib.AddOptimal_s(shape.wrapped, box, False, False) (the kernel shape, no triangulation, no tolerance) then measured 75.01 mm.
  - Tested on: two projects, one of them a confirmed measuring bug.
- **Measure thickness by ray: fire a ray inward from each triangle and count a hit only on the far side of a wall (normals opposite, n dot hit-n below minus 0.5).** `[tentative]` (L72)
  - Why: Grazes beside engraved letters otherwise read as 0.01 mm walls on a 4 mm part. Half of those hits were grazes (ignore when |n.z| is near 0). Half were real slivers between letters, later treated as warnings.
  - Tested on: tested, one part.
- **Ignore self-intersection pairs that only share a vertex. Do not ignore pairs that mark a real thin feature.** `[confirmed]` (L73)
  - Why: Neighbouring triangles after a 90 degree turn reported 12 false pairs. A later gate reported 12 self-touching pairs from 0.24 mm teeth slots, under the nozzle width, which had to be simplified to a plain jaw.
  - Tested on: two projects.
- **Section every layer with trimesh at the slicer's layer height and look for empty layers and pieces that start in mid-air. Fix by making a continuous solid under every overhang.** `[confirmed]` (L74)
  - Why: Three successive versions of one tall tip left empty layers. The one with a continuous solid tip finally sliced clean. The layer scan also found two tiny unsupported starts under two overhanging features, fixed by extending one of them to the bed. Engraved letters squared into a raked face also left five mid-air islands (six on the earlier version). Cutting the letters in a level plane fixed them.
  - Tested on: several projects, including a failed print whose gcode showed mid-air starts from 3.2 mm up.
- **Do not accept "all watertight" without trimesh.is_watertight and a body split.** `[tentative]` (L75)
  - Why: One agent claimed five STLs watertight. The check said False, with 9 to 34 bodies.
  - Tested on: one comparison.
- **For a quick first generation use Python with Manifold for booleans and trimesh for measuring, validating and exporting.** `[tentative]` (L76)
  - Why: It produced a fused printable body and an editable script in about 8 minutes.
  - Tested on: one project.
- **Clearance beats tessellation. Holes mesh slightly narrow. The narrowest width of an n-sided hole is d times cos(pi/n), and a 5 mm hole came out 4.964 mm on one mesh. A printer then closes a hole by a further 0.1 to 0.3 mm.** `[confirmed]` (L77)
  - Why: A 0.01 mm export tolerance only changed the triangle count from 2,972 to 3,352. The print is the bigger effect.
  - Tested on: one part measured. One printed hole measured 0.13 to 0.20 mm undersize.
- **Write a read-only mesh report (faces, bodies, watertight, volume, size, hash) at each freeze so versions can be diffed.** `[tentative]` (L78)
  - Why: It turns "did anything change" into a diff.
  - Tested on: one tool.
- **Re-open the saved file and re-run the gates on it. Never trust the mesh in memory.** `[confirmed]` (L130)
  - Why: Four separate runs found defects only after export: tiny degenerate triangles around newly added geometry, two collapsed triangles that appeared when the model was saved, a defect in one head part, and a base that was sealed in memory and pinched once saved.
  - Tested on: four projects.
- **Volume and size gate tolerances disagree. One brief uses mesh volume within 0.1 percent and size within 0.1 mm. The two-phase lab uses 0.5 percent and 0.05 mm. See the appendix. Pick one pair, write it in the plan, and keep it for the run.** `[contested]` (L171)
  - Why: Both pairs are in use on the box. Neither is a measured print tolerance.
  - Tested on: two briefs.
- **Reject features thinner than the nozzle (0.4 mm here). A 0.24 mm slot is a failed print, not a detail. Narrow a thin-feature rule with care, because the same gate also failed the last layer of a tilted spar and a sharp corner until the rule was tightened.** `[confirmed]` (L172)
  - Why: The gate reported 12 self-touching pairs on those slots. Simplifying the jaw cleared them. This is a mesh result, not a physical print.
  - Tested on: one boat model, sliced but not printed. Thin-wall checks also used on a stand.
- **A default mesh deflection of 0.02 mm linear and 0.05 rad angular is finer than a 0.4 mm nozzle needs. For large simple shapes, 0.2 mm and 0.2 rad is enough and keeps the file smaller. Documented, not compared in a print.** `[tentative]` (L183)
  - Why: An earlier stand test (L77) already showed that tightening tolerance from 0.5 mm to 0.01 mm barely changed the triangle count and does not fix a printed hole. In CadQuery 2.8.0 the exporter scales the linear tolerance by the edge size, and the angular tolerance usually decides: a 30 mm disc gave 500 triangles at every linear setting from 1.0 to 0.001.
  - Tested on: tool guide, plus one measured mesh.
- **When you slice the mesh for unsupported patches, judge the largest single patch, not the total area of all the specks. A big organic part collected 1.85 mm² of facet noise in 70 specks, with the largest only 0.64 mm². None of those specks needed support.** `[tentative]` (L193)
  - Why: Facet-angle tests also miss a tip that starts in mid-air and flag noise on marching-cubes surfaces. Layer sections avoid both. Verified on earlier parts including two printed spinners.
  - Tested on: pipeline gate.
- **A voxel model can export non-manifold vertices where two voxels touch only at an edge or a corner, and STL vertex welding makes it worse. Run a "well-composed" pass: for every 2 by 2 by 2 block of cells, find blocks whose filled cells or empty cells are not 6-connected, fill them, and repeat up to 32 times. Raise if it does not converge.** `[confirmed]` (L211)
  - Why: This keeps the pixel look but makes the boundary a manifold surface. The block table is built once for all 254 codes. Reproduced on a generalised script: a block touching the body only along an edge exported as not watertight and 2 bodies. After the pass (16 cells filled) it was watertight, one body, zero new islands.
  - Tested on: original claimed. Generalised script run with numpy 2.5.5, scipy 1.18.1, trimesh 5.1.1.
- **Keep a solid_envelope mask from before the cut features and let the topology repair fill only inside it. Raise if the repair would need to grow past the envelope, and assert exactly one 6-connected component afterwards.** `[tentative]` (L212)
  - Why: Repair that is free to grow can quietly close a gap or a slot the design needs.
  - Tested on: claimed: one generator read.
- **Check vertex fans as well as edges. For each vertex, gather its incident faces and flood-fill them over face adjacency. If they do not form one connected set, two sheets touch at a point. Also assert is_winding_consistent, is_volume and one body.** `[tentative]` (L213)
  - Why: is_watertight looks at edges. A vertex pinch can pass it and still confuse a slicer.
  - Tested on: claimed validator read from a screenshot. The same fan check ran clean on a generalised script (it did not trigger a pinch there).
- **Voxel overhang check, layer by layer: label connected pieces in each layer and fail if a piece has no filled cell directly below it. For new cells, take the distance transform from the layer below and fail if the largest distance is more than your bridge allowance.** `[tentative]` (L215)
  - Why: It finds mid-air starts with no slicer. The v1 validator allowed 1.6 mm. The v2 reply reported a largest sampled bridge of 4.0 mm, so the allowance moved or was measured another way. v2 was not opened.
  - Tested on: claimed original. The generalised check found 0 islands and a 0.8 mm largest bridge.

## Stage 9: Verify and report

- **Make the validator raise as well as print: wrong overall length to within 2e-6 mm, base not on z = 0, more than one body, new islands, bridge too long. Then write a JSON report (size, bounds, volume, triangle count, watertight, one solid, flat bottom, islands, relief depth, print settings).** `[tentative]` (L216)
  - Why: A gate that stops the run is read by everyone. A report line is skipped.
  - Tested on: claimed: one validator read. Keys seen, values not.
- **A closed mesh does not prove a mechanism works. For a multi-part puzzle or joint, test a removal and reassembly sequence for collisions, check there is no overlap in the assembled pose, and check each part is a valid solid.** `[tentative]` (L218)
  - Why: One pass misread cuts on adjacent faces and stopped at four of six parts, and the closed-edge check still passed.
  - Tested on: claimed: one chat, run reported not seen.

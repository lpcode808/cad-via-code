# Stage 4: Check the mesh

Lessons are grouped by the stage where you will need them. Each has a confidence tag and a note on what it was tested on.

## Lessons

### trimesh and Manifold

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

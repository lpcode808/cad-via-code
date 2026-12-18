# Stage 1: Plan the part

Lessons are grouped by the stage where you will need them. Each has a confidence tag and a note on what it was tested on.

## Lessons

### Agent workflow

- **Write the brief in millimetres, with the final size, the printer, nozzle and layer height, supports on or off, one body or several parts, and what "still recognizable" means.** `[confirmed]` (L01)
  - Why: A brief that states final size once avoids rescaling. One run got a usable first version in about 8 minutes from a one-line size-and-no-supports brief.
  - Tested on: two different projects.
- **Scale once, at the start. For animals and creatures, change segment lengths rather than scaling the whole figure.** `[tentative]` (L02)
  - Why: Whole-figure scaling thickens joints and breaks clearances that were tuned at one size. A later joint model made the same point: a global scale factor cancelled out of every clearance, so only segment lengths were changed.
  - Tested on: one articulated-toy track.
- **Turn the brief into numbers and write down what "right" means before modelling: overall size, volume, and each feature the brief names.** `[confirmed]` (L03)
  - Why: Without a target there is nothing to compare a measurement to, and "looks right" is not a check.
  - Tested on: a small stand and a clamp part.
- **Make the feedback external. Have a geometry kernel or mesh library print a number and compare it to the target. Never adjust the target to fit the model, and stop after three refinement passes and report the failing check.** `[confirmed]` (L04)
  - Why: Agent CAD fails one way: it looks right and is dimensionally wrong (a render cannot tell a part from the same part 25.4 times too large). An agent that graded its own work once claimed five meshes watertight. The check said otherwise.
  - Tested on: several tasks.
- **Ask for an HTML walkthrough or explainer for any job you cannot watch.** `[confirmed]` (L05)
  - Why: It makes a long agent run observable. One request showed the agent had used Python and Manifold with no Blender at all.
  - Tested on: runs from two different AI assistants.
- **Keep an editable source script as the master. STL, 3MF and generated STEP are derivatives: never edit the mesh or the STEP, and never replace the master with its mesh.** `[confirmed]` (L06)
  - Why: Mesh-to-solid conversion is one-way. The script is the only place the design intent lives. A later tool guide says the same of its generated STEP: change a parameter and regenerate.
  - Tested on: four briefs agree.
- **Name versions and never overwrite: part_v3.stl, one lineage row per frozen version (date, change, gate result, size, printed outcome). Record the outcome even when the print failed.** `[confirmed]` (L07)
  - Why: Versions that flap are impossible to debug. One successful print went unrecorded and nobody could say how it came out.
  - Tested on: two long projects.
- **Prefer scripts to clicking. If a step cannot run headless it is not overnight work.** `[tentative]` (L08)
  - Why: Clicking burns tokens and cannot be rerun. One data export replaced page-by-page clicking in a browser.
  - Tested on: several projects.
- **When a project continues in a fresh chat, hand over a lean packet: a README that names the canonical root, a manifest, and a list of open gaps. The next agent states what is unverified before it changes anything.** `[confirmed]` (L132)
  - Why: Three continuation chats each began by confirming the files and listing "physical fit unverified", "slicer import unverified" and "export may omit later edits" instead of regenerating.
  - Tested on: three continuation chats.
- **Turn vague feedback into a measured change and say the number back: a request to split the difference between two versions became a stated drop of 1.65 mm on one feature and 1.10 mm on another, and a request for a less pinched middle became a stated one-third increase in width.** `[tentative]` (L133)
  - Why: A number can be checked in the next version. An adjective cannot.
  - Tested on: one many-version figure, printed from an early version.
- **Keep accepted regions byte-identical between versions and prove it by comparing the meshes (for example "body and limbs unchanged from the previous version").** `[tentative]` (L134)
  - Why: A tweak to one region should not change another. It is also how the print that worked stays the print that worked.
  - Tested on: one many-version figure.
- **Say which dimensions are measured from a reference and which are design choices read off a photo (a pocket width and a lean angle were choices, not measurements).** `[tentative]` (L136)
  - Why: Readers copy numbers that look measured.
  - Tested on: one assembly.
- **Measure the reference file. Do not trust the size written in the brief.** `[tentative]` (L168)
  - Why: A brief stated a width. The reference file measured slightly less, and the new version kept the measured box.
  - Tested on: one boat model, sliced but not printed.
- **Keep STL files in millimetres. On any human-facing drawing or page, write dimensions in the unit the reader uses, with a footnote that the STL files are in millimetres (25.4 mm = 1 in).** `[tentative]` (L217)
  - Why: The printer and mesh tools work in mm, while many readers think in inches.
  - Tested on: claimed: one document pipeline.
- **For an object that rotates, include right, left, front and back views, in addition to top, front and right. Size a swivel plate from the actual bearing, and leave a clear circle for the turn.** `[tentative]` (L227)
  - Why: A rotating part has a sweep that three views hide.
  - Tested on: claimed: one drawing set, digital checks.
- **Iterating an organic figure: keep the accepted anchors (head, face) frozen and change only the body. Do not freeze the old bed-contact surface exactly, as that blocked the fix. Judge by structure (how the body is built), not by how smooth the transitions look.** `[tentative]` (L228)
  - Why: The reply said the last pass cleaned transitions more than it improved the body.
  - Tested on: claimed: one chat. One solid with four contact patches, all from reply text.
- **Review images: crop so the whole figure shows, and keep labels off the silhouette. Keep each frozen version in the zip with its renders and comparison image.** `[tentative]` (L229)
  - Why: A cropped head distorts the judgement and labels hide the outline.
  - Tested on: claimed: one chat.
- **Sheet-metal parts: size a bent shell from the final insert (one was too shallow), allow a hanging hole on coated or anodised parts, and give a flat plaque with enclosed shapes bridges and a full-size paper proof.** `[tentative]` (L230)
  - Why: Each was a catch on a proposal.
  - Tested on: claimed: one proposal set, prices were estimates and are not kept.
- **On the first versions of a recognizable figure, get the silhouette right before you try to eliminate supports. A support under a cheek or a tail is cheaper than a version that no longer looks like the subject.** `[tentative]` (L233)
  - Why: A lessons summary put recognizability ahead of minimizing supports. Notes on one figure also accepted supports under cheeks and a tail on the early versions.
  - Tested on: claimed: a lessons summary and one figure's notes.
- **Before printing a many-piece mechanism, print a small fit-test plate of the pins, sockets and gauges. Then reduce part count by integrating printed fasteners and spacers into the bodies, and keep only the joints that have to move.** `[tentative]` (L236)
  - Why: One model went from several dozen pieces to about twenty this way, with pins, spacers and fixed wings folded into the bodies and a little glue at the fixed joins. Digital rotation checks passed. Physical fit was not tested.
  - Tested on: claimed: one mechanism simplified and digitally checked, not printed.
- **If a standing figure tips, deepen or lengthen the contact patch rather than adding a hidden weight first. Treat a modeled tipping-angle estimate as a comparison between versions, not as a print result.** `[tentative]` (L238)
  - Why: One figure's later version deepened the footprint (about 70 percent) and a modeled tip estimate improved from about 9 degrees to 18 degrees. That number was not confirmed by printing.
  - Tested on: claimed: one figure, not printed.

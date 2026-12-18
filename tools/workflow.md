# Agent workflow

43 lessons, grouped by stage.

## Stage 1: Plan the part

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

## Stage 2: Pick the tools

- **Default to an OpenCASCADE Python kernel (build123d or CadQuery) for any part with dimensions. Use OpenSCAD for quick CSG when it is already installed. Use Blender for organic forms, repair and renders, and trimesh and Manifold for checks and for booleans that do not leave holes.** `[confirmed]` (L10)
  - Why: The tools sit in different layers: B-rep solids, triangle meshes, and glue code. Choosing by layer avoids fighting a tool.
  - Tested on: four sources agree.
- **Remember that STL has no units and slicers read it as millimetres, while 3MF records units and can hold several objects and colours. Model in millimetres and export at scale 1.** `[confirmed]` (L15)
  - Why: A unit mismatch is the classic 25.4 times error.
  - Tested on: three sources, plus a browser CAD export that displayed inches but wrote a millimetre STL at scale 1.
- **A browser CAD tool may display inches in the part studio and still export STL as millimetres. Export a binary STL at scale 1, in millimetres, and do not shrink the part in the slicer to hit a smaller overall size without re-checking wall thickness: scaling thins the walls.** `[tentative]` (L237)
  - Why: One three-part export used millimetre units at scale 1 even though the studio was shown in inches. Walls measured from the mesh were already several millimetres thick. Shrinking to a smaller overall size would have thinned them for no reason. Nothing from that export was printed in these notes.
  - Tested on: one three-part export. Walls measured on the mesh, not printed.

## Stage 7: Render and look

- **Judge form from plain matte renders (front, side, three-quarter) without colour. Add colour only after the shape reads right.** `[tentative]` (L135)
  - Why: Colour and eyes hid a head that read as the wrong animal. The uncoloured view showed it.
  - Tested on: one figure, five head revisions.
- **For a product contact sheet, give every part the same orthographic scale, a 3/4 view at the same size, and a scale bar in the unit the reader uses. Say that finish colours are approximate. A flat DXF becomes a part by extruding to the sheet thickness.** `[tentative]` (L209)
  - Why: Same-scale views show true relative size. The labels keep the sheet readable.
  - Tested on: claimed: one request and its reply.

## Stage 8: Slice, colour, hand off

- **Printed drawings and paper templates: dashed means fold only. Draw a shelf line in dash-dot, show a see-through wall as light grey, label parts on the part (for example BASE on the flanges), and put a 1 in scale check on the page with "print at 100 percent, Fit to Page off".** `[tentative]` (L226)
  - Why: A reviewer found each of these as an assembly error. The scale check proves the print was not shrunk.
  - Tested on: claimed: one drawing set, three review rounds.

## Stage 9: Verify and report

- **Show a still for every claim. No still, no claim.** `[confirmed]` (L120)
  - Why: A render showed a base with no threads while the chat said it had them.
  - Tested on: two projects.
- **Check appearance and exported geometry separately.** `[tentative]` (L121)
  - Why: A model can look right and export wrong, or the reverse.
  - Tested on: two projects, including a later lessons summary.
- **End every report with requested, verified, and NOT verified, list what you guessed, and say no print has happened.** `[confirmed]` (L122)
  - Why: It keeps the honest edge visible. Three more runs ended the same way: geometry and slicing checks passed, physical movement, friction and strength not verified.
  - Tested on: two briefs, and a later lessons summary that listed the same close-out.
- **Test the guide on fresh agents: give a new agent only the page text and a part the page does not cover, and see whether it passes the checks on the first run.** `[tentative]` (L123)
  - Why: Two fresh agents each built a part the page did not cover (a key rack and a headphone hanger). Both phases passed on the first run, and they rated the page 7 and 8 out of 10.
  - Tested on: one guide.
- **Verify the exported file with your own measurement script, not the agent's report. In one run every number agreed to within 0.0005 in.** `[tentative]` (L124)
  - Why: The report and the file can differ.
  - Tested on: one run.
- **Capture an agent CLI run in a non-interactive mode with streaming JSON output, then turn the log into a step table (a 70-step run took 8 min 51 s and about 178k tokens, and 40 of the steps were file reads).** `[tentative]` (L125)
  - Why: You can step through what the agent did afterwards.
  - Tested on: one CLI.
- **Budget for tool setup. The tool itself was 178 MB, a first build downloaded about 240 MB and the cache reached 1.1 GB. The installer turned on telemetry and auto-update by default and added its plugin to every agent app it found.** `[tentative]` (L126)
  - Why: Surprises in install footprints are best found before a long run.
  - Tested on: one install.
- **Label a walkthrough as a reconstruction when it was rebuilt from the final script, and label teaching diagrams as illustrations. Keep "what the code checked" apart from "what a person confirmed by printing".** `[confirmed]` (L131)
  - Why: Readers otherwise take a replay for a recording and a mesh check for a print result.
  - Tested on: two walkthrough pages.
- **After saving a long artifact, re-open the saved copy and check every section is there. Keep the full source beside it.** `[confirmed]` (L162)
  - Why: A save failed once and the recovered page lost a whole walkthrough section. A file-export step stopped responding on another run.
  - Tested on: two chats.
- **Check assembly order as well as the final fit. A part can seat in its final place and still catch a neighbour on the way down: install the highest pocket first and work downward with the pockets empty.** `[tentative]` (L163)
  - Why: Insertion paths are easy to forget.
  - Tested on: one assembly.
- **Show only the catches that happened. If the gate catches nothing, say so. Never stage a failure for the demo.** `[confirmed]` (L167)
  - Why: A render or a film that invents an "oops" trains the next agent to fake it. One project logged eight runs, six of them real non-zero exits, and kept two of those as the agent's own mistakes (a blown-out preview and a cache flag with nothing cached).
  - Tested on: two projects, one of them a short film.
- **Log every command, REPORT line and preview, with timestamps, and judge the run from those plus a real non-zero exit. Rebuild from scratch if the part will not pass. Do not treat a blown preview or a cache flag with nothing cached as a geometry failure.** `[tentative]` (L169)
  - Why: Eight logged runs: six non-zero exits, then two passes, the last rebuilt from scratch. Two of the six fails were the agent's own mistakes.
  - Tested on: one project.
- **Compare unrounded numbers when a file-vs-part check disagrees.** `[tentative]` (L170)
  - Why: A CAD-phase script rounded before comparing and reported a false mismatch.
  - Tested on: one bug in one pipeline.
- **When a screw has to work with more than one panel thickness, a window that shows the tip is a better check than a spacer. The rule is: look down the window. The tip must show past the window edge, or use the longer screw. The window design was pressure-tested in software, not printed.** `[tentative]` (L196)
  - Why: A hidden blind bore hid a too-short and a too-long case. The window makes both visible. Numbers generalised from a design review.
  - Tested on: one design review, not printed.
- **If a function must run, call it and throw if it is missing. A guard of the form "if obj.fit: obj.fit()" silently did nothing when the real method was named _fit, and the view never framed on load.** `[tentative]` (L198)
  - Why: A typo in a guard hides the failure.
  - Tested on: one modelling viewer.
- **If a needed tool is missing, say so and name the substitute. One run had no Blender and made its preview straight from the meshes. One brief told the agent to report an unavailable tool rather than fake the result.** `[tentative]` (L210)
  - Why: A fake render is worse than a labelled plain one.
  - Tested on: claimed: two chats.

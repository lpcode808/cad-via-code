# Stage 9: Verify and report

Lessons are grouped by the stage where you will need them. Each has a confidence tag and a note on what it was tested on.

## Lessons

### Agent workflow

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

### Headless Blender

- **Allow for a slow first run after idle (20 to 25 s here) and do not read it as a hang. EGL Error lines with no GPU are harmless if the PNG was saved.** `[tentative]` (L62)
  - Why: Timeouts set from warm runs fail the first call.
  - Tested on: tested.

### trimesh and Manifold

- **Make the validator raise as well as print: wrong overall length to within 2e-6 mm, base not on z = 0, more than one body, new islands, bridge too long. Then write a JSON report (size, bounds, volume, triangle count, watertight, one solid, flat bottom, islands, relief depth, print settings).** `[tentative]` (L216)
  - Why: A gate that stops the run is read by everyone. A report line is skipped.
  - Tested on: claimed: one validator read. Keys seen, values not.
- **A closed mesh does not prove a mechanism works. For a multi-part puzzle or joint, test a removal and reassembly sequence for collisions, check there is no overlap in the assembled pose, and check each part is a valid solid.** `[tentative]` (L218)
  - Why: One pass misread cuts on adjacent faces and stopped at four of six parts, and the closed-edge check still passed.
  - Tested on: claimed: one chat, run reported not seen.

### Print-in-place joints

- **Say what was not tested. The 1.22 mm overlap that holds a spinner band was never pull-tested.** `[tentative]` (L97)
  - Why: Honest limits are part of the lesson.
  - Tested on: one spinner. Printed on one printer (PLA, 0.4 mm nozzle).

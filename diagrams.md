# Diagrams

The first four are flow diagrams. Each is a Mermaid file in `assets/diagrams/` and a rendered SVG next to it. Wide ones have a `_tall` version for phones. To change one, edit the `.mmd` file and run `python3 site/render_diagrams.py`.

The [lesson figures](assets/figures/) are drawn by `python3 site/render_figures.py`. `assets/figures/figures.json` links each one to its note. All the SVGs are committed, so reading this page needs no network.

## The pipeline

![The pipeline in two rows. Row one: prompt, script, export, re-open and check the file. A failed check goes back to the script. Row two: slice, print, measure with calipers, update the lesson.](assets/diagrams/pipeline.svg)

Each step can fail without an error message. A render cannot tell a part from the same part 25.4 times too large, so the check at step 4 reads the exported file and prints numbers. Step 7 is the only step that touches the real part.

## Cloud or local

![Decision flow. Files on your computer lead to a local agent. Otherwise a chat that can run code and return files is enough. A chat that cannot run code gives you a script to run yourself. Every route ends by re-opening the exported file and checking it.](assets/diagrams/decision.svg)

A cloud chat is the quickest start. Move to a local agent when the job needs many runs, many files or a stable setup. The [agent page](guide/run-this-with-an-agent.md) lists what each vendor's sandbox can run.

## The clearance and fit loop

![The clearance loop in three steps. Find the gap on a printed plate and write it into the script. Freeze the gaps and change only the body until the print fits. Record a tentative lesson, or go back to the plate if the gap itself is wrong.](assets/diagrams/clearance_loop.svg)

Gaps come from a printed plate, not from the model (L91). Once a gap is proven, the script keeps it as one named constant and only the body changes. The plate in [Visuals](visuals.md) is a generic example with gaps of 0.30, 0.40, 0.50 and 0.60 mm. Those numbers are from one printer and are tentative.

## The confidence tags

![Confidence tags. A new note is tentative. A second source or a measured re-run makes it confirmed. A disagreeing source makes it contested. A claimed number loses its flag when it is seen in tool output or measured.](assets/diagrams/confidence_tags.svg)

`claimed` is a flag on a number, not a level of confidence. A note can be tentative and carry a claimed number at the same time.

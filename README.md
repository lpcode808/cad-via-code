# CAD via code

Notes on getting an AI assistant to design printable parts by writing code. The tools covered are build123d, CadQuery, OpenSCAD, headless Blender and trimesh. The notes come from working sessions on a small number of printers. They are not a standard.

<!-- for-humans:start -->
## For humans

CAD via code is a set of notes on getting an AI assistant to design a 3D-printable part by writing a script. A second script re-opens the exported file and checks it. A person decides whether to print. Each note says how sure it is and what it was tested on.

![The pipeline: prompt, script, export, re-open and check, slice, print, measure, update the lesson](assets/diagrams/pipeline.svg "The whole loop. The check at step 4 sends a failing file back to step 2, and a person runs step 6.")

### Start in 5 minutes

1. Pick where the assistant runs. A cloud chat needs nothing installed. A local agent runs on your own computer and can use your files. The [decision flow](assets/diagrams/decision.svg) has the details.
2. Copy a starter prompt below and fill in the part and the size.
3. Save the script the assistant gives you. Run it, or let the agent run it. If you run it yourself, do the one-time setup below first.
4. Check the exported file, not the assistant's report. Open [check_stl.py](https://github.com/lpcode808/cad-via-code/blob/main/code/check_stl.py), press "Download raw file" (your browser's Save Page saves a web page instead), and put it next to the STL. Run `python check_stl.py part_v1.stl --size 40 20 8 --volume 6173.8 --hole 6 0 0` with your own size, a volume you worked out by hand, and one `--hole WIDTH X Y` for each round hole. Every line should say PASS. SKIP means you gave no number to compare with: the checker cannot tell that a hole is in the wrong place unless you say where it belongs. To list the holes in a file, run [find_holes.py](https://github.com/lpcode808/cad-via-code/blob/main/code/find_holes.py).
5. Go through the checklist. Slice and print only when every line passes. The script cannot see thin walls, overhangs or tight clearances. The slicer preview can.

### One-time setup on your own computer

You need Python 3.11 to 3.14. The install takes about 1.7 GB of disk, so do it before a class, not during one. Run these one at a time in the folder you will work in.

macOS or Linux:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install cadquery trimesh numpy scipy networkx lxml
```

Windows PowerShell:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install cadquery trimesh numpy scipy networkx lxml
```

If Windows refuses to run the activate script, use `.venv\Scripts\activate.bat` from a Command Prompt instead. Open a new terminal later and you only need the activate line again. No admin rights, or a Chromebook? Use a cloud chat for steps 1 to 3 and ask it to run `check_stl.py` and paste the output.

### Copy block 1: starter prompt for a cloud chat

```text
Make a 3D-printable part with a Python script that uses CadQuery.

Part: [what it is]
Final size: [W] x [D] x [H] mm. All units are millimetres.
Printer: [printer], 0.4 mm nozzle, 0.2 mm layers, [PLA]. One body, no supports.
Print orientation: [flat face down].

Rules:
- Put every dimension in one constants block at the top.
- Export an STL named part_v1.stl.
- Re-open part_v1.stl with trimesh and print PASS or FAIL for: watertight,
  winding consistent, body count, size against the target, minimum z equal to 0.
- Show the complete script in one code block every time it changes.
- If a tool or package is missing, say so and name the substitute. Do not pretend a step ran.
- Do not call the part printable. End with three lists: requested, verified, not verified.
```

### Copy block 2: starter prompt for a local agent

```text
Work in this folder only. Make [part] for [printer], 0.4 mm nozzle, 0.2 mm layers, [PLA].
Final size [W] x [D] x [H] mm, one body, no supports.

1. Create a virtual environment. Install cadquery, trimesh and numpy.
   Pin the versions in requirements.txt.
2. Write part.py with every dimension in one constants block.
   It exports part_v1.stl next to the script.
3. Write check.py. It opens part_v1.stl from disk, not the object in memory,
   and prints target, measured and PASS or FAIL for: watertight, winding,
   volume, body count, size, minimum z equal to 0.
4. Run both scripts and paste the real output.
5. Stop after three fix attempts and say which check still fails.

Do not start a print or send anything to a printer.
End with three lists: requested, verified, not verified.
```

### Copy block 3: headless Blender command

```bash
blender -b --factory-startup --python-exit-code 1 -P script.py -- part.stl out.png
```

`-b` runs Blender without a window. `--factory-startup` ignores your saved settings. `--python-exit-code 1` makes a Python error fail the command instead of exiting 0 (L50). Everything after `--` goes to your script as its own arguments.

### Copy block 4: CadQuery export and mesh check

This one builds a sample block and then checks that block. Use it to see the whole loop, or as a template. To check a file you already have, use `check_stl.py` from step 4. Run it as `python export_and_check.py`. It exits with an error when a check fails. The same file is in `code/`.

```python
"""Build a part with CadQuery, export an STL, re-open the file and check the mesh.
Install: python -m pip install cadquery trimesh numpy
Run:     python export_and_check.py
Units are millimetres. Edit TARGET, EXPECT_VOLUME and the part, then run again. Raises an error on any failed check."""
import cadquery as cq
import numpy as np
import trimesh

TARGET = (40.0, 20.0, 8.0)          # expected X, Y, Z size in mm
TOL = 0.05                          # allowed size error in mm
EXPECT_VOLUME = 6173.8              # mm3, by hand: 40 x 20 x 8 = 6400, minus the 6 mm hole (226.2)

part = (cq.Workplane("XY").box(*TARGET, centered=(True, True, False))
        .faces(">Z").workplane().hole(6.0))
cq.exporters.export(part, "part.stl", tolerance=0.01, angularTolerance=0.05)

mesh = trimesh.load("part.stl")      # re-open the file, not the CadQuery object
mesh.update_faces((mesh.faces != mesh.faces[:, [1, 2, 0]]).all(axis=1))      # drop the zero-size triangles CadQuery leaves on domes and cones
size = mesh.extents
checks = {
    "watertight": bool(mesh.is_watertight),
    "winding consistent": bool(mesh.is_winding_consistent),
    "is a solid volume": bool(mesh.is_volume),
    "one body": len(mesh.split(only_watertight=False, repair=False)) == 1,
    "size matches target": bool(np.allclose(size, TARGET, atol=TOL)),
    "sits on the bed (min z = 0)": abs(mesh.bounds[0][2]) < 1e-6,
    "volume matches the hand sum": bool(mesh.is_volume and abs(mesh.volume - EXPECT_VOLUME) < 0.001 * EXPECT_VOLUME),
}
for name, ok in checks.items():
    print(("PASS " if ok else "FAIL ") + name)
print(f"size {size.round(2).tolist()} mm, volume {mesh.volume:.1f} mm3")
print("not checked here: where the holes are, wall thickness, overhangs, clearance, strength")
if not all(checks.values()):
    raise SystemExit("mesh check failed: fix the model before slicing")
```

### Copy block 5: verify before printing

```text
[ ] Re-opened the exported file and ran the checks on that (L130)
[ ] Watertight, winding consistent, one body, volume positive (L70, L75)
[ ] Size measured from the file and compared with the brief, in mm (L71)
[ ] No wall or feature thinner than the nozzle (L172)
[ ] Sliced by layer: no empty layers, nothing starting in mid-air (L74)
[ ] Clearances taken from a printed test plate, not from the model (L77, L91)
[ ] Looked at the geometry and the render separately (L121)
[ ] Opened the file in the slicer and read the size it reports (L15)
[ ] The report has three lists: requested, verified, not verified (L122)
[ ] A person decided to print. The agent did not start the print.
```

More detail on each line is in [Verify before printing](guide/run-this-with-an-agent.md#verify-before-printing).
<!-- for-humans:end -->

Want to see what is actually happening? Read [Under the hood](under-the-hood.md): code to shape, headless Blender, where the code runs, and how a model checks its own work.

## How to read a note

![How a note moves between confidence tags: tentative becomes confirmed or contested, and a claimed number loses its flag once it is seen or measured](assets/diagrams/confidence_tags.svg "Confidence tags and how a note moves between them.")

- **confirmed**: two or more independent sources, or reproduced when the note was re-run.
- **tentative**: one source or one project. Worth trying, not safe to rely on.
- **contested**: the sources behind the note disagree. The appendix shows both sides.
- **claimed** (in a note's "tested on"): a number came from an AI assistant's text, not from tool output that was seen.
- Every note says what it was tested on. Version-specific claims carry an "as of" date.
- **Print-in-place and clearance numbers all come from one printer** (PLA, 0.4 mm nozzle), so they are tentative or contested. Use them as a starting point for your own test plate.

## What is in here

| Path | What |
|---|---|
| `guide/` | 189 notes in nine stages, from planning a part to verifying and reporting |
| `tools/` | The same notes grouped by tool |
| `recipes.md` | Commands that ran, with the error next to its fix |
| `appendix.md` | Where the notes disagree, plus time and cost data points |
| `guide/run-this-with-an-agent.md` | Cloud or local, with a verify-before-printing checklist |
| `under-the-hood.md` | What is actually happening: code to shape, headless Blender, cloud VM or your computer, and the see-your-own-work loop, with real code and output |
| `diagrams.md` | Four diagrams: the pipeline, cloud or local, the clearance loop, the confidence tags |
| `visuals.md` | Renders and a mesh check made from the code in `code/` |
| `EXAMPLES.md` | The one worked example: a 608 bearing spinner and a clearance plate |
| `code/` | Runnable scripts: a checker for any STL or 3MF (`check_stl.py`), a hole finder (`find_holes.py`), export and mesh check, spinner family, stills renderer, mesh-check demo, glass scene, voxel solid, and `code/under-the-hood/` (box with a hole, headless Blender render, three-round fix demo) |
| `assets/` | Images and the diagram sources (`.mmd`) with their rendered SVGs |
| `site/` | A script that builds a static web version from the files above |

## For agents

These files are written for an assistant to read. A person can use them too.

- `lessons.json` is the single source for the notes: id, stage, tool, confidence, instruction, why, tested on.
- `prompts/01-prompt-card.md` is a short prompt to build a part. `prompts/02-review-pass.md` reviews a finished one.
- `guide/run-this-with-an-agent.md` says what a cloud sandbox and a local machine can run.

Do not paste the whole guide into an agent's standing instructions. Give it a prompt card and let it look up a note when something breaks.

## A caution

These notes were written by people and AI assistants working in a small set of sandboxes. Test each one in ten minutes before you rely on it. In these notes a person always pressed Start on a printer. An agent never did.

## Contributing

See `CONTRIBUTING.md`.

## Licence

Code is MIT (`LICENSE`). Text is CC BY 4.0 (`LICENSE-content`). Copyright holder: cad-via-code contributors.

Repository: [github.com/lpcode808/cad-via-code](https://github.com/lpcode808/cad-via-code). Site: [lpcode808.github.io/cad-via-code](https://lpcode808.github.io/cad-via-code/).

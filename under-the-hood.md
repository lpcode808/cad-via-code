# Under the hood

This page shows what happens between "make me a bracket" and a file a printer can use. Each section opens with a short version. The rest is below it: pseudocode, real code and real output.

The samples are in `code/under-the-hood/`. They ran on a Linux box with Python 3.12.3, CadQuery 2.8.0, trimesh 5.2.2 and Blender 4.0.2 (the Ubuntu package). The stills are illustrations from that run. None of these parts was printed.

## a. How CAD code becomes a shape

A CAD script describes a solid with exact numbers. A geometry kernel (OpenCascade, under CadQuery and build123d) turns that into faces, edges and curves. A mesh export chops the smooth faces into triangles. The slicer only ever sees the triangles.

```text
solid = box(40, 30, 12)        # millimetres, bottom face on z = 0
solid = cut_hole(solid, d=8)
solid = fillet(solid, r=2)
mesh  = tessellate(solid)
write_stl(mesh, "part.stl")
# outside this script, a slicer reads part.stl and writes G-code
```

![From a Python script to G-code: the geometry kernel makes exact solids, tessellation makes triangles, the mesh file goes to a slicer, and a person sends the G-code to the printer](assets/diagrams/cad_to_gcode.svg "From script to G-code. The script never talks to the printer.")

<!--more-->

### What B-rep and tessellation mean

B-rep means boundary representation: the solid is stored as faces, edges and curves with real numbers, not pixels. A box with a hole is still an exact box with an exact hole at this stage.

Tessellation turns each face into triangles so printers and viewers can read it. An STL file is a list of triangles. A 3MF file can also carry units and colours, but its printable core is still a mesh. The slicer plans layers from that mesh and does not know or care that Python made it.

### Real CadQuery sample

This is `code/under-the-hood/box_with_hole.py`, unchanged except for one comment that was wrong. Units are millimetres.

```python
"""CadQuery sample: a box with a through-hole and an edge fillet.

Dimensions are in millimeters (STL units). Export goes to outputs/.
"""

from pathlib import Path

import cadquery as cq

OUT = Path(__file__).resolve().parent / "outputs"
OUT.mkdir(parents=True, exist_ok=True)

# 40 x 30 x 12 mm block, an 8 mm hole through the top face, 2 mm fillet on the four vertical edges
part = (
    cq.Workplane("XY")
    .box(40, 30, 12, centered=(True, True, False))   # bottom face on z = 0, the print bed
    .faces(">Z")
    .workplane()
    .hole(8)
    .edges("|Z")
    .fillet(2)
)

stl_path = OUT / "box_with_hole.stl"
cq.exporters.export(part, str(stl_path))
print(f"wrote {stl_path}")
```

Run on the box with CadQuery 2.8.0, the mesh check gave 1032 triangles, watertight, winding consistent, a solid volume of 13755.8 mm3 and extents 40 x 30 x 12 mm. The bottom face sits at z = 0, so the part also passes the bed check in `code/check_stl.py`.

![A rounded block with a round hole through the top face, rendered by headless Blender from the exported STL](assets/under-the-hood/box_with_hole.png "The exported STL, rendered by the headless Blender script in section b. Background and brightness adjusted for this page.")

build123d works the same way: OpenCascade, then a mesh, then an STL. The syntax differs and the kernel does not.

## b. Blender and headless Blender

Blender, the app, has a window: a 3D viewport, panels and a render button. Headless Blender is the same program started with no window and told to run a Python script. The script imports a mesh, sets a camera and a light, writes a PNG and exits. That is how an agent or a cloud VM, which has no screen, can render a still.

```bash
blender -b --factory-startup --python-exit-code 1 -P render_stl.py -- model.stl out.png
```

<!--more-->

### What each flag does

| Flag | Meaning |
|---|---|
| `-b` | Background mode: no window |
| `--factory-startup` | Ignore saved preferences so every run starts the same |
| `--python-exit-code 1` | Make the command fail if the script raises an error |
| `-P script.py` | Run this Python file with the `bpy` module loaded |
| `--` | Everything after it is passed to your script, not to Blender |

### What the render script does

The full file is `code/under-the-hood/render_stl.py`. This is its core, shortened:

```python
import bpy
from pathlib import Path

stl_path = Path("outputs/box_with_hole.stl")
png_path = Path("outputs/box_with_hole.png")

bpy.ops.object.select_all(action="SELECT")      # clear the default scene
bpy.ops.object.delete()
bpy.ops.wm.stl_import(filepath=str(stl_path))   # import the mesh
obj = bpy.context.selected_objects[0]

cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
bpy.context.scene.collection.objects.link(cam)
bpy.context.scene.camera = cam
cam.location = (80, -90, 60)                    # then aim it at the part

light_data = bpy.data.lights.new("Key", type="AREA")
light_data.energy = 46000                       # the full script scales this with part size
light = bpy.data.objects.new("Key", light_data)
bpy.context.scene.collection.objects.link(light)
light.location = (50, 40, 100)

scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 32
scene.cycles.use_denoising = False              # see the note below
scene.render.filepath = str(png_path)
bpy.ops.render.render(write_still=True)
```

Blender here is only a camera. It does not build the part. The CAD kernel did that in section a.

Two things the run showed. The first render crashed with "Build without OpenImageDenoiser", because the Ubuntu Blender package has no denoiser and the script had it switched on. Setting `use_denoising = False` fixed it. The raw stills were also dark. The light had a fixed 400 W, and light falls off with the square of the distance, so every larger part was darker. The script now scales the light and the camera clip range with the part. The pictures on this page come from the earlier run, with their brightness lifted. The geometry is unchanged.

The same script also ran under the `bpy` Python wheel (Blender 5.3). It wrote an image that matched the Blender 4.0.2 still to within about 1 level out of 255 per pixel.

## c. Cloud VMs and your own computer

The same Python can run in two places. The difference is whose CPU, whose disk and which tools are installed. A cloud coding agent starts a fresh Linux VM for a session. It can clone files, install packages and keep a terminal open. A local agent runs commands on your own computer, with your RAM, your GPU and the tools you already installed.

| | Cloud sandbox or agent VM | Your own computer |
|---|---|---|
| Whose machine | The provider's | Yours |
| Setup | Nothing to install, but tools may be missing | You install and keep the tools |
| Lifetime | Short sessions that can reset | As long as you keep it |
| Cost of heavy renders | Provider limits apply | Your CPU or GPU time |
| Commands | The agent runs them in the VM | You approve them |

<!--more-->

![Where the code runs: the model writes a script, it runs in a cloud VM or on your computer, the same tools run in both, files and numbers come back, and you check that the tools exist before trusting the run](assets/diagrams/where_it_runs.svg "Same script, two possible places to run it.")

### What to check before you trust a run

Which of these exist in the place you are using: CadQuery or build123d, trimesh, headless Blender, and a way to get files back out. Vendor VMs differ in all four. `tentative`, as of Nov 2026: whether a given product's VM has Blender, allows `apt` or `pip`, or has network access was not re-checked against a current vendor page for this section. Test with one command first, such as `blender --version`. The [agent page](guide/run-this-with-an-agent.md) lists what each vendor documents, with sources.

## d. The loop where the model sees its own work

An agent that writes CAD and never looks at the result will ship broken meshes. A useful loop gives it two ways to look: numbers from the mesh checks and a rendered picture. It reads both, edits the script and runs again.

![The see-your-own-work loop: write the script, export, render a still and run the checks, judge. A failed check goes back to the script. A pass goes to a human look, then a test print. A failed print goes back to the script.](assets/diagrams/see_loop.svg "The loop, including the two outside checks: a human look and a test print.")

<!--more-->

### Is "hill climbing" the right word?

Partly. Hill climbing is local search: change one thing, keep the change if the score improves, repeat. That describes the inner loop here, where the agent fixes an open shell or thickens a wall and re-checks.

It breaks down in three places:

- The score is narrow. A mesh can be watertight and still fail to print because of clearance, orientation or a weak joint.
- Local search can stall. Every small edit looks fine, but the real problem needs a different design. A model can also stop at "good enough" when the checks pass.
- Models misread images sometimes. A picture is evidence, not proof.

The signals that move the search off a stuck point come from outside the loop: a person looking at the part, a slice preview and a test print. So hill climbing is a fair word for teaching the inner loop. It is not a fair word for the whole process.

### Pseudocode

```text
goal = "L-bracket, watertight, wall >= 0.8 mm, looks like an L"

for attempt in 1..N:
    run cad_script.py          -> part.stl
    render part.stl            -> part.png
    checks = mesh_checks(part.stl)

    if not checks.ok:
        edit cad_script.py using the numbers and part.png
        continue

    if a_person_or_slice_preview_says_no:
        edit cad_script.py
        continue

    break                      # ready for a test print
```

### Three real iterations

The script is `code/under-the-hood/iteration_demo.py` and the results are in `code/under-the-hood/iterations/summary.json`. The first part is a deliberately broken mesh. The other two are CadQuery solids.

| Round | What it is | Watertight | Solid volume | Wall estimate | Result |
|---|---|---|---|---|---|
| 1 | Open channel with no lid | no | no | none (not a solid) | fail |
| 2 | Flat plate with a hole, 0.4 mm thick | yes | yes | 0.4 mm | fail (below 0.8 mm) |
| 3 | L-bracket, 2.4 mm thick | yes | yes | 2.4 mm | pass |

![Round 1: an open box with no top face, so the mesh is not a closed solid](assets/under-the-hood/iter1_open_shell.png "Round 1. The interior is visible because the lid is missing.")

![Round 2: a flat plate with a small hole, closed but only 0.4 mm thick](assets/under-the-hood/iter2_thin_solid.png "Round 2. Closed, but too thin.")

![Round 3: an L-bracket with a base and an upright wall, 2.4 mm thick, which passes the checks](assets/under-the-hood/iter3_printable.png "Round 3. Passes every check in the script.")

The wall estimate is rough. The script picks 5000 random points on the surface with a fixed seed, shoots a ray inward from each and measures the distance to a far side that faces the opposite way. It reports the 0.5th percentile. That is enough to fail the 0.4 mm plate, fail a 2.4 mm slab with one 0.3 mm fin on it, and pass the 2.4 mm bracket. A smaller feature can still slip through. It is not a slicer's wall analysis. A pass here means "no obvious problem", not "it will print".

The stills are illustrations from a real run, with the background and brightness adjusted for this page. They were not printed.

### What was run

- `box_with_hole.py` wrote a 40 x 30 x 12 mm STL. `mesh_check.py` read it back and printed the numbers above.
- `render_stl.py` rendered it with Cycles on the CPU, 32 samples, 800 by 600 pixels.
- `iteration_demo.py` wrote the three STL files and `summary.json`.
- Versions: Python 3.12.3, CadQuery 2.8.0 with OCP 7.9.3.1, trimesh 5.2.2, Blender 4.0.2.
- Install: `pip install -r code/under-the-hood/requirements.txt`. Blender is a separate install and must be on the path.

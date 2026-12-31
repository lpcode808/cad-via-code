# Recipes

Verbatim commands that ran, and the error next to its fix. A command is **tested** if it was executed in a sandbox and the result was checked. A command is **documented** if it comes from a tool guide and was not run in that chat. Nothing here was sent to a printer. On the site every code block has a Copy button.

**Can I run it here?** Recipes 6 and 10 to 14 use files in this repository. Recipes 1, 3, 5, 7 and 8 record commands from other projects. They name scripts that are not in this repository (`part_b3d.py`, `finish.py`, `lib/cadpipe.py`, `mesh_report.py`, `render_house.py`, `svg_color_extrude.py`). Read them for the flags and the order of steps, or ask an agent to write the missing script.

## 1. Headless Blender, two-phase lab (tested)

Phase 1 writes the solid, the mesh, and a plan file. Phase 2 imports the mesh, checks it against the plan, renders stills and exports the print file. Tested with build123d 0.13.0 and the bpy 5.2.2 LTS wheel on Python 3.13, no GPU. A later project used the same flags with the apt Blender 4.0.2 package when the download site was unreachable.

### Install and version check

```
pip install build123d cairosvg
python3 -c "import build123d; print(build123d.__version__)"
# 0.13.0

blender --version
python3 -c "import bpy; print(bpy.app.version_string)"
# 5.2.2 LTS
pip index versions bpy
```

`pip install bpy` finds nothing unless the Python version matches (5.2.2 needs 3.13). The wheel is about 400 MB.

### Phase 1

```
python3 part_b3d.py --out out
# look for one REPORT line, for example:
# REPORT {"solids": 1, "valid": true, "volume_mm3": ..., "fail": []}
```

The output folder holds `plan.json`, `part.step`, `part.stl`, `part.3mf` and the line drawings. Warm run about 5 s. The first import was 13 s.

### Phase 2

```
blender -b --factory-startup --python-exit-code 1 -P finish.py -- --part out --out print
```

Read left to right. `-b` is no window. `--factory-startup` starts a clean scene. `--python-exit-code 1` makes a Python exception a real failure. `-P` runs the script. Everything after `--` is for the script. Print one `REPORT` line. Warm run about 3 s. A first run after idle took 20 to 25 s (not a hang).

The same `finish.py` also runs under the bpy wheel. Check the log for `Traceback` and `REPORT` as well as the exit code.

## 2. Errors and fixes (tested unless noted)

| What you see | What it usually means | Fix |
|---|---|---|
| Exit code 0, no STL, or a "success" that did no work | The Blender app exits 0 on a Python exception unless told otherwise | Pass `--python-exit-code 1`. Search the log for `Traceback` and `REPORT`. |
| An extra 12 triangles and 1 mm of height in the STL | The default cube, camera and light were still in the scene | Clear the scene first (`read_factory_settings(use_empty=True)`) and export with `export_selected_objects=True`. |
| `ModuleNotFoundError: No module named 'networkx'` from a mesh check | The mesh is open, and trimesh tried to repair it while counting bodies | The mesh has failed. Count with `mesh.split(only_watertight=False, repair=False)`, which reports instead of repairing. |
| `FAIL pinched points` from `check_stl.py` | Two parts of the shape touch at one point only. It is one body on paper and falls apart in the hand | Overlap them by at least 0.4 mm, then `union` them. |
| `FAIL hole ... then a gap, then solid` from `check_stl.py` | The hole goes through one wall of a bracket or a box, and the wall behind it is not drilled | If both walls need the hole, cut through both. If one wall is right, add the DEPTH the message gives to `--hole`. |
| `FAIL thinnest spot ... all that joins two blocks` from `check_stl.py` | A sheet or a wire thinner than 0.4 mm holds two blocks together. The file cannot say whether that is meant or a mistake, so it fails until you say | A mistake: make it at least 0.8 mm thick. Meant to bend or snap off: add `--hinge` with its thickness, and how many if there is more than one (`--hinge 0.3 2`). For a wire or a small tab, thinner than 0.4 mm both ways, it is `--wire` (`--wire 0.3 4`). The FAIL line suggests the one to use. The rest of the part keeps its limit. A wire this thin may not print, so look at its layers in the slicer first. |
| `pip install bpy` finds nothing | The wheel does not match this Python | Use Python 3.13 for bpy 5.2.2, or run the Blender app instead. If the download site is blocked, the package manager may give 4.0.2. |
| 6 non-manifold edges and about half the volume missing after a boolean | The FLOAT solver with a flush cutter | Use the EXACT or MANIFOLD solver, make cutters overshoot by 1 mm, and compare the volume with the plan. |
| `EGL Error` or `GL Error (0x3009)` in the log, but the PNG was saved | No GPU. The message is harmless | Do not treat it as a failed render. |
| Changing the STL tolerance did nothing (520 triangles both times) | OpenCASCADE cached the finest mesh | Rebuild the shape, then export once per tolerance. |
| 0.01 mm walls reported on a 4 mm part | Rays grazed the edge of engraved letters, or real slivers sit between letters | Count a hit only on the far side of a wall. Ignore grazes when the face is nearly vertical. Treat real slivers as warnings, not always as a fail. |
| A file-vs-part size check fails but the part looks right | The script rounded before comparing | Compare the unrounded numbers. |
| A probe in the plan reports a hit of nothing | The ray was aimed through an arch or a hole | Re-aim the probe at solid material and write that into the plan. |
| 12 self-touching triangle pairs on a new emblem | A feature thinner than the nozzle (0.24 mm teeth slots here) | Simplify or thicken the feature (a plain jaw cleared it). Do not confuse this with the 12 false pairs that only share a vertex. |
| Mid-air islands in a layer scan under engraved letters | Letters were squared into a sloped face | Cut or engrave the letters in a level plane. |
| 57.5 mm² of unexpected overhang on a chamfered edge | Phase 1 chamfered one face and Phase 2 printed a different face down | Pass the print orientation into Phase 1 and record it in the plan. Phase 2 should warn if you override it. |
| A 45° bed chamfer is flagged as an overhang | Float error and the facets of a curve tip the face past 45° | Use a steeper edge (50° was used) or design to 40°. |
| Preview is plain grey | The imported mesh arrived with empty material slots | `materials.clear()` before appending your own. Use a saturated colour so a miss is obvious. |
| Preview is black | Cycles in an empty scene with no light | Try Workbench first (about 0.5 s a view in one sandbox). That result is contested on older package builds. See the appendix. |
| First run takes 20 to 25 s after idle | Files are loading from disk | Do not treat it as a hang. Timeouts should be set from a cold start. |
| Blown-out previews, or a cache flag with nothing cached | The agent's own mistake, not a mesh failure | Log it, then re-run. Do not invent a geometry "oops" to fill a demo. |

## 3. Text-to-solid CLI (documented, not run in that chat)

As of the guide it came from:

```
npx skills install earthtojake/text-to-cad
# Python 3.11 or newer

inspect refs --facts --planes --positioning
# then targeted measure, align, or diff, and a snapshot review

# from the same generator run:
#   --stl meshes/part.stl --3mf meshes/part.3mf
# loosen a too-fine mesh:
#   --mesh-tolerance 0.2 --mesh-angular-tolerance 0.2
```

The generator `.py` is the master. Do not edit the generated STEP. Change a named parameter and regenerate. Default mesh deflection in that guide was 0.02 linear / 0.05 angular, which is finer than a 0.4 mm nozzle needs.

## 4. Slicer notes that came up with these runs

- Take time and grams from the slicer, not from solid volume. One boat model was estimated at about 4 h 27 m and 50 g of PLA, supports off. That model has not been printed.
- Do not scale a print-in-place assembly in the slicer: the gaps scale too. Change the source parameter and rebuild. Predicted, not printed.
- Confirm a 3MF opens with separate bodies, millimetres, 100 percent scale and the intended orientation before trusting the plate.

## 5. CadQuery sandbox pipeline (tested)

Used on Ubuntu 24.04, 4 CPUs, no GPU, Python 3.13, CadQuery 2.8.0, trimesh, apt Blender 4.0.2. A full idea run took about 4 minutes (STL, STEP, five renders, printability check, walkthrough). Rebuild from the prompt's code in an empty folder produced the same measurements as v3.

On some shared mounts, run `bash setup.sh` and `bash run.sh`. `./run.sh` is not executable.

### setup.sh (install once)

```
#!/usr/bin/env bash
# If the Blender download site is blocked, apt gives 4.0.x (Cycles CPU only).
set -euo pipefail
apt-get update -q && apt-get install -y -q blender
python3 -m pip install --break-system-packages -q cadquery trimesh manifold3d svgelements
# optional mesh-only path (marching cubes, decimation, layer sections, ray tests):
python3 -m pip install --break-system-packages -q scikit-image scipy fast-simplification shapely rtree embreex
blender -b --version | head -1
python3 -c "import cadquery; print('cadquery', cadquery.__version__)"
```

build123d could not share this environment (different OCP builds). Use a separate venv:

```
python3 -m venv b3d && b3d/bin/pip install build123d trimesh manifold3d
```

### run.sh

```
#!/usr/bin/env bash
# Usage: bash run.sh ideas/part.py [--samples 96]
set -euo pipefail
cd "$(dirname "$0")"
command -v blender >/dev/null || { echo "blender missing: run setup.sh" >&2; exit 1; }
python3 lib/cadpipe.py "$@"
```

The idea file names every dimension, returns one or more solids from `build()`, and lists what is not verified. Defaults that were not measured are labelled assumed.

### Exact size (the padded-box bug)

`Shape.BoundingBox()` and `AddOptimal` with its defaults read the export triangulation. A 75 mm part failed Size X at 75.24 mm. This call, with triangulation and tolerance both off, then measured 75.01 mm (tested):

```
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
box = Bnd_Box()
BRepBndLib.AddOptimal_s(shape.wrapped, box, False, False)
```

In build123d, `part.bounding_box()` was already exact on one 60 mm part, before any mesh existed. Measure size before export, or use the exact call either way.

### 3MF from build123d (tested: writes unit="millimeter")

```
from build123d import Mesher
m = Mesher()
m.add_shape(part)
m.write("out.3mf")
```

### Cycles on apt Blender 4.0.2 (tested)

```
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.use_denoising = False   # no OIDN in this build; leaving it on errors
scene.cycles.samples = 96            # 16-24 is enough for a draft
```

A later house-render script (render-only, never writes the mesh) is:

```
blender -b --factory-startup --python-exit-code 1 -P render_house.py -- part.stl out --samples 64
```

One copy of this script was run without `--factory-startup` and `--python-exit-code 1`. The script itself clears the scene. Keep those flags anyway (see section 2). It sets `scale_length = 0.001` so a millimetre mesh is framed in metres. Do not export an STL from that scene (L52).

`transform_apply` refused an imported STL as "multi user" in Blender 4.0. Rotate and drop to z = 0 with the object transform only, and leave the mesh data untouched.

A one-line mesh report (read-only, tested):

```
python3 mesh_report.py part.stl
# prints faces, watertight, body count, size, volume, a short hash
```

A turntable from a folder of frames (`0000.png` ...):

```
# 12 fps, three loops, no audio
ffmpeg -v error -y -stream_loop 2 -framerate 12 -i frames/%04d.png \
  -map_metadata -1 -c:v libx264 -crf 22 -preset slow -pix_fmt yuv420p \
  -movflags +faststart out.mp4
```

## 6. Independent mesh check (tested)

Re-open the saved STL and measure it with trimesh, not with the CAD tool's own report (L124, L130). A typical open:

```
import trimesh
m = trimesh.load("part.stl", force="mesh")
# if the file is a scene, concatenate the bodies first
print(m.is_watertight, m.is_winding_consistent, len(m.split(only_watertight=False, repair=False)), m.volume, m.extents)
```

## 7. text-to-solid CLI (tested)

The earlier section 3 was from a guide that was not run in that chat. This sequence was run:

```
uv tool install cad
cad telemetry off
cad update auto off
cad plugin update auto off
cad doctor
cad server start
cad run part.py
cad model inspect <id>
cad model dfm <id> --process printing --technology fdm --material pla
cad model export <id> part.stl part.3mf --tolerance 0.02
cad server stop
```

The installer turned telemetry and auto-update on, and added its plugin to every agent app it found. The first build downloaded about 240 MB and the cache reached 1.1 GB. Later builds took 0.35 to 0.5 s. Stop the server after a session. It held 2.4 GB with two models open.

## 8. SVG or EPS to a multi-colour 3MF (tested)

For an Illustrator EPS, skip any binary header until `%!PS-Adobe`, truncate at the first `%%EOF`, then:

```
gs -dSAFER -dBATCH -dNOPAUSE -dEPSCrop -sDEVICE=pdfwrite -dNoOutputFonts \
  -sOutputFile=out.pdf in.eps
pdftocairo -svg out.pdf out.svg
inkscape out.svg --actions="select-all:all;object-to-path;object-stroke-to-path;path-flatten;export-plain-svg;export-filename:out.flat.svg;export-overwrite;export-do"
python3 svg_color_extrude.py out.flat.svg --height 1.2 --out out/logo
# optional backing plate: --base 0.4
```

One body per fill, millimetre units, first XY quadrant, binary STL. SVG Y is flipped to match the drawing on the bed. Do not call it ready until the 3MF opens with separate colour bodies. The extruder refuses clip paths, text, use, masks and images.

OpenSCAD, when a script is already the master:

```
openscad -o out.stl script.scad
```

## 9. After a CLI slice (tested)

CLI slices usually leave `printer_model` only at the end of the file. Insert the printer, profile, filament, time and grams above `HEADER_BLOCK_END` before any cloud upload, and bake a thumbnail. A cloud library card is not a job on the machine. Nobody starts a print from these notes.

Height-band colour: put the change at the first artwork-only layer, not at the last full-silhouette layer (on 0.20 mm layers that was 3.4 mm, not 3.2 mm). Do not delete a layer. Do not pass `--ensure-on-bed` to a two-body slice if the bodies must stay on top of each other. It drops the upper body onto the bed.


## 10. A glass of liquid with droplets, headless Cycles (generalised, run on bpy 5.3.0)

Origin: a roughly 110-line scene script in a chat with an AI assistant (Blender 4.3.2). In that chat the script was read, but the output was not seen, so the original run is **claimed**. This is a rewritten, shortened version. It was run on the bpy 5.3.0 wheel (Python 3.13, CPU only): a 960 by 540 render at 48 samples took 9.2 s, and the image showed an amber liquid in a clear tumbler with droplets and visible grain (denoising off). Nothing in it is specific to the original scene.

![A tumbler of amber liquid with condensation droplets on a dark table, rendered by the script below at 48 samples](assets/glass_scene.png "Rendered by the script below at 48 samples. The grain is visible because denoising is off.")

What it shows: empty factory scene, seeded random, lathe meshes from rings of vertices, Principled glass with `Transmission Weight`, a liquid mesh slightly inside the glass with a Volume Absorption node on the Material Output Volume socket, squashed-sphere droplets, aimed area lights, and a PNG written beside the script. Expect deprecation warnings for `use_nodes` on bpy 5.3.

```python
"""Glass of liquid with condensation, rendered headless in Cycles.
Run: blender -b --factory-startup --python-exit-code 1 -P glass_scene.py   (or: python glass_scene.py with the bpy wheel)
The PNG is written beside this script. Units: 1 unit is about 1 cm of glass."""
import bpy
from math import cos, sin, pi
from mathutils import Vector
from random import Random
from pathlib import Path

rng = Random(7)                                   # seeded: the droplet pattern repeats
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 48
scene.cycles.adaptive_threshold = .035
scene.cycles.sample_clamp_indirect = 4.0          # fewer fireflies through glass
scene.cycles.use_denoising = False                # no OIDN in some builds
scene.render.resolution_x, scene.render.resolution_y = 960, 540
world = bpy.data.worlds.new('Ambient'); scene.world = world; world.use_nodes = True
bg = world.node_tree.nodes['Background']
bg.inputs[0].default_value = (.22, .27, .32, 1); bg.inputs[1].default_value = .26

def material(name, color, rough=.4, transmission=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    for key, val in [('Base Color', (*color, 1)), ('Roughness', rough), ('Transmission Weight', transmission)]:
        p.inputs[key].default_value = val         # Blender 4.x socket names
    return m

def mesh(name, verts, faces, mat):
    data = bpy.data.meshes.new(name); data.from_pydata(verts, [], faces); data.update()
    ob = bpy.data.objects.new(name, data); scene.collection.objects.link(ob)
    ob.data.materials.append(mat)
    for f in data.polygons: f.use_smooth = True
    return ob

def lathe(name, x, y, profile, mat, n=64):
    """profile = [(radius, z), ...]; rings of vertices joined by quads."""
    rows = [[(x + r * cos(i * 2 * pi / n), y + r * sin(i * 2 * pi / n), z) for i in range(n)] for r, z in profile]
    faces = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i)
             for j in range(len(rows) - 1) for i in range(n)]
    return mesh(name, [v for row in rows for v in row], faces, mat)

def aim(ob, target):
    ob.rotation_euler = (Vector(target) - ob.location).to_track_quat('-Z', 'Y').to_euler()

# table
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
bpy.context.object.data.materials.append(material('Table', (.12, .06, .03), .35))

# glass shell: rolled rim, thick base. Liquid sits a little inside it.
CX, CY = 0.0, 0.0
glass = material('Glass', (1, 1, 1), .03, 1.0)
lathe('Tumbler', CX, CY, [(.001, .02), (.48, .02), (.51, .05), (.58, 1.98), (.57, 2.0), (.55, 2.0), (.543, 1.98), (.475, .12), (.001, .12)], glass)
liquid = material('Liquid', (.28, .08, .014), .11, .9)
nt = liquid.node_tree
ab = nt.nodes.new('ShaderNodeVolumeAbsorption')   # thick centre absorbs more than the thin edge
ab.inputs['Color'].default_value = (.46, .095, .019, 1); ab.inputs['Density'].default_value = 2.3
nt.links.new(ab.outputs[0], nt.nodes['Material Output'].inputs['Volume'])
lathe('Liquid', CX, CY, [(.001, .121), (.473, .121), (.531, 1.60), (.52, 1.595), (.001, 1.592)], liquid)

# condensation: small squashed spheres on the lit side, radius follows the taper
for i in range(60):
    a = rng.uniform(-pi, .15); z = rng.uniform(.28, 1.53); r = .51 + .035 * z; s = rng.uniform(.006, .025)
    bpy.ops.mesh.primitive_uv_sphere_add(location=(CX + r * cos(a), CY + r * sin(a), z), segments=12, ring_count=8)
    d = bpy.context.object; d.scale = (s, s, s * 1.35); d.data.materials.append(glass)
    bpy.ops.object.shade_smooth()

bpy.ops.object.camera_add(location=(2.6, -6.2, 2.7)); scene.camera = bpy.context.object
scene.camera.data.lens = 55; aim(scene.camera, (0, 0, .95))
for name, loc, tgt, power, col, size in [('Key', (-3, -2, 5), (0, 0, 0), 570, (1, .84, .64), 3),
                                          ('Rim', (2, 2.4, 3), (0, 0, 1), 235, (.76, .87, 1), 1.8)]:
    bpy.ops.object.light_add(type='AREA', location=loc); o = bpy.context.object; o.name = name
    o.data.energy, o.data.color, o.data.size = power, col, size; aim(o, tgt)

scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = str(Path(__file__).resolve().with_suffix('.png'))
bpy.ops.render.render(write_still=True)
print('wrote', scene.render.filepath)
```

Run it with `python glass_scene.py` in an environment that has the bpy wheel, or `blender -b --factory-startup --python-exit-code 1 -P glass_scene.py`. For a cleaner image, raise `samples` or turn on denoising where the build has it.

## 11. Voxel solid to a manifold STL, with a repair pass and a validator (generalised, run)

Origin: a roughly 150-line trimesh and scipy generator in a chat with an AI assistant. The first 192 lines and the validator were read. The run was **claimed**, not seen. This is a rewritten, smaller generator with the same ideas: a pitch that matches the nozzle and layer height, a well-composed repair pass, a vertex-fan check, a layer-by-layer island and bridge check, and a re-open check. Run with numpy 2.5.5, scipy 1.18.1 and trimesh 5.1.1.

The test shape includes a block that touches the body only along an edge. Without the repair pass the mesh was not watertight and had 2 bodies, and the validator raised "not watertight". With the pass (16 cells filled) the mesh was watertight, one body, 24.0 by 10.8 by 6.0 mm, zero new islands, and a largest bridge of 0.8 mm. The script raises if a bridge is longer than `MAX_BRIDGE_MM` (L215, L216). Nothing was printed.

```python
"""Voxel solid -> manifold STL, with a well-composed repair pass and a validator.
Install: python -m pip install numpy scipy trimesh
Run:     python voxel_solid.py
Units are millimetres. X length, Y width, Z up. Pitch matches a 0.4 mm nozzle and 0.2 mm layers."""
from pathlib import Path
import collections, json
import numpy as np
from scipy import ndimage as ndi
import trimesh

OUT = Path(__file__).resolve().parent
PITCH = np.array([.4, .4, .2])
SHAPE = (60, 30, 40)                       # 24.0 x 12.0 x 8.0 mm
MAX_BRIDGE_MM = 1.6                        # longest unsupported reach allowed in one layer. Settle it on your printer.
FACE6 = ndi.generate_binary_structure(3, 1)  # 6-connectivity

def make_voxels():
    x, y, z = np.meshgrid((np.arange(SHAPE[0]) + .5) * PITCH[0],
                          (np.arange(SHAPE[1]) + .5) * PITCH[1] - SHAPE[1] * PITCH[1] / 2,
                          (np.arange(SHAPE[2]) + .5) * PITCH[2], indexing='ij')
    body = (np.abs(y) < 4.8) & (z < 3.2)                       # low block
    cab = (np.abs(y) < 3.6) & (z < 6.0) & (x > 6) & (x < 17)   # raised block
    ball = ((x - 20)**2 + (y * 1.0)**2 + (z - 3.2)**2) < 2.8**2 # a round feature
    occ = body | cab | ball
    # one more block that touches only along an edge: this is the trap
    occ |= (np.abs(y - 5.4) < 0.6) & (np.abs(x - 3) < 1.0) & (z > 3.2) & (z < 4.4)
    return occ

def well_compose(occ, envelope=None, max_iter=32):
    """Fill 2x2x2 blocks whose filled or empty cells are not 6-connected."""
    bad = np.zeros(256, bool)
    for code in range(1, 255):
        c = np.array([(code >> i) & 1 for i in range(8)], bool).reshape(2, 2, 2)
        bad[code] = ndi.label(c, FACE6)[1] > 1 or ndi.label(~c, FACE6)[1] > 1
    sl = [(slice(a, occ.shape[0] - 1 + a), slice(b, occ.shape[1] - 1 + b), slice(c, occ.shape[2] - 1 + c))
          for a in (0, 1) for b in (0, 1) for c in (0, 1)]
    filled = 0
    for _ in range(max_iter):
        codes = np.zeros(tuple(s - 1 for s in occ.shape), np.uint8)
        for bit, s in enumerate(sl):
            codes |= occ[s].astype(np.uint8) << bit
        amb = bad[codes]
        if not amb.any():
            return occ, filled
        before = int(occ.sum())
        for s in sl:
            occ[s] |= amb if envelope is None else (amb & envelope[s])
        filled += int(occ.sum()) - before
        if int(occ.sum()) == before:
            raise ValueError('repair would grow past the solid envelope')
    raise ValueError('repair did not converge')

def boundary_mesh(occ):
    """One quad (two triangles) per exposed voxel face, vertices shared on the lattice."""
    p = np.pad(occ, 1)
    verts, faces, index = [], [], {}
    def vid(ix):
        if ix not in index:
            index[ix] = len(verts); verts.append(ix)
        return index[ix]
    for axis in range(3):
        for sign in (-1, 1):
            nb = np.roll(p, -sign, axis=axis)
            exposed = np.argwhere(p & ~nb)
            for cell in exposed:
                c = cell - 1                                   # undo padding
                u, v = [a for a in range(3) if a != axis]
                base = c.copy(); base[axis] += (1 if sign > 0 else 0)
                q = []
                for du, dv in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    k = base.copy(); k[u] += du; k[v] += dv
                    q.append(vid(tuple(k)))
                # orient so the normal points out
                n = np.zeros(3); n[axis] = sign
                a, b, c2 = [np.array(verts[i], float) for i in q[:3]]
                flip = np.dot(np.cross(b - a, c2 - a), n) < 0
                tri = [(q[0], q[2], q[1]), (q[0], q[3], q[2])] if flip else [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
                faces += tri
    v = np.array(verts, float) * PITCH
    v[:, 1] -= occ.shape[1] * PITCH[1] / 2
    return trimesh.Trimesh(v, np.array(faces), process=True)

def validate(mesh, occ):
    if not mesh.is_watertight: raise ValueError('not watertight')
    if not mesh.is_winding_consistent or not mesh.is_volume: raise ValueError('winding or signed volume failed')
    if len(mesh.split(only_watertight=False, repair=False)) != 1: raise ValueError('more than one body')
    adj = mesh.face_adjacency
    nbr = collections.defaultdict(set)
    for a, b in adj: nbr[int(a)].add(int(b)); nbr[int(b)].add(int(a))
    for inc in mesh.vertex_faces:                 # a vertex link must be one connected fan
        inc = {int(i) for i in inc if i >= 0}
        if not inc: continue
        seen = {next(iter(inc))}; todo = list(seen)
        while todo:
            for n in (nbr[todo.pop()] & inc) - seen: seen.add(n); todo.append(n)
        if seen != inc: raise ValueError('non-manifold vertex fan')
    if abs(mesh.bounds[0, 2]) > 1e-9: raise ValueError('base is not on z = 0')
    islands, bridge = 0, 0.0
    for k in range(1, occ.shape[2]):              # layer-by-layer print check
        lab, n = ndi.label(occ[:, :, k])
        for i in range(1, n + 1):
            if not np.any((lab == i) & occ[:, :, k - 1]): islands += 1
        new = occ[:, :, k] & ~occ[:, :, k - 1]
        if new.any():
            d = ndi.distance_transform_edt(~occ[:, :, k - 1], sampling=PITCH[:2])
            bridge = max(bridge, float(d[new].max()))
    return dict(islands=islands, max_bridge_mm=round(bridge, 3))

if __name__ == '__main__':
    occ = make_voxels()
    occ, filled = well_compose(occ, None)
    if ndi.label(occ, FACE6)[1] != 1: raise ValueError('not one 6-connected component')
    mesh = boundary_mesh(occ)
    rep = validate(mesh, occ)
    if rep['islands']: raise ValueError(f"{rep['islands']} new islands")
    if rep['max_bridge_mm'] > MAX_BRIDGE_MM: raise ValueError(f"bridge {rep['max_bridge_mm']} mm is over the {MAX_BRIDGE_MM} mm limit")
    mesh.export(OUT / 'voxel_solid.stl')
    back = trimesh.load(OUT / 'voxel_solid.stl')   # re-open and gate again
    assert back.is_watertight and back.is_volume
    report = dict(cells_filled_by_repair=filled, size_mm=[round(float(e), 3) for e in back.extents],
                  volume_mm3=round(float(back.volume), 2), triangles=len(back.faces), **rep)
    (OUT / 'voxel_report.json').write_text(json.dumps(report, indent=1)); print(report)
```

## 12. Export and mesh check in one script (tested)

Paste this. It builds a block with a hole in CadQuery, exports an STL, re-opens the file with trimesh and prints PASS or FAIL for seven checks. It was run with CadQuery 2.8.0 and trimesh 5.1.1 and all seven passed. A second run with a wrong target size printed FAIL for the size check and exited with code 1. The same file is `code/export_and_check.py`.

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

Change `TARGET` and the part, then run it again. Read the file back, as the script does. A check on the CadQuery object in memory can pass while the exported file is wrong (L130).

## 13. A spinner family and a clearance plate from CadQuery (tested, not printed)

Paste this to rebuild the three exported files and the stills.

```bash
python -m pip install cadquery trimesh numpy scipy bpy    # bpy needs Python 3.13 exactly
python code/spinner_family.py
python code/render_stills.py
```

`spinner_family.py` makes a three-lobed body with a 22.0 mm seat for a 608 bearing, a round cap with a 7.6 mm peg, and a plate with four pins in holes. The hole gaps are 0.30, 0.40, 0.50 and 0.60 mm, marked by one, two, three and four dots so you can still tell them apart off the bed. The script writes `spinner_body.stl`, `spinner_cap.stl` and `clearance_plate.stl`, re-opens each one and prints a `REPORT` line. The run gave:

| File | Bodies | Watertight | Volume (mm3) | Size (mm) |
|---|---|---|---|---|
| `spinner_body.stl` | 1 | yes | 9679.2 | 67.03 x 60.99 x 7.5 |
| `spinner_cap.stl` | 1 | yes | 1753.2 | 30.0 x 29.99 x 9.5 |
| `clearance_plate.stl` | 5 | yes, per body | 2379.6 | 60.8 x 17.2 x 2.4 |

The plate has 5 bodies on purpose: the plate and four loose pins. Everything in this recipe is a simplified illustration. It is not the printed spinner, and none of it has been printed. `render_stills.py` uses Cycles on the CPU with 96 samples and no denoising. See [Visuals](visuals.md) for the pictures.

## 14. A bad mesh and the fixed one (tested)

Paste this to see the check fail and then pass.

```bash
python -m pip install numpy trimesh matplotlib manifold3d scipy
python code/mesh_check_demo.py
```

Two blocks that touch only along an edge give `watertight` FAIL, `is a solid volume` FAIL and `one body` FAIL. The same blocks with a 0.4 mm overlap and a boolean union pass all four checks. The script writes `mesh_check.png` with the real output on it. The related lesson is L211.

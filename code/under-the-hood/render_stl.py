"""Headless Blender: import an STL, place camera + light, render a PNG.

Run with:
  blender -b --factory-startup --python-exit-code 1 -P render_stl.py -- \\
    path/to/model.stl path/to/out.png
"""

import sys
from pathlib import Path

import bpy

# Args after "--" from the Blender CLI
argv = sys.argv
if "--" in argv:
    argv = argv[argv.index("--") + 1 :]
else:
    argv = []

if len(argv) < 2:
    stl_path = Path(__file__).resolve().parent / "outputs" / "box_with_hole.stl"
    png_path = Path(__file__).resolve().parent / "outputs" / "box_with_hole.png"
else:
    stl_path = Path(argv[0])
    png_path = Path(argv[1])

png_path.parent.mkdir(parents=True, exist_ok=True)

# Clean default scene
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

# Import mesh (Blender 4.0 uses wm.stl_import)
bpy.ops.wm.stl_import(filepath=str(stl_path))
obj = bpy.context.selected_objects[0]
obj.name = "part"

# Frame the object and set a three-quarter view
bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
bbox = [obj.matrix_world @ v.co for v in obj.data.vertices]
xs = [v.x for v in bbox]
ys = [v.y for v in bbox]
zs = [v.z for v in bbox]
cx, cy, cz = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (min(zs) + max(zs)) / 2
span = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs), 1.0)
dist = span * 2.4

cam_data = bpy.data.cameras.new("Camera")
# The default far clip is 1000 units. The camera sits about 3 spans away, so a part over about 300 mm was cut or lost.
cam_data.clip_start, cam_data.clip_end = dist / 1000, dist * 10
cam = bpy.data.objects.new("Camera", cam_data)
bpy.context.scene.collection.objects.link(cam)
bpy.context.scene.camera = cam
cam.location = (cx + dist * 0.7, cy - dist * 0.9, cz + dist * 0.6)
# Use track-to constraint for a stable look-at
track = cam.constraints.new(type="TRACK_TO")
track.target = obj
track.track_axis = "TRACK_NEGATIVE_Z"
track.up_axis = "UP_Y"

light_data = bpy.data.lights.new(name="Key", type="AREA")
light_data.energy = 5 * dist**2        # light falls off with distance squared, so a fixed power went dark on larger parts
light_data.size = span
light = bpy.data.objects.new(name="Key", object_data=light_data)
bpy.context.scene.collection.objects.link(light)
light.location = (cx + dist * 0.5, cy + dist * 0.4, cz + dist * 1.2)

# Simple material so the mesh reads clearly
mat = bpy.data.materials.new(name="PartMat")
mat.use_nodes = True
bsdf = mat.node_tree.nodes.get("Principled BSDF")
if bsdf:
    bsdf.inputs["Base Color"].default_value = (0.55, 0.62, 0.70, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.45
if obj.data.materials:
    obj.data.materials[0] = mat
else:
    obj.data.materials.append(mat)

scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 32
# Ubuntu's Blender package is often built without OpenImageDenoiser
scene.cycles.use_denoising = False
scene.render.resolution_x = 800
scene.render.resolution_y = 600
scene.render.filepath = str(png_path)
scene.render.image_settings.file_format = "PNG"

# Prefer CPU if no usable GPU in a headless VM
prefs = bpy.context.preferences.addons.get("cycles")
if prefs:
    cprefs = prefs.preferences
    try:
        cprefs.compute_device_type = "NONE"
    except Exception:
        pass
scene.cycles.device = "CPU"

bpy.ops.render.render(write_still=True)
print(f"wrote {png_path}")

"""Render the STL files from spinner_family.py as stills with headless Cycles on the CPU.
Run: python render_stills.py   (needs the bpy wheel; run spinner_family.py first)
Writes spinner_family.png and clearance_plate.png beside this script. Same camera, lights and
scale for every picture, and the script never edits the geometry (it only moves objects)."""
from math import radians
from pathlib import Path
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
BG = (0.045, 0.075, 0.115, 1)           # matches the dark site background
COLORS = {"coral": (0.86, 0.36, 0.22), "pale": (0.80, 0.78, 0.72)}


def mat(name, color, rough=0.45):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = rough
    return m


def load(path, material, move=(0, 0, 0), flip=False, split=None):
    bpy.ops.wm.stl_import(filepath=str(path))
    o = bpy.context.selected_objects[0]
    o.data.materials.append(material)
    if split:
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.separate(type='LOOSE'); bpy.ops.object.mode_set(mode='OBJECT')
        parts = sorted(bpy.context.selected_objects, key=lambda p: -len(p.data.vertices))
        for p in parts[1:]:
            p.data.materials.clear(); p.data.materials.append(split)
        o = parts[0]
    for poly in o.data.polygons:
        poly.use_smooth = False
    if flip:
        o.rotation_euler = (radians(180), 0, 0)
    o.location = Vector(move)
    return o


def render(out, items, cam_pos, target, size=(1200, 650), floor_z=0.0, floor=60):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 96
    sc.cycles.use_denoising = False
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.film_transparent = False
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = BG
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.6
    objs = [load(p, mat(c, COLORS[c]), *rest[:2], split=mat('pin', COLORS['coral']) if (len(rest) > 2 and rest[2]) else None) for p, c, *rest in items]
    bpy.ops.mesh.primitive_plane_add(size=floor * 8, location=(0, 0, floor_z))
    pl = bpy.context.active_object
    pl.data.materials.append(mat("floor", (0.07, 0.10, 0.15), 0.35))
    for loc, energy, sz in [((-60, -70, 90), 60000, 60), ((70, 20, 50), 25000, 60), ((0, 90, 70), 15000, 60)]:
        bpy.ops.object.light_add(type="AREA", location=loc)
        L = bpy.context.active_object
        L.data.energy, L.data.size = energy, sz
        L.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.object.camera_add(location=cam_pos)
    cam = bpy.context.active_object
    cam.data.lens = 50
    cam.rotation_euler = (Vector(target) - Vector(cam_pos)).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    sc.render.filepath = str(out)
    bpy.ops.render.render(write_still=True)
    print("wrote", out)


# exploded spinner: the cap is turned over and lifted above the hub so the peg points at the bearing seat
render(HERE / "spinner_family.png",
       [(HERE / "spinner_body.stl", "coral", (0, 0, 0)),
        (HERE / "spinner_cap.stl", "pale", (0, 0, 32), True)],
       cam_pos=(88, -108, 78), target=(0, 0, 12))
# clearance plate: pins sit in holes of four different gaps
render(HERE / "clearance_plate.png",
       [(HERE / "clearance_plate.stl", "pale", (0, 0, 0), False, True)],
       cam_pos=(34, -70, 52), target=(0, 0, 0), size=(1200, 530))

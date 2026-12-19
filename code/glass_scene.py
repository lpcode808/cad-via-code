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

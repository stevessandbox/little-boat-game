"""Render clay close-ups of an FBX rock and report mesh statistics.

blender --background --python diagnose_mesh.py -- <fbx> <out_prefix>
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Vector

fbx, out = sys.argv[sys.argv.index("--") + 1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=fbx)
ob = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
me = ob.data
bm = bmesh.new()
bm.from_mesh(me)
bm.transform(ob.matrix_world)
nonman = sum(1 for e in bm.edges if not e.is_manifold)
lens = np.array([e.calc_length() for e in bm.edges])
angs = np.degrees([e.calc_face_angle(0) for e in bm.edges])
P = np.array([v.co[:] for v in bm.verts])
stats = (f"{Path(fbx).name}: tris={len(bm.faces)} nonmanifold={nonman} edge_med={np.median(lens):.3f} "
         f"edge_p95={np.percentile(lens, 95):.3f} dihedral_med={np.median(angs):.1f} "
         f"dihedral_p90={np.percentile(angs, 90):.1f} over60={(angs > 60).mean() * 100:.2f}%")
print("DIAG", stats)
Path(out + ".txt").write_text(stats + "\n")
bm.free()

mat = bpy.data.materials.new("Clay")
mat.use_nodes = True
b = mat.node_tree.nodes["Principled BSDF"]
b.inputs["Base Color"].default_value = (0.35, 0.35, 0.35, 1)
b.inputs["Roughness"].default_value = 0.8
me.materials.clear()
me.materials.append(mat)
sc = bpy.context.scene
lo, hi = P.min(0), P.max(0)
c = (lo + hi) / 2
size = hi - lo
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy, sun.data.angle = 3.5, 0.03
sun.rotation_euler = Euler((1.0, 0.0, -0.9))
sc.collection.objects.link(sun)
w = bpy.data.worlds.new("W")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.5, 0.6, 0.8, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.6
sc.world = w
sc.render.engine = "BLENDER_EEVEE_NEXT"
sc.eevee.taa_render_samples = 16
sc.render.resolution_x, sc.render.resolution_y = 1200, 800
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.clip_end = 1000
# Fixed framing supplied by the caller keeps before/after identical.
args = sys.argv[sys.argv.index("--") + 3:]
if args:
    t = Vector([float(a) for a in args[0].split(",")])
    dist = float(args[1])
else:
    t = Vector((c[0], c[1], max(c[2], 0) + size[2] * 0.1))
    dist = float(size[0]) * 0.75
for tag, k in (("close", 1.0), ("full", 2.6)):
    cam.location = t + Vector((0.25, -1, 0.2)).normalized() * dist * k
    cam.rotation_euler = (t - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = f"{out}_{tag}.png"
    bpy.ops.render.render(write_still=True)

"""Blender 4.5: export the fish meshes and render previews."""
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Vector

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fish_kit  # noqa: E402
from species11 import COLOURS, LOOKS, linear  # noqa: E402

SAVED = HERE.parents[2] / "Saved" / "IslandStyle" / "Prototype11"
OUT, PREVIEW = SAVED / "source", SAVED / "previews"


def make(name, V, T, N, C, UV, AUX):
    me = bpy.data.meshes.new(name)
    me.from_pydata(V.tolist(), [], T.tolist())
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    me.normals_split_custom_set_from_vertices(N.tolist())
    li = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", li)
    for n, uv in (("UVMap", UV), ("Anim", AUX)):
        # Unreal flips V on import.
        me.uv_layers.new(name=n).data.foreach_set("uv", (np.c_[uv[:, 0], 1 - uv[:, 1]][li]).astype(np.float32).ravel())
    me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    paint(me, C)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def paint(me, C):
    me.color_attributes[0].data.foreach_set("color", np.c_[np.clip(C, 0, 1), np.ones(len(C))].astype(np.float32).ravel())
    me.update()


def shade(C, UV, look):
    back, body, belly, mark, f0, f1 = (np.array(linear(look["vectors"][k])) for k in COLOURS)
    v = UV[:, 1:]
    col = belly + (body - belly) * np.clip((v - 0.15) / 0.3, 0, 1)
    col = col + (back - col) * np.clip((v - 0.6) / 0.3, 0, 1)
    fc = f0 + (f1 - f0) * np.clip((v - 0.5) / 0.5, 0, 1)
    col = np.where(C[:, :1] > 0.1, fc, col)
    e = np.where(C[:, 1:2] > 0.68, 0.01, 0.9) * np.ones(3)
    return np.where(C[:, 1:2] > 0.2, e, col)


for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
sc = bpy.context.scene
mat = bpy.data.materials.new("P")
mat.use_nodes = True
attr = mat.node_tree.nodes.new("ShaderNodeVertexColor")
attr.layer_name = "Col"
bsdf = mat.node_tree.nodes["Principled BSDF"]
bsdf.inputs["Roughness"].default_value = 0.5
mat.node_tree.links.new(attr.outputs[0], bsdf.inputs["Base Color"])
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
sc.collection.objects.link(cam)
cam.data.type = "ORTHO"
cam.data.ortho_scale = 1.6
sc.camera = cam
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy = 3.0
sun.rotation_euler = Euler((0.6, 0, -0.4))
sc.collection.objects.link(sun)
w = bpy.data.worlds.new("W")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.4, 0.5, 0.6, 1)
sc.world = w
sc.render.engine = "BLENDER_EEVEE_NEXT"
sc.view_settings.view_transform = "Standard"
sc.render.resolution_x = sc.render.resolution_y = 420

man = {}
for name, fn in fish_kit.KIT.items():
    V, T, N, C, UV, AUX = fn()
    ob = make("SM_Fish_" + name, V, T, N, C, UV, AUX)
    for o in sc.objects:
        o.select_set(o == ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(
        filepath=str(OUT / f"SM_Fish_{name}.fbx"), use_selection=True, object_types={"MESH"},
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
        mesh_smooth_type="OFF", use_tspace=False, bake_space_transform=True, add_leaf_bones=False,
        colors_type="LINEAR", prioritize_active_color=True)
    B = V[C[:, 0] == 0]
    man[name] = dict(tris=len(T), min=V.min(0).round(3).tolist(), max=V.max(0).round(3).tolist(),
                     half_height=round(float(np.abs(B[:, 2]).max()), 3), half_width=round(float(np.abs(B[:, 1]).max()), 3))
    print("FISH", name, man[name], flush=True)
    paint(ob.data, shade(C, UV, next(v for k, v in LOOKS.items() if k.startswith(name))))
    ob.data.materials.append(mat)
    for tag, d in (("side", (0.25, -1, 0.15)), ("top", (0.3, -0.5, 1))):
        cam.location = Vector(d).normalized() * 5
        cam.rotation_euler = (-cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = str(PREVIEW / f"{name}_{tag}.png")
        bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(ob)
(OUT / "manifest.json").write_text(json.dumps(man, indent=1))
print("EXPORT DONE")

"""Blender 4.5: export the Direction C beach crab mesh and a preview."""
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Vector

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import crab_kit15  # noqa: E402

SAVED = HERE.parents[2] / "Saved" / "IslandStyle" / "Prototype15"
OUT, PREVIEW = SAVED / "source", SAVED / "previews"
OUT.mkdir(parents=True, exist_ok=True)
PREVIEW.mkdir(parents=True, exist_ok=True)


def make(name, V, T, N, C, UV):
    me = bpy.data.meshes.new(name)
    me.from_pydata(V.tolist(), [], T.tolist())
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    me.normals_split_custom_set_from_vertices(N.tolist())
    li = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", li)
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", (np.c_[UV[:, 0], 1 - UV[:, 1]][li]).astype(np.float32).ravel())
    me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    me.color_attributes[0].data.foreach_set("color", np.c_[np.clip(C, 0, 1), np.ones(len(C))].astype(np.float32).ravel())
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
sc = bpy.context.scene
mat = bpy.data.materials.new("P")
mat.use_nodes = True
attr = mat.node_tree.nodes.new("ShaderNodeVertexColor")
attr.layer_name = "Col"
bsdf = mat.node_tree.nodes["Principled BSDF"]
bsdf.inputs["Base Color"].default_value = (0.86, 0.28, 0.12, 1)
bsdf.inputs["Roughness"].default_value = 0.46
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
sc.collection.objects.link(cam)
cam.data.type = "ORTHO"
cam.data.ortho_scale = 0.62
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
sc.render.resolution_x = sc.render.resolution_y = 520

man = {}
for name, fn in crab_kit15.KIT.items():
    V, T, N, C, UV = fn()
    ob = make("SM_Crab_" + name, V, T, N, C, UV)
    for o in sc.objects:
        o.select_set(o == ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(
        filepath=str(OUT / f"SM_Crab_{name}.fbx"), use_selection=True, object_types={"MESH"},
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
        mesh_smooth_type="OFF", use_tspace=False, bake_space_transform=True, add_leaf_bones=False,
        colors_type="LINEAR", prioritize_active_color=True)
    man[name] = dict(tris=len(T), min=V.min(0).round(3).tolist(), max=V.max(0).round(3).tolist())
    print("CRAB15", name, man[name], flush=True)
    ob.data.materials.append(mat)
    for tag, d in (("side", (0.25, -1, 0.35)), ("top", (0.2, -0.4, 1)), ("front", (1.0, -0.15, 0.28))):
        cam.location = Vector(d).normalized() * 1.5
        cam.rotation_euler = (-cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = str(PREVIEW / f"{name}_{tag}.png")
        bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(ob)
(OUT / "manifest.json").write_text(json.dumps(man, indent=1))
print("EXPORT DONE")

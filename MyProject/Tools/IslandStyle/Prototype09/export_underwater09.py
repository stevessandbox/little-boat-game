"""Blender 4.5: build the underwater kit, export FBX, record placement samples
and render a coloured preview of each asset."""
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Vector

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import underwater_kit as uk  # noqa: E402
from palettes09 import PALETTES, linear  # noqa: E402
from sculpt_assets import apply_mod, clear_scene, get_arrays, keep_main, mesh_object, set_colors, set_uv  # noqa: E402

SAVED = HERE.parents[2] / "Saved" / "IslandStyle" / "Prototype09"
OUT, PREVIEW = SAVED / "source", SAVED / "previews"
PREVIEW.mkdir(parents=True, exist_ok=True)
only = sys.argv[sys.argv.index("--") + 1].split(",") if "--" in sys.argv else None


def rgba(C):
    return np.hstack([np.clip(C, 0, 1), np.ones((len(C), 1))])


def finish_solid(name, V, T, C):
    ob = mesh_object(name, V, T)
    set_colors(ob.data, rgba(C))
    keep_main(ob)
    sm = ob.modifiers.new("Relax", "SMOOTH")
    sm.factor, sm.iterations = 0.5, 3
    apply_mod(ob, sm)
    budget = 24000 if "Grand" in name else 12000 if name in ("SM_Bed_Spires", "SM_Bed_Hoop") else 9000
    if len(ob.data.polygons) > budget:
        dec = ob.modifiers.new("Decimate", "DECIMATE")
        dec.ratio = budget / len(ob.data.polygons)
        dec.use_collapse_triangulate = True
        apply_mod(ob, dec)
    me = ob.data
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    me.update()
    V, N = get_arrays(me)
    T = np.empty(len(me.polygons) * 3, np.int32)
    me.polygons.foreach_get("vertices", T)
    C = np.empty(len(V) * 4, np.float32)
    me.color_attributes[0].data.foreach_get("color", C)
    bpy.data.objects.remove(ob)
    return V, T.reshape(-1, 3), np.tile([0.5, 0.0], (len(V), 1)), N, C.reshape(-1, 4)[:, :3]


def shade(C, pal):
    b, m, t, a = (np.array(linear(c)) for c in pal)
    g = C[:, :1]
    m = m + (a - m) * C[:, 2:] * 0.6
    col = b + (m - b) * np.clip(g / 0.5, 0, 1)
    col = col + (t - col) * np.clip((g - 0.6) / 0.4, 0, 1)
    return col * (0.45 + 0.55 * C[:, 1:2])


clear_scene()
sc = bpy.context.scene
mat = bpy.data.materials.new("P")
mat.use_nodes = True
attr = mat.node_tree.nodes.new("ShaderNodeVertexColor")
attr.layer_name = "Col"
bsdf = mat.node_tree.nodes["Principled BSDF"]
bsdf.inputs["Roughness"].default_value = 0.6
mat.node_tree.links.new(attr.outputs[0], bsdf.inputs["Base Color"])
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
sc.collection.objects.link(cam)
cam.data.type = "ORTHO"
sc.camera = cam
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy = 3.5
sun.rotation_euler = Euler((0.7, 0, -0.5))
sc.collection.objects.link(sun)
w = bpy.data.worlds.new("W")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.35, 0.42, 0.48, 1)
sc.world = w
sc.render.engine = "BLENDER_EEVEE_NEXT"
sc.view_settings.view_transform = "Standard"
sc.render.resolution_x = sc.render.resolution_y = 400

man = json.loads((OUT / "manifest.json").read_text()) if only else {}
samples = dict(np.load(OUT / "samples.npz")) if only else {}
rng = np.random.default_rng(0)
for name, (fn, fam, pal) in uk.KIT.items():
    if only and name not in only:
        continue
    V, T, UV, N, C = fn().arrays()
    T = T.copy()
    fnrm = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    flip = (fnrm * N[T].mean(1)).sum(1) < 0
    T[flip] = T[flip][:, ::-1]
    if len(T) > 6000 and fam != "Seaweed":
        V, T, UV, N, C = finish_solid(name, V, T, C)
    ob = mesh_object(name, V, T)
    set_uv(ob.data, np.clip(UV, 0, 1))
    set_colors(ob.data, rgba(C))
    ob.data.normals_split_custom_set_from_vertices(uk.nz(N).tolist())
    for o in sc.objects:
        o.select_set(o == ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(
        filepath=str(OUT / (name + ".fbx")), use_selection=True, object_types={"MESH"},
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
        mesh_smooth_type="OFF", use_tspace=False, bake_space_transform=True, add_leaf_bones=False,
        colors_type="LINEAR", prioritize_active_color=True)
    rad = np.hypot(V[:, 0], V[:, 1])
    foot = rad[V[:, 2] < 0.03]
    man[name] = dict(family=fam, palette=pal, tris=len(T), min=V.min(0).round(3).tolist(), max=V.max(0).round(3).tolist(),
                     radius=round(float(np.percentile(rad, 95)), 3), foot=round(float(np.percentile(foot, 90)) if len(foot) else 0.1, 3))
    samples[name] = V[rng.choice(len(V), min(len(V), 400), replace=False)].astype(np.float32)
    print("KIT", name, man[name], flush=True)
    ob.data.color_attributes[0].data.foreach_set("color", rgba(shade(C, PALETTES[fam][pal])).astype(np.float32).ravel())
    ob.data.materials.append(mat)
    ob.data.update()
    lo, hi = V.min(0), V.max(0)
    c = Vector(((lo + hi) / 2).tolist())
    ext = float(max(hi - lo))
    cam.location = c + Vector((0.3, -1, 0.45)).normalized() * ext * 4
    cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.ortho_scale = ext * 1.25
    sc.render.filepath = str(PREVIEW / (name + ".png"))
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(ob)
(OUT / "manifest.json").write_text(json.dumps(man, indent=1))
np.savez(OUT / "samples.npz", **samples)
print("EXPORT DONE")

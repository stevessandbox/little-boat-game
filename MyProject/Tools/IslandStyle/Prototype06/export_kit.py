"""Blender 4.5: export the ground kit to FBX, render a contact sheet and
sample the current rock meshes so placement can avoid their real surface.

blender --background --python export_kit.py -- [kit|rocks|all]
"""
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Vector

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "Prototype03")]
import ground_kit as gk  # noqa: E402
from sculpt_assets import clear_scene, mesh_object, set_colors, set_uv  # noqa: E402

ROOT = HERE.parents[2] / "Saved" / "IslandStyle"
SAVED = ROOT / "Prototype06"
OUT, PREVIEW = SAVED / "source", SAVED / "previews"


def make(name, k, C=None):
    V, T, UV, N, C0 = k.arrays()
    C = C0 if C is None else C
    fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    flip = (fn * N[T].mean(1)).sum(1) < 0
    T = T.copy()
    T[flip] = T[flip][:, ::-1]
    ob = mesh_object(name, V, T)
    set_uv(ob.data, np.clip(UV, 0, 1))
    set_colors(ob.data, np.hstack([np.clip(C, 0, 1), np.ones((len(C), 1))]))
    ob.data.normals_split_custom_set_from_vertices(gk.nz(N).tolist())
    return ob


def export(ob, name):
    for o in bpy.context.scene.objects:
        o.select_set(o == ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(
        filepath=str(OUT / (name + ".fbx")), use_selection=True, object_types={"MESH"},
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
        mesh_smooth_type="OFF", use_tspace=False, bake_space_transform=True, add_leaf_bones=False,
        colors_type="LINEAR", prioritize_active_color=True)


def kit():
    clear_scene()
    mat = bpy.data.materials.new("P")
    mat.use_nodes = True
    a = mat.node_tree.nodes.new("ShaderNodeVertexColor")
    a.layer_name = "Col"
    b = mat.node_tree.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.7
    mat.node_tree.links.new(a.outputs[0], b.inputs["Base Color"])
    man = {}
    for i, (name, (fn, fam)) in enumerate(gk.KIT.items()):
        k = fn()
        V, T, UV, N, C = k.arrays()
        ob = make(name, k)
        export(ob, name)
        bpy.data.objects.remove(ob)
        man[name] = dict(family=fam, tris=len(T), blades=k.blades, min=V.min(0).round(3).tolist(),
                         max=V.max(0).round(3).tolist(), radius=round(float(np.percentile(np.hypot(V[:, 0], V[:, 1]), 95)), 3))
        if fam == "Grass":
            g = gk.lin((0.16, 0.28, 0.08)) * (1 - C[:, 1:2]) + gk.lin((0.40, 0.54, 0.18)) * C[:, 1:2]
            g = g * (0.8 + 0.4 * C[:, :1])
            C = g * (1 - C[:, 2:]) + gk.lin((0.6, 0.52, 0.28)) * C[:, 2:]
        ob = make(name, k, C)
        ob.data.materials.append(mat)
        ext = max(np.ptp(V, 0))
        s = 1.5 / ext
        ob.scale = (s, s, s)
        c = (V.min(0) + V.max(0)) / 2
        ob.location = ((i % 8) * 1.8 - c[0] * s, -(i // 8) * 2.6 - c[1] * s, 0)
    (OUT / "manifest.json").write_text(json.dumps(man, indent=1))
    sc = bpy.context.scene
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(cam)
    c = Vector((6.3, -2.6, 0.4))
    cam.location = c + Vector((0, -14, 12))
    cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.type, cam.data.ortho_scale = "ORTHO", 14.6
    sc.camera = cam
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 4
    sun.rotation_euler = Euler((0.8, 0, -0.6))
    sc.collection.objects.link(sun)
    w = bpy.data.worlds.new("W")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.3, 0.25, 0.2, 1)
    sc.world = w
    sc.render.engine = "BLENDER_EEVEE_NEXT"
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x, sc.render.resolution_y = 1800, 900
    sc.render.filepath = str(PREVIEW / "kit.png")
    bpy.ops.render.render(write_still=True)


def rocks():
    """Sample points on the rock surfaces used by Prototype 05."""
    files = {f.stem: f for f in (ROOT / "Prototype04" / "source").glob("SM_*.fbx")}
    files.update({f.stem: f for f in (ROOT / "Prototype05" / "source").glob("SM_*.fbx")})
    out = {}
    rng = np.random.default_rng(0)
    for name, f in files.items():
        if "Submerged" in name:
            continue
        clear_scene()
        bpy.ops.import_scene.fbx(filepath=str(f))
        ob = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
        me = ob.data
        me.calc_loop_triangles()
        V = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", V)
        M = np.array(ob.matrix_world)
        V = V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        T = np.empty(len(me.loop_triangles) * 3, np.int32)
        me.loop_triangles.foreach_get("vertices", T)
        A = V[T.reshape(-1, 3)]
        area = np.linalg.norm(np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]), axis=1) / 2
        n = int(min(3e6, area.sum() * 60))
        idx = rng.choice(len(A), n, p=area / area.sum())
        r1, r2 = np.sqrt(rng.random(n))[:, None], rng.random(n)[:, None]
        A = A[idx]
        P = A[:, 0] * (1 - r1) + A[:, 1] * r1 * (1 - r2) + A[:, 2] * r1 * r2
        out[name] = P.astype(np.float32)
        print(name, V.min(0).round(1), V.max(0).round(1), n, flush=True)
    np.savez(SAVED / "rock_points.npz", **out)


mode = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "all"
if mode in ("kit", "all"):
    kit()
if mode in ("rocks", "all"):
    rocks()
print("EXPORT DONE")

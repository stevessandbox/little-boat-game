"""Blender 4.5 asset finishing and export for Prototype 03.

blender --background --python sculpt_assets.py -- [rocks|veg|SM_Name,SM_Name]
"""
import json
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rock_carve as rc  # noqa: E402
from rock_formations import ROCKS  # noqa: E402

SAVED = Path(r"d:\GitHubRepos\little-boat-game\MyProject\Saved\IslandStyle\Prototype03")
OUT = SAVED / "source"
PREVIEW = SAVED / "previews"
OUT.mkdir(parents=True, exist_ok=True)
PREVIEW.mkdir(parents=True, exist_ok=True)


def clear_scene():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights, bpy.data.worlds):
        for item in list(block):
            block.remove(item)


def mesh_object(name, verts, faces):
    verts = np.asarray(verts, np.float32)
    faces = np.asarray(faces, np.int32)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(verts))
    me.vertices.foreach_set("co", verts.ravel())
    k = faces.shape[1]
    me.loops.add(faces.size)
    me.loops.foreach_set("vertex_index", faces.ravel())
    me.polygons.add(len(faces))
    me.polygons.foreach_set("loop_start", np.arange(len(faces), dtype=np.int32) * k)
    me.update(calc_edges=True)
    me.polygons.foreach_set("use_smooth", np.ones(len(faces), bool))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    return ob


def apply_mod(ob, mod):
    bpy.context.view_layer.objects.active = ob
    with bpy.context.temp_override(object=ob, active_object=ob):
        bpy.ops.object.modifier_apply(modifier=mod.name)


def set_colors(me, rgba):
    attr = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    attr.data.foreach_set("color", np.asarray(rgba, np.float32).ravel())
    me.color_attributes.active_color = attr
    me.color_attributes.render_color_index = 0


def set_uv(me, uv_per_vert):
    layer = me.uv_layers.new(name="UVMap")
    li = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", li)
    layer.data.foreach_set("uv", np.asarray(uv_per_vert, np.float32)[li].ravel())


def get_arrays(me):
    P = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", P)
    N = np.empty(len(me.vertices) * 3, np.float32)
    me.vertex_normals.foreach_get("vector", N)
    return P.reshape(-1, 3).astype(float), N.reshape(-1, 3).astype(float)


def keep_main(ob):
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    seen = set()
    groups = []
    for v in bm.verts:
        if v in seen:
            continue
        stack, g = [v], []
        seen.add(v)
        while stack:
            c = stack.pop()
            g.append(c)
            for e in c.link_edges:
                o = e.other_vert(c)
                if o not in seen:
                    seen.add(o)
                    stack.append(o)
        groups.append(g)
    groups.sort(key=len, reverse=True)
    drop = [v for g in groups[1:] for v in g]
    if drop:
        bmesh.ops.delete(bm, geom=drop, context="VERTS")
        bm.to_mesh(ob.data)
    bm.free()


def build_rock(name):
    maker, target, ao_scale, moss = ROCKS[name]
    t0 = time.time()
    form = maker().evaluate()
    verts, quads = rc.surface_nets(form.D, form.lo, form.voxel)
    print(f"{name}: grid {form.D.shape} quads {len(quads)} in {time.time() - t0:.1f}s", flush=True)
    ob = mesh_object(name, verts, quads)
    if name != "SM_Pebbles":
        keep_main(ob)
    sm = ob.modifiers.new("Relax", "SMOOTH")
    sm.factor, sm.iterations = 0.5, 1
    apply_mod(ob, sm)
    tris = len(ob.data.polygons) * 2
    if tris > target:
        dec = ob.modifiers.new("Decimate", "DECIMATE")
        dec.ratio = target / tris
        dec.use_collapse_triangulate = True
        apply_mod(ob, dec)
    tri = ob.modifiers.new("Tri", "TRIANGULATE")
    apply_mod(ob, tri)
    me = ob.data
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    me.update()
    P, N = get_arrays(me)
    occ, wear, tone = rc.bake_masks(form, P, N, ao_scale)
    # R occlusion, G edge wear, B moss cover. Tone is folded into occlusion lightly.
    f = 1.0 / (form.cell * 1.6)
    patch = form.noise[2]((P[:, 0] * f).astype(np.float32), (P[:, 1] * f).astype(np.float32),
                          (P[:, 2] * f).astype(np.float32))
    top = P[:, 2].max()
    height_gate = rc.smoothstep(top * 0.12, top * 0.3, P[:, 2])
    cover = rc.smoothstep(0.55, 0.8, N[:, 2] + 0.25 * patch) * rc.smoothstep(-0.5, -0.1, patch + (moss - 1) * 1.5)
    cover = np.clip(cover * height_gate * min(1.0, moss * 1.2), 0, 1) if moss > 0 else np.zeros(len(P))
    ao = np.clip(0.15 + 0.95 * occ, 0, 1)
    set_colors(me, np.stack([ao, wear, cover, np.ones_like(ao)], 1))
    # UV carries the per-mass tone; the basalt material is world-projected.
    set_uv(me, np.stack([tone, np.clip(P[:, 2] / max(top, 0.1), 0, 1)], 1))
    anchors = []
    if moss > 0:
        cand = np.where((cover > 0.7) & (N[:, 2] > 0.85) & (occ > 0.6))[0]
        rng = np.random.default_rng(form.seed)
        rng.shuffle(cand)
        for i in cand:
            p = P[i]
            if all(np.linalg.norm(p[:2] - np.array(a[:2])) > 5.5 * ao_scale / 1.6 for a in anchors):
                anchors.append([round(float(c), 2) for c in p])
            if len(anchors) >= 6:
                break
    info = dict(min=P.min(0).round(2).tolist(), max=P.max(0).round(2).tolist(),
                tris=len(me.polygons), anchors=anchors)
    # Coarse top-down height grid so the layout can keep plants out of rock.
    D = form.D < 0
    step = max(1, int(round(1.0 / form.voxel)))
    nx, ny, nz = D.shape
    gx, gy = nx // step, ny // step
    topz = np.where(D.any(2), nz - 1 - np.argmax(D[:, :, ::-1], 2), -1)
    topz = topz[:gx * step, :gy * step].reshape(gx, step, gy, step).max((1, 3))
    grid = np.where(topz >= 0, form.lo[2] + topz * form.voxel, -99.0)
    info["grid"] = dict(origin=[float(form.lo[0]), float(form.lo[1])], cell=step * form.voxel,
                        z=np.round(grid, 1).tolist())
    return ob, info


def export_fbx(ob, name):
    for o in bpy.context.scene.objects:
        o.select_set(o == ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(
        filepath=str(OUT / (name + ".fbx")), use_selection=True, object_types={"MESH"},
        apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
        mesh_smooth_type="OFF", use_tspace=False, bake_space_transform=True, add_leaf_bones=False,
        colors_type="LINEAR", prioritize_active_color=True)


def rock_preview_material():
    mat = bpy.data.materials.new("RockPreview")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.8
    attr = nt.nodes.new("ShaderNodeVertexColor")
    attr.layer_name = "Col"
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(attr.outputs[0], sep.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.012, 0.011, 0.014, 1)
    ramp.color_ramp.elements[1].color = (0.11, 0.095, 0.09, 1)
    nt.links.new(sep.outputs[0], ramp.inputs[0])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    nt.links.new(sep.outputs[2], mix.inputs[0])
    nt.links.new(ramp.outputs[0], mix.inputs[6])
    mix.inputs[7].default_value = (0.12, 0.25, 0.03, 1)
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    return mat


def preview(ob, name, mat, view=(0.55, -1.0, 0.45)):
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    P, _ = get_arrays(ob.data)
    lo, hi = P.min(0), P.max(0)
    c = Vector(((lo + hi) / 2).tolist())
    r = float(np.linalg.norm(hi - lo)) / 2
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    bpy.context.scene.collection.objects.link(cam)
    cam.location = c + Vector(view).normalized() * r * 3.3
    cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 50
    cam.data.clip_end = 1000
    sc = bpy.context.scene
    sc.camera = cam
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy, sun.data.color, sun.data.angle = 4.0, (1.0, 0.9, 0.75), 0.05
    sun.rotation_euler = Euler((0.8, 0.0, -0.6))
    sc.collection.objects.link(sun)
    w = bpy.data.worlds.new("W")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.45, 0.6, 0.85, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.8
    sc.world = w
    sc.render.engine = "BLENDER_EEVEE_NEXT"
    sc.eevee.taa_render_samples = 16
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x, sc.render.resolution_y = 960, 640
    sc.render.filepath = str(PREVIEW / (name + ".png"))
    bpy.ops.render.render(write_still=True)


def build_veg(name):
    from foliage_build import VEG
    V, T, UV, N, C = VEG[name]().arrays()
    # Keep winding consistent with the shading normal.
    fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    flip = (fn * N[T].mean(1)).sum(1) < 0
    T = T.copy()
    T[flip] = T[flip][:, ::-1]
    ob = mesh_object(name, V, T)
    me = ob.data
    set_uv(me, UV)
    set_colors(me, np.hstack([np.clip(C, 0, 1), np.ones((len(C), 1))]))
    N = N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-9)
    me.normals_split_custom_set_from_vertices(N.tolist())
    return ob, dict(min=V.min(0).round(2).tolist(), max=V.max(0).round(2).tolist(), tris=len(T))


def veg_preview_material():
    mat = bpy.data.materials.new("VegPreview")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.7
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(OUT / "T_Foliage_Atlas.png"), check_existing=True)
    attr = nt.nodes.new("ShaderNodeVertexColor")
    attr.layer_name = "Col"
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
    mix.inputs[0].default_value = 1.0
    nt.links.new(tex.outputs[0], mix.inputs[6])
    nt.links.new(attr.outputs[0], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    gt = nt.nodes.new("ShaderNodeMath")
    gt.operation = "GREATER_THAN"
    gt.inputs[1].default_value = 0.4
    nt.links.new(tex.outputs[1], gt.inputs[0])
    nt.links.new(gt.outputs[0], bsdf.inputs["Alpha"])
    return mat


def main():
    only = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "all"
    wanted = set(only.split(","))
    manifest_path = OUT / "manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    for name in ROCKS:
        if only in ("all", "rocks") or name in wanted:
            clear_scene()
            ob, info = build_rock(name)
            export_fbx(ob, name)
            preview(ob, name, rock_preview_material())
            manifest[name] = info
            manifest_path.write_text(json.dumps(manifest, indent=1))
            print("built", name, info["tris"], info["min"], info["max"], flush=True)
    from foliage_build import VEG
    veg_path = OUT / "manifest_veg.json"
    veg = json.loads(veg_path.read_text()) if veg_path.exists() else {}
    for name in VEG:
        if only in ("all", "veg") or name in wanted:
            clear_scene()
            ob, info = build_veg(name)
            export_fbx(ob, name)
            preview(ob, name, veg_preview_material(), (0.5, -1.0, 0.35))
            veg[name] = info
            veg_path.write_text(json.dumps(veg, indent=1))
            print("built", name, info["tris"], info["min"], info["max"], flush=True)
    print("SCULPT DONE")


if __name__ == "__main__":
    main()

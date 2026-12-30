"""Blender 4.5: relax and decimate the fused wood, merge it with the untouched
branches and canopy, export FBX and render clay previews of the wood."""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "Prototype03"))
import sculpt_assets as sa  # noqa: E402

SAVED = HERE.parents[2] / "Saved" / "IslandStyle" / "Prototype08"
sa.OUT = SAVED / "source"
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
man_path = sa.OUT / "manifest.json"
man = json.loads(man_path.read_text()) if man_path.exists() and not args else {a: dict(budget=12000) for a in args}


def preview(ob, name, views):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "STUDIO"
    sc.display.shading.color_type = "SINGLE"
    sc.display.shading.single_color = (0.6, 0.45, 0.33)
    sc.display.shading.show_cavity = True
    sc.display.shading.cavity_type = "BOTH"
    sc.render.resolution_x, sc.render.resolution_y = 800, 500
    P, _ = sa.get_arrays(ob.data)
    lo, hi = P.min(0), P.max(0)
    c = Vector(((lo + hi) / 2).tolist())
    c.z = lo[2] + (hi[2] - lo[2]) * 0.3
    r = max(hi[0] - lo[0], hi[1] - lo[1]) * 0.95
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    for i, (az, el) in enumerate(views):
        a, e = math.radians(az), math.radians(el)
        cam.location = c + Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))) * r * 1.3
        cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = str(SAVED / "previews" / f"{name}_{i}.png")
        bpy.ops.render.render(write_still=True)


for name, info in man.items():
    d = np.load(sa.OUT / (name + ".npz"))
    sa.clear_scene()
    ob = sa.mesh_object(name, d["V"], d["Q"])
    sa.set_colors(ob.data, np.hstack([d["C"], np.ones((len(d["C"]), 1))]))
    sa.keep_main(ob)
    sm = ob.modifiers.new("Relax", "SMOOTH")
    sm.factor, sm.iterations = 0.5, 4
    sa.apply_mod(ob, sm)
    tris = len(ob.data.polygons) * 2
    if tris > info["budget"]:
        dec = ob.modifiers.new("Decimate", "DECIMATE")
        dec.ratio = info["budget"] / tris
        dec.use_collapse_triangulate = True
        sa.apply_mod(ob, dec)
    sa.apply_mod(ob, ob.modifiers.new("Tri", "TRIANGULATE"))
    me = ob.data
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    me.update()
    V, N = sa.get_arrays(me)
    T = np.empty(len(me.polygons) * 3, np.int32)
    me.polygons.foreach_get("vertices", T)
    T = T.reshape(-1, 3)
    C = np.empty(len(V) * 4, np.float32)
    me.color_attributes[0].data.foreach_get("color", C)
    C = C.reshape(-1, 4)[:, :3]
    preview(ob, name, [(30, 22), (150, 22), (270, 22), (60, -40)] if name.endswith("_Rooted") else [(-60, 25)])
    info["wood_tris"] = len(T)
    rT = d["rT"].copy()
    if len(rT):
        rV, rN = d["rV"], d["rN"]
        fn = np.cross(rV[rT[:, 1]] - rV[rT[:, 0]], rV[rT[:, 2]] - rV[rT[:, 0]])
        flip = (fn * rN[rT].mean(1)).sum(1) < 0
        rT[flip] = rT[flip][:, ::-1]
    UV = np.vstack([np.tile(d["uv"], (len(V), 1)), d["rUV"]])
    T = np.vstack([T, rT + len(V)])
    V, N, C = np.vstack([V, d["rV"]]), np.vstack([N, d["rN"]]), np.vstack([C, d["rC"]])
    sa.clear_scene()
    ob = sa.mesh_object(name, V, T)
    sa.set_uv(ob.data, UV)
    sa.set_colors(ob.data, np.hstack([np.clip(C, 0, 1), np.ones((len(C), 1))]))
    N = N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-9)
    ob.data.normals_split_custom_set_from_vertices(N.tolist())
    sa.export_fbx(ob, name)
    info.update(min=V.min(0).round(3).tolist(), max=V.max(0).round(3).tolist(), tris=len(T))
    print("EXPORTED", name, info, flush=True)
if not args:
    man_path.write_text(json.dumps(man, indent=1))
print("EXPORT DONE")

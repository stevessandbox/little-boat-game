"""Blender 4.5 finishing and export for the polished rocks.

blender --background --python polish_rocks.py -- [all|SM_Name,SM_Name]
"""
import json
import math
import sys
import time
from pathlib import Path

import bmesh
import bpy
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rock_polish as rp  # noqa: E402
import sculpt_assets as base  # noqa: E402  (Prototype 03 helpers, read only)

OLD = base.OUT
SAVED = base.SAVED.parent / "Prototype04"
OUT = SAVED / "source"
base.OUT = OUT
OLD_INFO = json.loads((OLD / "manifest.json").read_text())


def smooth_attr(me, A, iters):
    E = np.empty(len(me.edges) * 2, np.int32)
    me.edges.foreach_get("vertices", E)
    a, b = E.reshape(-1, 2).T
    n = len(me.vertices)
    cnt = np.bincount(a, minlength=n) + np.bincount(b, minlength=n) + 1e-9
    for _ in range(iters):
        s = np.bincount(a, A[b], n) + np.bincount(b, A[a], n)
        A = 0.5 * A + 0.5 * s / cnt
    return A


def build(name):
    maker, target, ao_scale, moss = rp.ROCKS[name]
    t0 = time.time()
    form = maker()
    pol = rp.Polish(form, name)
    if pol.big:
        form.voxel = 0.13
    pol.build()
    verts, quads = rp.rc.surface_nets(form.D, form.lo, form.voxel)
    print(f"{name}: grid {form.D.shape} quads {len(quads)} in {time.time() - t0:.1f}s", flush=True)
    ob = base.mesh_object(name, verts, quads)
    base.keep_main(ob)
    sm = ob.modifiers.new("Relax", "SMOOTH")
    sm.factor, sm.iterations = 0.5, 2
    base.apply_mod(ob, sm)
    budget = target * (3.5 if pol.big else 3.0)
    tris = len(ob.data.polygons) * 2
    if tris > budget:
        dec = ob.modifiers.new("Decimate", "DECIMATE")
        dec.ratio = budget / tris
        dec.use_collapse_triangulate = True
        base.apply_mod(ob, dec)
    base.apply_mod(ob, ob.modifiers.new("Tri", "TRIANGULATE"))
    me = ob.data
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    me.update()
    P, N = base.get_arrays(me)
    occ, wear, cav, cover, tone, old_cov = rp.bake(pol, P, N, ao_scale, moss)
    cover = smooth_attr(me, cover, 6)
    wear = smooth_attr(me, wear, 1)
    tone = smooth_attr(me, tone, 4)
    ao = np.clip(0.15 + 0.95 * occ, 0, 1)
    base.set_colors(me, np.stack([ao, wear, cover, np.ones_like(ao)], 1))
    # UV0 carries per-mass tone and cavity depth; the material is world-projected.
    base.set_uv(me, np.stack([tone, cav], 1))
    # Split normals on hard creases and weight them by face area.
    me.set_sharp_from_angle(angle=math.radians(55))
    wn = ob.modifiers.new("Weighted", "WEIGHTED_NORMAL")
    wn.mode, wn.weight, wn.keep_sharp = "FACE_AREA", 60, True
    base.apply_mod(ob, wn)
    info = dict(min=P.min(0).round(2).tolist(), max=P.max(0).round(2).tolist(), tris=len(me.polygons),
                moss=round(float((cover > 0.5).mean()), 3), cavity=round(float((cav > 0.4).mean()), 3), moss_before=round(old_cov, 3),
                plants=len(pol.plants),
                fractures=[dict(c=np.round(fr["c"], 2).tolist(), n=np.round(fr["n"], 3).tolist(),
                                L=round(fr["L"], 2), W=round(fr["W"], 2), D=round(fr["D"], 2)) for fr in pol.fractures])
    return ob, info


def main():
    only = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "all"
    for name in rp.ROCKS:
        if name == "SM_Pebbles" or (only != "all" and name not in only.split(",")):
            continue
        base.clear_scene()
        ob, info = build(name)
        base.export_fbx(ob, name)
        (OUT / (name + ".json")).write_text(json.dumps(info))
        print("built", name, {k: v for k, v in info.items() if k != "fractures"}, "old", OLD_INFO[name]["min"], OLD_INFO[name]["max"], flush=True)


main()

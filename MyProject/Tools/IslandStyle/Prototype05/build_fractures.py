"""Blender 4.5 finishing and export for the Prototype 05 formations.

blender --background --python build_fractures.py -- [all|SM_Name,SM_Name]
"""
import json
import math
import sys
import time
from pathlib import Path

import bpy
from mathutils.kdtree import KDTree
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rock_fracture as rf  # noqa: E402
import sculpt_assets as base  # noqa: E402

OUT = base.SAVED.parent / "Prototype05" / "source"
base.OUT = OUT


def edges(me):
    E = np.empty(len(me.edges) * 2, np.int32)
    me.edges.foreach_get("vertices", E)
    return E.reshape(-1, 2).T


def smooth_attr(me, A, iters):
    a, b = edges(me)
    n = len(me.vertices)
    cnt = np.bincount(a, minlength=n) + np.bincount(b, minlength=n) + 1e-9
    for _ in range(iters):
        s = np.bincount(a, A[b], n) + np.bincount(b, A[a], n)
        A = 0.5 * A + 0.5 * s / cnt
    return A


def subdivide(P, T, mark=None, g=None):
    """Split marked edges, or edges crossing g == 0, and keep the mesh closed."""
    E = np.stack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]], 1)
    key = np.minimum(E[..., 0], E[..., 1]).astype(np.int64) * len(P) + np.maximum(E[..., 0], E[..., 1])
    if g is None:
        sel = mark[E[..., 0]] & mark[E[..., 1]]
    else:
        g0, g1 = g[E[..., 0]], g[E[..., 1]]
        with np.errstate(invalid="ignore"):
            sel = (g0 * g1) < 0
    uniq, inv = np.unique(key[sel], return_inverse=True)
    M = -np.ones(sel.shape, np.int64)
    M[sel] = len(P) + inv
    a0, a1 = uniq // len(P), uniq % len(P)
    f = np.full(len(a0), 0.5) if g is None else np.clip(g[a0] / (g[a0] - g[a1]), 0.1, 0.9)
    P = np.concatenate([P, P[a0] + f[:, None] * (P[a1] - P[a0])])
    cnt = sel.sum(1)
    out = [T[cnt == 0]]
    t, m = T[cnt == 3], M[cnt == 3]
    out += [np.stack(q, 1) for q in ((t[:, 0], m[:, 0], m[:, 2]), (m[:, 0], t[:, 1], m[:, 1]),
                                     (m[:, 2], m[:, 1], t[:, 2]), (m[:, 0], m[:, 1], m[:, 2]))]

    def rot(k, first):
        t, m, s_ = T[cnt == k], M[cnt == k], sel[cnt == k]
        r = np.argmax(s_ if first else ~s_, 1)
        idx = (r[:, None] + np.arange(3)) % 3
        return np.take_along_axis(t, idx, 1).T, np.take_along_axis(m, idx, 1).T
    (a, b, c), (m0, _, _) = rot(1, True)
    out += [np.stack((a, m0, c), 1), np.stack((m0, b, c), 1)]
    (a, b, c), (_, m1, m2) = rot(2, False)
    out += [np.stack((m2, m1, c), 1), np.stack((a, b, m1), 1), np.stack((a, m1, m2), 1)]
    return P, np.concatenate(out)


def vnormals(P, T):
    fn = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    N = np.zeros_like(P)
    for k in range(3):
        for j in range(3):
            N[:, j] += np.bincount(T[:, k], fn[:, j], len(P))
    return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)


def old_moss(name, P):
    """Moss coverage of the Prototype 04 mesh at the nearest surface points."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(OUT.parent.parent / "Prototype04" / "source" / (name + ".fbx")),
                             colors_type="LINEAR")
    ob = next(o for o in bpy.data.objects if o not in before and o.type == "MESH")
    me = ob.data
    V, _ = base.get_arrays(me)
    M = np.array(ob.matrix_world)
    V = V @ M[:3, :3].T + M[:3, 3]
    attr = me.color_attributes[0]
    C = np.empty(len(attr.data) * 4, np.float32)
    attr.data.foreach_get("color", C)
    C = C.reshape(-1, 4)[:, 2].astype(float)
    if attr.domain == "CORNER":
        li = np.empty(len(me.loops), np.int32)
        me.loops.foreach_get("vertex_index", li)
        cv = np.zeros(len(V))
        cv[li] = C
        C = cv
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    kd = KDTree(len(V))
    for i, q in enumerate(V.tolist()):
        kd.insert(q, i)
    kd.balance()
    out, dist = np.zeros(len(P)), np.zeros(len(P))
    for i, q in enumerate(P.tolist()):
        hits = kd.find_n(q, 3)
        w = np.array([1 / (h[2] + 0.05) for h in hits])
        out[i] = sum(C[h[1]] * wi for h, wi in zip(hits, w)) / w.sum()
        dist[i] = hits[0][2]
    return out, dist


def build(name):
    maker, target, ao_scale, moss = rf.ROCKS[name]
    t0 = time.time()
    form = maker()
    pol = rf.Fractured(form, name)
    form.voxel = 0.13
    pol.build()
    verts, quads = rf.rc.surface_nets(form.D, form.lo, form.voxel)
    print(f"{name}: quads {len(quads)} in {time.time() - t0:.1f}s", flush=True)
    ob = base.mesh_object(name, verts, quads)
    base.keep_main(ob)
    sm = ob.modifiers.new("Relax", "SMOOTH")
    sm.factor, sm.iterations = 0.5, 2
    base.apply_mod(ob, sm)
    base.apply_mod(ob, ob.modifiers.new("Tri", "TRIANGULATE"))
    P, N = base.get_arrays(ob.data)
    T = np.empty(len(ob.data.polygons) * 3, np.int32)
    ob.data.polygons.foreach_get("vertices", T)
    T = T.reshape(-1, 3).astype(np.int64)
    # Extra resolution only along the fractures; decimation takes it back elsewhere.
    P, T = subdivide(P, T, pol.near(P))
    # Cut edges along the lips, facet breaks and floor so the creases stay straight.
    for fr in pol.fractures:
        for line in ((-1, 1, 0, -2, 2) if fr["kind"] != "secondary" else (-1, 1, 0)):
            P, T = subdivide(P, T, g=pol.contour(fr, P, line))
    N = vnormals(P, T)
    Q, recess = pol.apply(P)
    base.clear_scene()
    ob = base.mesh_object(name, Q, T)
    for key, kind, val in (("recess", "FLOAT", recess), ("move", "FLOAT_VECTOR", Q - P), ("n0", "FLOAT_VECTOR", N)):
        attr = ob.data.attributes.new(key, kind, "POINT")
        attr.data.foreach_set("value" if kind == "FLOAT" else "vector", val.astype(np.float32).ravel())
    budget = target * 3.5  # same ceiling as Prototype 04

    def decimate(goal, group=None):
        tris = len(ob.data.polygons)
        if tris <= goal:
            return
        dec = ob.modifiers.new("Decimate", "DECIMATE")
        dec.ratio = goal / tris
        dec.use_collapse_triangulate = True
        if group:
            dec.vertex_group, dec.vertex_group_factor = group, 1000.0
        base.apply_mod(ob, dec)

    # Take most of the reduction from untouched rock so fracture edges stay clean.
    keep = pol.near(P)
    kept = int(keep[T].any(1).sum())
    vg = ob.vertex_groups.new(name="free")
    vg.add(np.flatnonzero(~keep).tolist(), 1.0, "REPLACE")
    print(f"{name}: {len(T)} tris before decimation, {kept} along fractures", flush=True)
    decimate(max(budget, kept + 0.45 * (len(T) - kept)), "free")
    decimate(budget)
    ob.vertex_groups.clear()
    me = ob.data
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    me.update()
    def take(key, k):
        A = np.empty(len(me.vertices) * k, np.float32)
        me.attributes[key].data.foreach_get("value" if k == 1 else "vector", A)
        me.attributes.remove(me.attributes[key])
        return A.astype(float).reshape(-1, k) if k > 1 else A.astype(float)
    recess, move, N0 = take("recess", 1), take("move", 3), take("n0", 3)
    P, N = base.get_arrays(me)
    moved = np.linalg.norm(move, axis=1) > 1e-3
    N0 /= np.linalg.norm(N0, axis=1, keepdims=True) + 1e-9
    P0, Nb = P - move, np.where(moved[:, None], N0, N)
    occ, wear, cav, cover, tone = rf.bake(pol, P0, Nb, ao_scale, moss, recess)
    cover = smooth_attr(me, cover, 6)
    prev, dist = old_moss(name, P0)
    print(f"{name}: moss match {np.corrcoef(prev, cover)[0, 1]:.2f}, median gap {np.median(dist):.3f}", flush=True)
    if np.median(dist) > 0.3:
        raise RuntimeError("Prototype 04 mesh does not line up")
    cover = smooth_attr(me, prev, 1)
    wear = smooth_attr(me, wear, 1)
    tone = smooth_attr(me, tone, 4)
    ao = np.clip(0.15 + 0.95 * occ, 0, 1)
    base.set_colors(me, np.stack([ao, wear, cover, np.ones_like(ao)], 1))
    base.set_uv(me, np.stack([tone, cav], 1))

    me.set_sharp_from_angle(angle=math.radians(55))
    wn = ob.modifiers.new("Weighted", "WEIGHTED_NORMAL")
    wn.mode, wn.weight, wn.keep_sharp = "FACE_AREA", 60, True
    base.apply_mod(ob, wn)
    r2 = lambda a: np.round(a, 2).tolist()
    info = dict(min=r2(P.min(0)), max=r2(P.max(0)), tris=len(me.polygons),
                moss=round(float((cover > 0.5).mean()), 3), cavity=round(float((cav > 0.4).mean()), 3),
                fractures=[dict(kind=f["kind"], branch=f["branch"], c=r2(f["c"]), n=r2(f["n"]), mid=r2(f["P"][len(f["P"]) // 2]),
                                parent=r2(f["parent"]["c"]) if "parent" in f else None,
                                **{k: round(f[k], 2) for k in ("L", "wmin", "wmax", "dmin", "dmax")})
                           for f in pol.fractures],
                intact=[dict(c=r2(c), n=r2(n)) for c, n in pol.intact])
    return ob, info


only = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "all"
for name in rf.STYLE:
    if only != "all" and name not in only.split(","):
        continue
    base.clear_scene()
    ob, info = build(name)
    base.export_fbx(ob, name)
    (OUT / (name + ".json")).write_text(json.dumps(info))
    print("built", name, {k: v for k, v in info.items() if k not in ("fractures", "intact")}, flush=True)

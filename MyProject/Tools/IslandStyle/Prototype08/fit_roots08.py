"""Rebuild each ground-standing tree's trunk and roots as one continuous surface.

Branches and canopy are copied unchanged from the Prototype 03 builders.
Output: source/SM_*.npz, trees.json and root_spines.json.
"""
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common08 import OLD, SAVED, SRC, T, overlaps, rf, rotm, sites  # noqa: E402
import root_sculpt as rs  # noqa: E402

ROCK = np.load(OLD.parent / "Prototype06" / "layers.npz")["rock"]
COUNT = {"SM_TreeHero": 7, "SM_TreeTall": 6, "SM_TreeSpread": 6, "SM_TreeFlower": 5}
BUDGET = {"SM_TreeHero": 16000, "SM_TreeTall": 10000, "SM_TreeSpread": 10000, "SM_TreeFlower": 8000}
BARK_UV = rf.fb.cell_uv("bark", 0.5, 0.5)


def blocked(x, y):
    i = np.clip(((np.asarray(x) + 80) / 160 * 1024).astype(int), 0, 1023)
    j = np.clip(((np.asarray(y) + 80) / 160 * 1024).astype(int), 0, 1023)
    return (ROCK[j, i] > 0.5) | (T(x, y) < 0.4)


def normals(V, Q):
    n = np.cross(V[Q[:, 2]] - V[Q[:, 0]], V[Q[:, 3]] - V[Q[:, 1]])
    N = np.zeros_like(V)
    for k in range(4):
        np.add.at(N, Q[:, k], n)
    return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)


def shade(vol, V, Q, ground, tr, z0, z1):
    N = normals(V, Q)
    base = 0.8 + 0.18 * np.clip((V[:, 2] - z0) / (z1 - z0), 0, 1)
    ao = 0.72 + 0.28 * rs.occlusion(vol, V, N, tr)
    soil = 0.7 + 0.3 * np.clip((V[:, 2] - ground(V[:, 0], V[:, 1])) / 0.3, 0, 1)
    return np.repeat((base * ao * soil)[:, None], 3, 1)


def trunk(P, R, tr, low):
    """Resample the original trunk, soften its base flare and extend it into the soil."""
    u = np.linspace(0, len(P) - 1, 40)
    S = rf.fb.spline(P, 40)
    t = u / (len(P) - 1)
    # The roots now provide most of the flare.
    Rs = np.interp(u, np.arange(len(P)), R) / (1 + 0.8 * np.exp(-t * 6)) * (1 + 0.1 * np.exp(-t * 5))
    Rs = np.minimum(Rs, np.interp(u, np.arange(len(P)), R))
    ext = np.array([S[0] * [1, 1, 0] + [0, 0, min(low, S[0, 2]) - 1.0]])
    S, Rs, t = np.vstack([ext, S]), np.concatenate([Rs[:1], Rs]), np.concatenate([[0], t])
    # Keep the rounded end cap inside the original trunk top.
    Rs = Rs * (1 - 0.5 * rs.ss(0.93, 1.0, t))
    return S, Rs, 0.06 + 0.1 * np.exp(-t * 4)


def old_mains(spines, label):
    roots = [np.array(r["p"]) for r in spines if r["tree"] == label]
    return [P for i, P in enumerate(roots) if not any(np.linalg.norm(Q - P[0], axis=1).min() < 0.01 for Q in roots[:i])]


def bend(r):
    d = np.diff(r.P, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    return np.degrees(np.arccos(np.clip((d[1:] * d[:-1]).sum(1), -1, 1))).max()


def save(name, wood, rest, budget, man):
    V, Q, C = wood
    rV, rT, rUV, rN, rC = rest
    np.savez(SRC / (name + ".npz"), V=V, Q=Q, C=C, rV=rV, rT=rT, rUV=rUV, rN=rN, rC=rC, uv=BARK_UV)
    man[name] = dict(budget=budget)


EMPTY = (np.zeros((0, 3)), np.zeros((0, 3), int), np.zeros((0, 2)), np.zeros((0, 3)), np.zeros((0, 3)))


def main(only=None):
    spines = json.loads((OLD / "root_spines.json").read_text())
    man, edits, out, cache = {}, [], [], {}
    for idx, s in enumerate(sites()):
        if only and s["label"] not in only:
            continue
        t0 = time.time()
        if s["src"] not in cache:
            m, rec = rf.spines(s["src"])
            cache[s["src"]] = (m.arrays(), rec)
        (V, Tr, UV, N, C), rec = cache[s["src"]]
        pos, yaw, sc, tr = s["pos"], s["yaw"], s["s"], s["tr"]
        nr = rf.TREES[s["src"]][1]
        W = rf.to_world(rec[0][0], pos, yaw, sc)
        low = float(T.ring(*W[0, :2], tr * 2).min())
        S, Rs, fl = trunk(W, rec[0][1] * sc, tr, low)
        gc = float(T(*W[1, :2]))

        def axis(z):
            z = gc if z is None else z
            return np.array([np.interp(z, S[:, 2], S[:, k]) for k in (0, 1)])

        # Reuse the old root directions, where the grass is already cleared.
        old = old_mains(spines, s["label"])[:nr]
        c0 = axis(None)
        hd = np.array([math.atan2(*(P[len(P) // 2, :2] - c0)[::-1]) for P in old])
        order = np.argsort(np.mod(hd, math.tau))
        hd, old = np.mod(hd, math.tau)[order], [old[i] for i in order]
        new = rs.spread_headings(hd, COUNT[s["src"]], 0.65)
        v = float(np.clip(tr / 14, 0.04, 0.075))
        limb_z = W[8, 2]
        best = None
        for k in range(12):
            rng = np.random.default_rng(800 + idx + 100 * k)
            cand = rs.layout(T, axis, tr, len(new), rng, rmin=max(0.045, v * 1.05), blocked=blocked, headings=new,
                             top=gc + min(tr * 3.2, 0.8 * (limb_z - gc)))
            score = 10 * len(overlaps([(r.P, r.R) for r in cand], T, pos[:2], tr)) - 0.3 * len(cand) + max(map(bend, cand)) / 30
            if best is None or score < best[0]:
                best = (score, cand)
        roots = best[1]
        # Blend the base of each main limb into the trunk; the collar ends inside the limb.
        collars = [(rf.to_world(P[:4], pos, yaw, sc), R[:4] * sc * np.array([1.0, 0.95, 0.8, 0.5]))
                   for P, R, *_ in rec[1 + nr:] if R[0] * sc > tr * 0.6]
        wV, wQ, vol = rs.sculpt(S, Rs, roots, tr, v, T, 80 + idx, (fl, rng.uniform(0, 6)), collars)
        wC = shade(vol, wV, wQ, T, tr, gc, W[-1, 2])
        wV = (wV - pos) @ rotm(-yaw).T / sc
        keep = Tr[Tr[:, 0] >= rec[nr][3]]
        used = np.unique(keep)
        remap = np.full(len(V), -1)
        remap[used] = np.arange(len(used))
        name = f"SM_{s['label']}_Rooted"
        save(name, (wV, wQ, wC), (V[used], remap[keep], UV[used], N[used], C[used]), BUDGET[s["src"]], man)
        tip = max(r.P[-1, 2] + r.R[-1] - T(*r.P[-1, :2]) for r in roots)
        under = max((r.P[:, 2] - r.web - r.R - T(r.P[:, 0], r.P[:, 1])).max() for r in roots)
        kink = max(map(bend, roots))
        a = np.sort(new)
        gap = np.degrees(np.diff(np.append(a, a[0] + math.tau))).min()
        e = dict(label=s["label"], old=s["old"], mesh=name, main=len(new), branches=len(roots) - len(new),
                 families=[r.family for r in roots[:len(new)]], overlaps=len(overlaps([(r.P, r.R) for r in roots], T, pos[:2], tr)),
                 max_bend_deg=round(float(kink)), min_spacing_deg=round(float(gap)), tip=round(float(tip), 3), underside=round(float(under), 3))
        edits.append(e)
        out += [dict(tree=s["label"], family=r.family, parent=r.parent, p=r.P.round(3).tolist(), r=r.R.round(3).tolist()) for r in roots]
        print(e, f"grid {vol.shape} quads {len(wQ)} {time.time() - t0:.0f}s", flush=True)
    if only:
        return
    # Standalone flat-ground pieces for a 0.8 m trunk.
    flat = lambda x, y: np.zeros(np.shape(x))
    tr, v = 0.8, 0.05
    for i, (fam, f) in enumerate(rs.FAMILIES.items()):
        rng = np.random.default_rng(60 + i)
        L = tr * (f["length"] + 0.8) + 0.5
        r = rs.grow(flat, (0, 0), 0.0, L, tr * f["radius"], rng, fam, tr * f["rise"], 0.055)
        roots = [r]
        for at, ang, rel in f["forks"]:
            k = int(at * (len(r.P) - 1))
            d = r.P[k + 1] - r.P[k]
            c = rs.grow(flat, r.P[k], math.atan2(d[1], d[0]), max(L * rel, 1.0), r.R[k] * 0.8, rng, fam, r.P[k, 2], 0.055, turn=ang, child=True)
            c.parent = 0
            roots.append(c)
        # A short stub buried inside the host trunk anchors the root.
        stub = np.array([[-0.3, 0, -0.6], [-0.3, 0, tr * f["rise"] + 0.3]])
        wV, wQ, vol = rs.sculpt(stub, [0.45, 0.25], roots, tr, v, flat, 60 + i)
        save("SM_Root08_" + fam, (wV, wQ, shade(vol, wV, wQ, flat, tr, 0, 5)), EMPTY, 2500, man)
    for i in range(3):
        rng = np.random.default_rng(70 + i)
        roots = rs.layout(flat, lambda z: np.zeros(2), tr, 6, rng, 0.055)
        z = np.array([-1, 0, 1.2, 2.2, 2.8])
        wV, wQ, vol = rs.sculpt(np.column_stack([z * 0, z * 0, z]), [1.0, 1.0, 0.85, 0.72, 0.5], roots, tr, v, flat, 70 + i,
                                (np.array([.15, .15, .1, .05, 0]), i * 2.0))
        save(f"SM_RootBase08_{'ABC'[i]}", (wV, wQ, shade(vol, wV, wQ, flat, tr, 0, 5)), EMPTY, 8000, man)
    # The same bark as the shared atlas, as a standalone tileable texture.
    atlas = Image.open(OLD.parent / "Prototype03" / "source" / "T_Foliage_Atlas.png").convert("RGB")
    n = atlas.width // 4
    atlas.crop((2 * n, 2 * n, 3 * n, 3 * n)).save(SRC / "T_Bark08.png")
    (SRC / "manifest.json").write_text(json.dumps(man, indent=1))
    (SAVED / "trees.json").write_text(json.dumps(edits, indent=1))
    (SAVED / "root_spines.json").write_text(json.dumps(out))


if __name__ == "__main__":
    main(sys.argv[1:])

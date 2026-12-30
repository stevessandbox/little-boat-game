"""Fit every ground-standing tree to its site.

The trunk, branches and canopy are regenerated unchanged from the Prototype 03
builders. Only the rigid built-in roots are replaced by roots grown over the
sampled landscape. Output: source/SM_*.npz, trees.json and root_spines.json.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import root_fit as rf  # noqa: E402

OUT = rf.SAVED / "source"
T = rf.island_terrain()
A = np.load(rf.SAVED.parent / "Prototype06" / "layers.npz")
ROCK = A["rock"]


def blocked(x, y):
    i = np.clip(((np.asarray(x) + 80) / 160 * 1024).astype(int), 0, 1023)
    j = np.clip(((np.asarray(y) + 80) / 160 * 1024).astype(int), 0, 1023)
    return (ROCK[j, i] > 0.5) | (T(x, y) < 0.4)


def save(name, V, Tr, UV, N, C, man):
    np.savez(OUT / (name + ".npz"), V=V, T=Tr, UV=UV, N=N, C=C)
    man[name] = dict(min=V.min(0).round(3).tolist(), max=V.max(0).round(3).tolist(), tris=len(Tr))


def main():
    info = json.loads((rf.SAVED / "inspect_before.json").read_text())
    man, edits, remove, spines, report = {}, [], [], [], []
    cache = {}
    for idx, a in enumerate(info["trees"]):
        mesh = a["mesh"].split(".")[-1]
        pos = np.array([a["loc"][0], -a["loc"][1], a["loc"][2]]) / 100
        yaw, s = -a["rot"][1], a["s"]
        if mesh == "SM_Roots":
            remove.append(a["label"])
            continue
        if a["label"] == "HeroTree" or abs(pos[2] - T(*pos[:2])) > 1.5:
            continue
        if mesh not in cache:
            m, rec = rf.spines(mesh)
            cache[mesh] = (m.arrays(), rec)
        (V, Tr, UV, N, C), rec = cache[mesh]
        P0, R0 = rec[0][:2]
        # Keep the open bottom of the trunk safely below the downhill side.
        low = T.ring(*pos[:2], R0[1] * s).min()
        margin = low - (pos[2] + P0[0, 2] * s)
        need = 0.45 if mesh in rf.TREES else 0.3
        drop = float(np.clip(need - margin, 0, 0.4))
        pos = pos - [0, 0, drop]
        e = dict(label=a["label"], z=round(pos[2] * 100, 2), drop=round(drop, 3))
        if mesh not in rf.TREES:
            if drop > 0:
                edits.append(e)
                report.append(f"{a['label']}: lowered {drop:.2f} m")
            continue
        tr, nr = rf.TREES[mesh]
        rng = np.random.default_rng(700 + idx)
        heads = [math.atan2(P[-1, 1], P[-1, 0]) + math.radians(yaw) + rng.normal(0, 0.12) for P, *_ in rec[1:1 + nr]]
        # Two extra thin runners replace the detached SM_Roots cluster.
        extra = heads[0] + rng.uniform(0.3, 0.6)
        heads += [extra, extra + rng.uniform(0.7, 1.3)]
        centre = rf.to_world(P0[1:2], pos, yaw, s)[0]
        centre = pos[:2] * 0.5 + centre[:2] * 0.5
        roots = rf.root_system(T, centre, tr * s, heads, rng, blocked, base_z=pos[2] + 0.3)
        rm = rf.fb.Mesh(idx)
        for k, (P, R, fl) in enumerate(roots):
            rf.tube(rm, P, R, fl, 10 if R[0] > 0.15 else 8, T, k)
            spines.append(dict(tree=a["label"], p=P.round(3).tolist(), r=R.round(3).tolist()))
        rV, rT, rUV, rN, rC = rm.arrays()
        c, n = math.cos(math.radians(-yaw)), math.sin(math.radians(-yaw))
        rot = np.array([[c, -n, 0], [n, c, 0], [0, 0, 1]])
        rV = (rV - pos) @ rot.T / s
        rN = rN @ rot.T
        lo, hi = rec[1][2], rec[nr][3]
        keepT = Tr[(Tr[:, 0] < lo) | (Tr[:, 0] >= hi)]
        used = np.unique(keepT)
        remap = np.full(len(V), -1)
        remap[used] = np.arange(len(used))
        name = f"SM_{a['label']}_Fitted"
        save(name, np.vstack([V[used], rV]), np.vstack([remap[keepT], rT + len(used)]), np.vstack([UV[used], rUV]),
             np.vstack([N[used], rN]), np.vstack([C[used], rC]), man)
        e.update(mesh=name, pos=pos.tolist(), trunk=tr * s, slope=round(T.slope(*pos[:2], tr * 3 * s), 3))
        edits.append(e)
        tips = [P[-1, 2] - T(*P[-1, :2]) for P, *_ in roots]
        gaps = [((P[:, 2] - R * 1.2 - T(P[:, 0], P[:, 1]))[len(P) // 2:]).max() for P, R, _ in roots]
        report.append(f"{a['label']}: lowered {drop:.2f} m, {len(roots)} roots, highest tip {max(tips):+.2f} m, worst underside {max(gaps):+.2f} m")

    # Standalone variants on flat ground for reuse elsewhere.
    flat = lambda x, y: np.zeros(np.shape(x))
    for i, (vn, v) in enumerate(rf.VARIANTS.items()):
        rng = np.random.default_rng(50 + i)
        m = rf.fb.Mesh(i)
        tr = 0.8
        P, R = rf.grow(flat, (0, 0), 0.0, tr * v["length"] + 0.6, tr * v["radius"], rng, v["bend"], lift=tr * 1.2)
        rf.tube(m, P, R, v["flare"], 10, flat, i)
        for at, ang, rel in v["forks"]:
            k = int(at * (len(P) - 1))
            d = P[k + 1] - P[k]
            Q, Rq = rf.grow(flat, P[k], math.atan2(d[1], d[0]) + ang, tr * v["length"] * rel, R[k] * 0.7, rng, v["bend"], z0=P[k, 2])
            rf.tube(m, Q, Rq, 1.0, 8, flat, k)
        save("SM_Root07_" + vn, *m.arrays(), man)
    (OUT / "manifest.json").write_text(json.dumps(man, indent=1))
    (rf.SAVED / "trees.json").write_text(json.dumps(dict(edits=edits, remove=remove), indent=1))
    (rf.SAVED / "root_spines.json").write_text(json.dumps(spines))
    (rf.SAVED / "root_fit.txt").write_text("\n".join(report) + "\n")
    print("\n".join(report))


if __name__ == "__main__":
    main()

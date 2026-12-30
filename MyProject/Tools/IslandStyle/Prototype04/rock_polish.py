"""Surface refinement for the Prototype 03 rock formations.

The masses, warp and arch cuts come unchanged from Prototype 03, so the
silhouettes stay put. The original relief is kept with cleaner transitions,
and sparse recessed fractures with varied width and depth are carved in.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "Prototype03"))
import rock_carve as rc  # noqa: E402
from rock_formations import ROCKS  # noqa: E402

F = np.float32
ss, smin, smax = rc.smoothstep, rc.smin, rc.smax


def lnoise(n, x, y, z):
    """Linear (unsmoothed) value noise gives angular kinks."""
    g, m = n.g, n.n
    fx, fy, fz = np.floor(x), np.floor(y), np.floor(z)
    tx, ty, tz = x - fx, y - fy, z - fz
    i, j, k = fx.astype(np.int32) % m, fy.astype(np.int32) % m, fz.astype(np.int32) % m
    i1, j1, k1 = (i + 1) % m, (j + 1) % m, (k + 1) % m
    a = g[i, j, k] + (g[i1, j, k] - g[i, j, k]) * tx
    b = g[i, j1, k] + (g[i1, j1, k] - g[i, j1, k]) * tx
    c = g[i, j, k1] + (g[i1, j, k1] - g[i, j, k1]) * tx
    d = g[i, j1, k1] + (g[i1, j1, k1] - g[i, j1, k1]) * tx
    lo, hi = a + (b - a) * ty, c + (d - c) * ty
    return lo + (hi - lo) * tz


class Polish:
    def __init__(self, form, name):
        self.f = form
        self.name = name
        self.u = form.cell / 3.6          # 1.0 on hero formations
        self.big = form.cell > 2.5
        self.arch = "Arch" in name
        self.nz = [rc.Noise3(form.seed * 13 + 100 + i, 48) for i in range(6)]
        self.plants = plant_sites(name)

    # ------------------------------------------------------------ base volume
    def base(self):
        f = self.f
        v = f.voxel
        lo = np.min([c.c - c.reach for c in f.chunks], axis=0) - f.warp - 3 * v
        hi = np.max([c.c + c.reach for c in f.chunks], axis=0) + f.warp + 3 * v
        lo[2] = max(lo[2], f.floor - 3 * v)
        hi[2] = min(hi[2], max(c.c[2] + c.reach for c in f.chunks) + f.warp)
        shape = np.ceil((hi - lo) / v).astype(int) + 1
        f.lo = lo
        ax = [(lo[i] + np.arange(shape[i]) * v).astype(F) for i in range(3)]
        X, Y, Z = np.meshgrid(*ax, indexing="ij")
        fr = F(0.45 / max(f.cell, 0.3))
        n0, n1, n2, n3, n4 = f.noise
        w = F(f.warp)
        WX = X + w * n0(X * fr, Y * fr, Z * fr * 0.8)
        WY = Y + w * n1(X * fr, Y * fr, Z * fr * 0.8)
        WZ = Z + w * 0.6 * n2(X * fr, Y * fr, Z * fr)
        D = np.full(shape, 1e3, F)
        D2 = np.full(shape, 1e3, F)
        C = np.full(shape, 1e3, F)
        T = np.zeros(shape, F)
        pad = f.warp + 1.5 + 4 * v
        for ch in f.chunks:
            i0 = np.clip(((ch.c - ch.reach - pad - lo) / v).astype(int), 0, shape)
            i1 = np.clip(((ch.c + ch.reach + pad - lo) / v).astype(int) + 1, 0, shape)
            s = tuple(slice(a, b) for a, b in zip(i0, i1))
            d = ch.dist(WX[s], WY[s], WZ[s])
            if ch.core:
                C[s] = smin(C[s], d, f.core_blend)
                continue
            cur, sec = D[s], D2[s]
            closer = d < cur
            D2[s] = np.where(closer, cur, np.minimum(sec, d))
            T[s] = np.where(closer, ch.tone, T[s])
            D[s] = smin(cur, d, f.blend)
        seam = np.zeros(shape, F)
        if f.groove > 0:
            u = self.u
            gate = ss(-0.45, 0.3, n4(X * fr * 1.5 + 3, Y * fr * 1.5, Z * fr))
            # Same seams as Prototype 03, slightly deeper and with a firmer profile.
            gw = F(max(f.groove * 1.8, 4.0 * v))
            q = np.exp(-((D2 - D) / gw) ** 2) * (D2 < 500)
            depth = F(f.groove * 1.15) * (0.25 + 0.75 * gate)
            seam = (depth * q).astype(F)
            D = D + seam
        D = smin(D, C, f.core_blend * 0.5)
        for cut in f.cuts:
            D = cut(D, WX, WY, WZ)
        self.grid = (X, Y, Z)
        self.W = (WX, WY, WZ)
        self.D0 = D.astype(F)
        self.seam = seam
        f.T = T

    # ------------------------------------------------------------ fractures
    def at(self, p, G=None):
        return float(rc.sample(self.REF if G is None else G, self.f.lo, self.f.voxel, np.asarray(p, float)[None])[0])

    def grad(self, p):
        e = np.eye(3) * max(0.5 * self.u, 2 * self.f.voxel)
        g = rc.sample(self.REF, self.f.lo, self.f.voxel, p + e) - rc.sample(self.REF, self.f.lo, self.f.voxel, p - e)
        return g / (np.linalg.norm(g) + 1e-9)

    def project(self, p):
        p = np.array(p, float)
        for _ in range(4):
            p = p - self.grad(p) * self.at(p)
        return p

    def near_plant(self, p, r):
        return len(self.plants) and np.min(np.linalg.norm(self.plants - p, axis=1)) < r

    def surface_h(self, c, n, t, b, s, w):
        """Height of the outer surface along n for points in the stroke frame."""
        u = self.u
        hs = np.linspace(2.5 * u, -2.5 * u, 41)
        base = c + s[:, None] * t + w[:, None] * b
        Q = base[:, None, :] + hs[None, :, None] * n
        d = rc.sample(self.D0, self.f.lo, self.f.voxel, Q.reshape(-1, 3)).reshape(len(s), -1)
        ins = d < 0
        k = np.argmax(ins, axis=1)
        ok = ins.any(1) & (k > 0)
        k = np.maximum(k, 1)
        r = np.arange(len(s))
        d0, d1 = d[r, k - 1], d[r, k]
        fr = np.clip(d0 / (d0 - d1 + 1e-9), 0, 1)
        return hs[k - 1] + (hs[k] - hs[k - 1]) * fr, ok

    def fracture(self, c, n, d, L, W, Dp, branch=False, asym=0.0):
        """Carve one fracture in a single projection frame, so its walls stay planar."""
        rng, u, v = self.rng, self.u, self.f.voxel
        t = d - n * n.dot(d)
        t /= np.linalg.norm(t)
        b = np.cross(n, t)
        # kinked centre line sampled on a regular grid
        N = 48
        S = np.linspace(0 if branch else -L / 2, L if branch else L / 2, N)
        nk = int(rng.integers(4, 8))
        ks = np.concatenate([[S[0]], np.sort(rng.uniform(S[0], S[-1], nk)), [S[-1]]])
        kw = np.cumsum(rng.normal(0, 0.05 * L, len(ks)))
        kw -= np.interp(0, ks, kw)
        kw = np.clip(kw, -0.12 * L, 0.12 * L)
        Wc = np.interp(S, ks, kw)
        H, ok = self.surface_h(c, n, t, b, S, Wc)
        # keep the contiguous run that stays on this face
        i0 = 0 if branch else N // 2
        if not ok[i0]:
            return None
        pts = c + S[:, None] * t + Wc[:, None] * b + H[:, None] * n
        thick = -rc.sample(self.D0, self.f.lo, v, pts - n * (Dp + 0.6 * u))
        good = ok & (thick > 0.3 * u) & (pts[:, 2] > self.zmin - 1.2 * u) & (np.abs(H - H[i0]) < 1.5 * u)
        # Stay clear of outlines: the face must continue on both sides of the cut.
        for sg in (-1, 1):
            Hs_, ok_ = self.surface_h(c, n, t, b, S, Wc + sg * (W + 0.5 * u))
            good &= ok_ & (np.abs(Hs_ - H) < 0.9 * u)
        for pl in self.plants:
            good &= np.linalg.norm(pts - pl, axis=1) > 2.2 * u
        step = np.abs(np.diff(H)) < max(0.35 * u, 2.0 * (S[1] - S[0]))
        lo_i = hi_i = i0
        while lo_i > 0 and good[lo_i - 1] and step[lo_i - 1]:
            lo_i -= 1
        while hi_i < N - 1 and good[hi_i + 1] and step[hi_i]:
            hi_i += 1
        tot = S[hi_i] - S[lo_i]
        if tot < max(L * 0.45, 6.5 * W):
            return None
        S, Wc, H, pts = S[lo_i:hi_i + 1], Wc[lo_i:hi_i + 1], H[lo_i:hi_i + 1], pts[lo_i:hi_i + 1]
        Hs = np.convolve(np.pad(H, 2, mode="edge"), np.ones(5) / 5, "valid")
        e = (S - S[0]) / tot
        ph = rng.uniform(0.7, 1.4)
        if branch:
            taper = np.clip(1 - e, 0, 1) ** 0.6
        else:
            taper = np.clip(np.sin(np.pi * e ** ph), 0, 1) ** 0.45
        kk = np.sort(np.concatenate([[0, 1], rng.uniform(0, 1, 6)]))
        amp = taper * np.interp(e, kk, rng.uniform(0.7, 1.15, len(kk)))
        lips = []
        for _ in range(2):
            kl = np.sort(np.concatenate([[0, 1], rng.uniform(0, 1, 9)]))
            val = rng.uniform(0.85, 1.15, len(kl))
            val[rng.integers(1, len(kl) - 1, 2)] *= rng.uniform(1.25, 1.45)
            lips.append(np.interp(e, kl, val))
        lean = rng.uniform(0.85, 1.18)

        rad = W * 2.4 + 3 * v
        box = np.concatenate([pts + o for o in (rad, -rad)])
        lo = self.f.lo
        j0 = np.maximum(((box.min(0) - lo) / v).astype(int), 0)
        j1 = np.minimum(((box.max(0) - lo) / v).astype(int) + 1, self.D0.shape)
        sl = tuple(slice(a, q) for a, q in zip(j0, j1))
        D0 = self.D0[sl]
        m = (D0 > -(Dp * 1.5 + 3 * v)) & (D0 < 4 * v)
        X, Y, Z = (A[sl][m] - c[q] for q, A in enumerate(self.grid))
        s = X * t[0] + Y * t[1] + Z * t[2]
        w = X * b[0] + Y * b[1] + Z * b[2]
        h = X * n[0] + Y * n[1] + Z * n[2]
        lat = w - np.interp(s, S, Wc)
        hh = h - np.interp(s, S, Hs)
        keep = (np.abs(lat) < rad) & (s > S[0] - 2 * v) & (s < S[-1] + 2 * v) & (np.abs(hh) < Dp + 1.5 * u)
        idx = np.flatnonzero(m.ravel())[keep]
        s, lat, hh = s[keep], lat[keep], hh[keep]
        r = D0.ravel()[idx].astype(float)
        a = np.interp(s, S, amp, left=0, right=0)
        a = a * (1 - ss(Dp + 0.3 * u, Dp + 1.0 * u, np.abs(hh)))
        dep = Dp * a
        side = np.where(lat < 0, np.interp(s, S, lips[0]) * lean, np.interp(s, S, lips[1]) / lean)
        wid = W * (0.4 + 0.6 * a) * side
        z = 0.8 * r + 0.2 * hh + 0.1 * self.f.detail
        # Two-stage profile: an open, worn mouth over a steeper inner split.
        x = np.abs(lat)
        k1 = dep / wid
        k2 = k1 * 1.5
        outer = (x * k1 * 0.6 - z - dep * 0.6) / np.sqrt(1 + (k1 * 0.6) ** 2)
        # A narrow floor keeps the bottom of the split resolvable on the voxel grid.
        inner = np.maximum((np.maximum(x - 0.9 * v, 0) * k2 - z - dep * 1.25) / np.sqrt(1 + k2 * k2), -z - dep * 1.1)
        cutter = np.minimum(outer, inner)
        cutter = cutter + (1 - ss(0.0, 0.2, a)) * 0.6 * u + ss(rad * 0.75, rad, x) * 2 * u

        def merge(G, val, op):
            g = G[sl].ravel()
            g[idx] = op(g[idx], val)
            G[sl] = g.reshape(D0.shape)
        merge(self.V, cutter, np.minimum)
        if asym:
            merge(self.CUT, asym * a * (1 - ss(0, W * 2.0, lat)) * ss(-wid * 0.2, wid * 0.2, lat), np.maximum)
        cv = np.clip(-z / np.maximum(dep, 1e-3) * 1.2, 0, 1) * (cutter < 2.5 * v) * np.clip(dep / (0.4 * u), 0, 1)
        merge(self.CAV, cv, np.maximum)
        mid = int(np.argmax(amp))
        return dict(P=pts, N=np.repeat(n[None], len(pts), 0), c=pts[mid], n=n, L=float(tot), W=float(W), D=float(Dp))

    def direction(self, n, tilt):
        up = np.array([0, 0, 1.0])
        t = up - n * n.dot(up)
        if np.linalg.norm(t) < 0.35:
            a = self.rng.uniform(0, math.tau)
            t = np.array([math.cos(a), math.sin(a), 0])
            t -= n * n.dot(t)
        t /= np.linalg.norm(t)
        b = np.cross(n, t)
        return t * math.cos(tilt) + b * math.sin(tilt)

    def candidates(self):
        f = self.f
        idx = np.argwhere(np.abs(self.REF) < f.voxel * 0.6)
        P = f.lo + idx * f.voxel
        return P[P[:, 2] > self.zmin]

    def carve(self):
        f, u, v = self.f, self.u, self.f.voxel
        self.rng = rng = np.random.default_rng(f.seed + 500)
        D0 = self.D0
        lim = 4 * u
        self.REF = rc.blur(np.clip(D0, -lim, lim), max(1, int(round(0.5 * u / v))))
        self.CUT = np.zeros_like(D0)
        self.CAV = np.zeros_like(D0)
        self.V = np.full_like(D0, 10.0 * u)
        self.zmin = 0.8 if self.big else 0.25
        P = self.candidates()
        area = len(P) * v * v / (u * u)
        k = 0.65 if self.arch else 0.9
        if "Submerged" in self.name or "Shore" in self.name:
            k = 0.7
        lean = f.lean[1] * 1.5
        self.fractures = []
        placed = []

        def scatter(count, spacing, major):
            made = 0
            # Favour the seaward (-Y) side that faces the main views.
            order = np.argsort(rng.random(len(P)) + (0.35 if major else 0.0) * (P[:, 1] > 0))
            for i in order[:1500]:
                if made >= count:
                    break
                c = P[i]
                if any(np.linalg.norm(c - q) < spacing * s for q, s in placed):
                    continue
                if self.near_plant(c, 2.5 * u):
                    continue
                n = self.grad(c)
                if n[2] < -0.25 or n[2] > (0.6 if major else 0.8):
                    continue
                # skip creases and existing seams
                if self.at(c + n * 1.5 * u) < 1.1 * u or -self.at(c - n * 1.8 * u) < 1.2 * u:
                    continue
                c = self.project(c)
                tilt = lean + rng.normal(0, 0.35 if major else 0.6)
                if rng.random() < 0.12:
                    tilt = rng.choice([-1, 1]) * rng.uniform(1.1, 1.4)
                d = self.direction(n, tilt)
                if major:
                    huge = made % 4 == 0
                    L = rng.uniform(9, 13) * u if huge else rng.uniform(6, 10) * u
                    W = max((rng.uniform(0.6, 0.7) if huge else rng.uniform(0.45, 0.56)) * u, 3.2 * v)
                    Dp = W * rng.uniform(1.0, 1.25) * k
                    fr = self.fracture(c, n, d, L, W, Dp, asym=rng.uniform(0.06, 0.12) * u if rng.random() < 0.4 else 0)
                else:
                    L = rng.uniform(3.5, 6) * u
                    W = max(rng.uniform(0.34, 0.42) * u, 2.8 * v)
                    Dp = W * rng.uniform(0.85, 1.1) * k
                    fr = self.fracture(c, n, d, L, W, Dp)
                if fr is None:
                    continue
                made += 1
                placed.append((c, 1.0 if major else 0.8))
                if major:
                    self.fractures.append(fr)
                    if rng.random() < 0.65 and len(fr["P"]) > 4:
                        j = int(rng.integers(len(fr["P"]) // 4, 3 * len(fr["P"]) // 4))
                        sg = rng.choice([-1, 1])
                        d2 = self.direction(fr["N"][j], tilt + sg * rng.uniform(0.5, 0.9))
                        if rng.random() < 0.5:
                            d2 = -d2
                        self.fracture(fr["P"][j], fr["N"][j], d2, L * rng.uniform(0.35, 0.55), max(W * 0.7, 3 * v), Dp * 0.7, branch=True)

        scatter(max(2, int(area / 60)) if self.big else 4, 4.6 * u, True)
        scatter(max(2, int(area / 90)) if self.big else 2, 3.2 * u, False)
        print(f"{self.name}: {len(self.fractures)} major, {len(placed) - len(self.fractures)} secondary fractures", flush=True)

        m = (D0 > -2.5 * u - 4 * v) & (D0 < 4 * v)
        x, y, z = (A[m] for A in self.W)
        # Keep the Prototype 03 relief (cell offsets and ledges) so local outlines
        # stay put, with wider, cleaner transitions and without the fine noise.
        n0, n1, n2, n3, n4 = f.noise
        cell = f.cell
        sx, sy, sz = x / cell, y / cell, z / (cell * 1.9)
        sx = sx + 0.25 * n3(x / cell * 1.7, y / cell * 1.7, z / cell * 1.7)
        d1, d2, val = rc.voronoi(sx + 50, sy + 50, sz + 50, f.seed)
        edge = (d2 - d1) * cell
        mask = ss(-0.25, 0.35, n4(x / (cell * 2.5), y / (cell * 2.5), z / (cell * 2.5)))
        width = max(0.14 * cell, 3.2 * v)
        crack = (1 - ss(0, width, edge)) ** 1.3
        step = ss(0, width * 1.5, edge)
        base = f.detail * (0.3 + 0.7 * mask) * (0.2 * crack + 0.22 * (val - 0.3) * step)
        base = base + f.detail * 0.08 * n3(x / cell * 2.3, y / cell * 2.3, z / cell * 1.6)
        if f.strata > 0:
            zz = (z + 0.18 * x + 0.5 * n2(x / 6, y / 6, z / 6)) / (cell * 0.75)
            fr_ = zz - np.floor(zz)
            ledge = ss(0.0, 0.24, fr_) * (1 - fr_)
            smask = ss(-0.1, 0.5, n0(x / (cell * 3) + 9, y / (cell * 3), z / (cell * 3)))
            base = base + f.strata * smask * ledge
        D = np.clip(D0, -lim, lim).astype(F)
        D[m] = smax(D[m] + base + self.CUT[m], -self.V[m], 0.4 * v)
        Z = self.grid[2]
        D = np.maximum(D, F(f.floor) - Z)
        D[0], D[-1], D[:, 0], D[:, -1], D[:, :, 0], D[:, :, -1] = 1, 1, 1, 1, 1, 1
        f.D = D.astype(F)
        seam = np.clip(self.seam / max(f.groove * 1.15, 1e-3) * 1.3 - 0.5, 0, 1) * 0.7
        self.CAV = np.maximum(self.CAV, seam * (D0 < 1.0 * u)).astype(F)
        del self.grid, self.W, self.seam, self.CUT, self.V
        return f

    def build(self):
        self.base()
        return self.carve()


def plant_sites(name):
    """Local positions of plants that Prototype 03 placed on this mesh."""
    root = Path(__file__).resolve().parents[3] / "Saved" / "IslandStyle" / "Prototype03"
    items = json.loads((root / "layout.json").read_text())["items"]
    info = json.loads((root / "source" / "manifest.json").read_text())[name]
    lo, hi = np.array(info["min"]), np.array(info["max"])
    plants = np.array([i["p"] for i in items if i["folder"] in ("Vegetation/OnRock", "Vegetation/Trees")])
    out = []
    for it in items:
        if it["mesh"] != name:
            continue
        rel = (plants - np.array(it["p"])) / it["s"]
        a = -math.radians(it["yaw"])
        ca, sa = math.cos(a), math.sin(a)
        ux = rel[:, 0] * ca - rel[:, 1] * sa
        uy = rel[:, 0] * sa + rel[:, 1] * ca
        loc = np.stack([ux, -uy, rel[:, 2]], 1)
        ok = np.all((loc > lo - 0.5) & (loc < hi + 1.0), axis=1)
        out += loc[ok].tolist()
    return np.array(out).reshape(-1, 3)


def bake(pol, P, N, scale, moss):
    f, u = pol.f, pol.u
    D, lo, v = f.D, f.lo, f.voxel
    occ, _, tone = rc.bake_masks(f, P, N, scale)
    cav = np.clip(rc.sample(pol.CAV, lo, v, P), 0, 1)
    r = max(1, int(round(0.4 * scale / v)))
    inside = (D < 0).astype(F)
    fill = rc.sample(rc.blur(inside, r), lo, v, P)
    cav = np.maximum(cav, np.clip((fill - 0.6) * 4, 0, 1) * 0.5)
    wear = np.clip((0.47 - fill) * 5.0, 0, 1) * (1 - cav)
    cover = np.zeros(len(P))
    old_cov = 0.0
    if moss > 0:
        X, Y, Z = (P[:, i].astype(F) for i in range(3))
        top = P[:, 2].max()
        # Prototype 03 coverage, used only as a budget so moss stays secondary.
        q0 = 1.0 / (f.cell * 1.6)
        p0 = f.noise[2](X * q0, Y * q0, Z * q0)
        old = ss(0.55, 0.8, N[:, 2] + 0.25 * p0) * ss(-0.5, -0.1, p0 + (moss - 1) * 1.5)
        old = np.clip(old * ss(top * 0.12, top * 0.3, Z) * min(1.0, moss * 1.2), 0, 1)
        old_cov = float((old * ss(0.55, 0.85, N[:, 2]) > 0.5).mean())

        R = max(2, int(round(0.7 * scale / v)))
        B = rc.blur(inside, R)
        h = R * v
        G = np.stack([rc.sample(B, lo, v, P - np.eye(3)[i] * h) - rc.sample(B, lo, v, P + np.eye(3)[i] * h)
                      for i in range(3)], 1)
        G /= np.linalg.norm(G, axis=1, keepdims=True) + 1e-9
        up = 0.4 * G[:, 2] + 0.6 * N[:, 2]
        q = 1.0 / (f.cell * 2.2)
        patch = 0.6 * p0 + 0.6 * pol.nz[5](X * q, Y * q, Z * q) + 0.25 * pol.nz[1](X * q * 2.5, Y * q * 2.5, Z * q * 2.5)
        gate = ss(top * 0.12, top * 0.3, Z)
        # Moss favours tops and ledges and runs a little way down sheltered cracks.
        score = up + 0.3 * patch + 0.22 * cav * ss(0.3, 0.6, G[:, 2]) - (1 - gate) * 2
        for s in pol.plants:
            score += 0.3 * (1 - ss(0.6 * u, 1.8 * u, np.linalg.norm(P - s, axis=1))) * ss(0.4, 0.7, up)
        budget = min(max(old_cov * 1.2, 0.05 if pol.big else 0.0), 0.3)
        if budget > 0.01:
            thr = max(np.quantile(score, 1 - budget), 0.6)
            cover = ss(thr - 0.15, thr + 0.15, score)
    return occ, wear, cav, cover, tone, old_cov

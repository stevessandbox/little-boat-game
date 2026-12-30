"""Hierarchical fractures for the Prototype 05 hero formations.

The base volume and surface relief are the same as Prototype 04. Only the
fractures change: a few dominant breaks, clustered and isolated secondary
cracks, and large untouched faces. Width and depth vary independently.
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "Prototype04"))
import rock_polish as rp  # noqa: E402

rc, ROCKS, F, ss = rp.rc, rp.ROCKS, rp.F, rp.ss

# Per formation: dominant breaks, other major fractures, clusters, isolated cracks, depth scale.
STYLE = {
    "SM_CoastFormationA": (2, 2, 2, 3, 1.0),
    "SM_CoastFormationB": (1, 2, 1, 3, 1.0),
    "SM_ArchA": (1, 3, 2, 3, 0.75),
    "SM_ArchB": (2, 2, 2, 2, 0.75),
    "SM_CliffA": (1, 1, 1, 2, 0.95),
    "SM_CliffB": (1, 2, 1, 2, 0.95),
    "SM_CliffC": (0, 2, 1, 3, 0.9),
    "SM_Mesa": (1, 1, 1, 2, 0.9),
}


def curve(rng, e, n, lo, hi, linear=True):
    k = np.sort(np.concatenate([[0, 1], rng.uniform(0.05, 0.95, n)]))
    val = rng.uniform(lo, hi, len(k))
    if linear:
        return np.interp(e, k, val)
    i = np.clip(np.searchsorted(k, e) - 1, 0, len(k) - 2)
    t = ss(0, 1, (e - k[i]) / (k[i + 1] - k[i]))
    return val[i] + (val[i + 1] - val[i]) * t


class Fractured(rp.Polish):
    def surface_h(self, c, n, t, b, s, w, G=None):
        if G is None:
            return super().surface_h(c, n, t, b, s, w)
        keep, self.D0 = self.D0, G
        try:
            return super().surface_h(c, n, t, b, s, w)
        finally:
            self.D0 = keep

    def facing(self, P):
        """Smooth surface orientation, unaffected by small relief."""
        G = np.stack([rc.sample(self.FACE, self.f.lo, self.f.voxel, P + e) -
                      rc.sample(self.FACE, self.f.lo, self.f.voxel, P - e) for e in np.eye(3) * 0.5], 1)
        return G / (np.linalg.norm(G, axis=1, keepdims=True) + 1e-9)

    # ------------------------------------------------------------ planning
    def plan(self, c, n, d, L, W, Dp, kind, branch=False):
        """Find a path that fits on one face. Returns None if it does not fit."""
        rng, u, v = self.rng, self.u, self.f.voxel
        t = d - n * n.dot(d)
        t /= np.linalg.norm(t)
        b = np.cross(n, t)
        N = max(40, int(L / 0.12))
        S = np.linspace(0 if branch else -L / 2, L if branch else L / 2, N)
        # Straight runs joined by sharp kinks, with the odd sideways jog.
        ks, kw = [S[0] - 0.01], [0.0]
        drift = rng.normal(0, 0.12)
        while ks[-1] < S[-1]:
            seg = rng.uniform(0.6, 2.2) * (1.0 if kind != "secondary" else 0.7)
            ang = np.clip(drift + rng.normal(0, 0.26), -0.5, 0.5)
            ang -= 0.25 * kw[-1] / max(L * 0.1, 0.5)
            ks.append(ks[-1] + seg)
            kw.append(kw[-1] + seg * math.tan(ang))
            if rng.random() < 0.15:
                ks.append(ks[-1] + 0.5)
                kw.append(kw[-1] + rng.choice([-1, 1]) * rng.uniform(0.12, 0.22))
        kw = np.array(kw) - np.interp(0, ks, kw)
        Wc = np.interp(S, ks, kw)
        H, ok = self.surface_h(c, n, t, b, S, Wc, self.B)
        i0 = 0 if branch else N // 2
        if not ok[i0]:
            return None
        pts = c + S[:, None] * t + Wc[:, None] * b + H[:, None] * n
        thick = -rc.sample(self.D0, self.f.lo, v, pts - n * (Dp + 0.6 * u))
        good = ok & (thick > 0.3 * u) & (pts[:, 2] > self.zmin - 1.0) & (np.abs(H - H[i0]) < 1.6)
        good &= ((self.facing(pts) @ n) > 0.7) & (pts[:, 2] > (0.8 if kind != "secondary" else 0.0))
        for sg in (-1, 1):
            reach = W * 1.3 + 0.5
            Hs_, ok_ = self.surface_h(c, n, t, b, S, Wc + sg * reach, self.B)
            good &= ok_ & (np.abs(Hs_ - H) < 0.75 * reach + 0.15)
        for pl in self.plants:
            good &= np.linalg.norm(pts - pl, axis=1) > 2.2
        step = np.abs(np.diff(H)) < 0.2
        lo_i = hi_i = i0
        while lo_i > 0 and good[lo_i - 1] and step[lo_i - 1]:
            lo_i -= 1
        while hi_i < N - 1 and good[hi_i + 1] and step[hi_i]:
            hi_i += 1
        tot = S[hi_i] - S[lo_i]
        need = {"dominant": 5.0, "major": 4.0, "secondary": 2.6}[kind]
        if branch:
            need = 2.0
        if tot < need:
            return None
        sl = slice(lo_i, hi_i + 1)
        return dict(c0=c, n=n, t=t, b=b, S=S[sl], Wc=Wc[sl], H=H[sl], P=pts[sl], L=float(tot),
                    W=W, D=Dp, kind=kind, branch=branch)

    # ------------------------------------------------------------ shaping
    def cut(self, fr):
        """Author the profiles of a planned fracture. Applied later on the mesh."""
        rng = self.rng
        S, pts, tot, W, Dp, kind = (fr[k] for k in ("S", "P", "L", "W", "D", "kind"))
        major = kind != "secondary"
        e = (S - S[0]) / tot
        Hs = np.convolve(np.pad(fr["H"], 4, mode="edge"), np.ones(9) / 9, "valid")
        ta, tb = rng.uniform(0.14, 0.32, 2)
        if fr["branch"]:
            ta, tb = 1e-3, rng.uniform(0.4, 0.7)
        elif not major:
            ta, tb = rng.uniform(0.25, 0.45, 2)
        env = np.minimum(np.clip(e / ta, 0, 1), np.clip((1 - e) / tb, 0, 1)) ** rng.uniform(0.8, 1.3)
        nk = max(2, int(tot / 2.2))
        wid_c = curve(rng, e, nk, 0.65, 1.1, linear=False)
        dep_c = curve(rng, e, nk, 0.65, 1.05)
        o, r = rng.uniform(0.25, 0.75), rng.uniform(0.15, 0.3)
        wid_c = wid_c + rng.uniform(0.2, 0.4) * np.clip(1 - np.abs(e - o) / r, 0, 1)
        o2, r2 = rng.uniform(0.2, 0.8), rng.uniform(0.12, 0.25)
        dep_c = np.minimum(dep_c + rng.uniform(0.2, 0.4) * np.clip(1 - np.abs(e - o2) / r2, 0, 1), 1.2)
        lips = [curve(rng, e, nk + 2, 0.88, 1.12), curve(rng, e, nk + 2, 0.88, 1.12)]
        for _ in range(int(rng.integers(2, 5)) if major else int(rng.integers(0, 2))):
            q = (e - rng.uniform(0.2, 0.8)) / (rng.uniform(0.6, 1.3) / tot) * rng.choice([-1, 1])
            chip = np.where(q < 0, np.clip(1 + q * 2.2, 0, 1), np.clip(1 - q, 0, 1))
            lips[int(rng.integers(2))] += chip * (rng.uniform(0.3, 0.6) if major else 0.3)
        lean = rng.uniform(1.2, 1.4) if major else rng.uniform(1.1, 1.25)
        if rng.random() < 0.5:
            lean = 1 / lean
        depth_a = Dp * dep_c * env
        width_a = W * wid_c * (0.35 + 0.65 * env)
        # Width measured across the frame; widen it where the path runs obliquely.
        slope = np.gradient(fr["Wc"], S)
        obl = np.convolve(np.pad(np.sqrt(1 + slope ** 2), 2, mode="edge"), np.ones(5) / 5, "valid")
        cap = W * 1.6
        wl = np.maximum(np.minimum(width_a * lips[0] * lean, cap), 0.09)
        wr = np.maximum(np.minimum(width_a * lips[1] / lean, cap), 0.09)
        # One steep wall and one more open wall that still catches light.
        steep, wide = (wr, wl) if lean > 1 else (wl, wr)
        depth_a = np.minimum(depth_a, np.minimum(2.3 * steep, 1.6 * wide))
        wl, wr = wl * obl, wr * obl
        offset = 0.0
        if kind == "dominant" or (major and rng.random() < 0.4):
            offset = rng.uniform(0.14, 0.2) if kind == "dominant" else 0.09
        kink = curve(rng, e, nk, 0.45, 0.65)
        kinkd = np.clip((1 - kink) / 0.9 + curve(rng, e, nk, 0.0, 0.18), 0.35, 0.78)
        fr.update(steep=1 if lean > 1 else -1, Hs=Hs, env=env, dep=depth_a, wl=wl, wr=wr, offset=offset, osg=rng.choice([-1, 1]),
                  kink=kink, kinkd=kinkd,
                  facet=curve(rng, e, nk * 2, -1, 1), rad=max(wl.max(), wr.max()) + 0.3)
        mid = int(np.argmax(depth_a))
        live = env > 0.3
        full = (wl + wr) / obl
        fr.update(c=pts[mid], wmin=float(full[live].min()), wmax=float(full[live].max()),
                  dmin=float(depth_a[live].min()), dmax=float(depth_a.max()))
        self.fractures.append(fr)
        return fr

    def local(self, fr, P, reach):
        rel = P - fr["c0"]
        s = rel @ fr["t"]
        S = fr["S"]
        lat = rel @ fr["b"] - np.interp(s, S, fr["Wc"])
        hh = rel @ fr["n"] - np.interp(s, S, fr["Hs"])
        m = (s > S[0]) & (s < S[-1]) & (np.abs(lat) < reach) & (np.abs(hh) < 1.4)
        return m, s, lat, hh

    def near(self, P):
        out = np.zeros(len(P), bool)
        for fr in self.fractures:
            out |= self.local(fr, P, fr["rad"])[0]
        return out

    def contour(self, fr, P, line):
        """Signed distance to one crease line of a fracture; NaN elsewhere."""
        m, s, lat, hh = self.local(fr, P, fr["rad"])
        out = np.full(len(P), np.nan)
        s, lat = s[m], lat[m]
        g = lambda k: np.interp(s, fr["S"], fr[k])
        at = (g("wl") if line < 0 else g("wr")) * (g("kink") if abs(line) == 2 else 1.0)
        d = lat - np.sign(line) * at
        d[np.abs(d) < 0.008] = 0.0
        d[g("dep") < 0.02] = np.nan
        out[m] = d
        return out

    def apply(self, P):
        """Push vertices into the rock along each fracture's projection axis."""
        best = np.zeros(len(P))
        shade = np.zeros(len(P))
        move = np.zeros_like(P)
        shift = np.zeros(len(P))
        smove = np.zeros_like(P)
        for fr in self.fractures:
            reach = fr["rad"] + (2.5 if fr["offset"] else 0)
            m, s, lat, hh = self.local(fr, P, reach)
            i = np.flatnonzero(m)
            s, lat, hh = s[m], lat[m], hh[m]
            g = lambda k: np.interp(s, fr["S"], fr[k])
            fade = (1 - ss(0.7, 1.4, np.abs(hh))) * ss(0.15, 0.55, self.facing(P[i]) @ fr["n"])
            dep = g("dep") * fade
            wid = np.where(lat < 0, g("wl"), g("wr"))
            x = np.abs(lat) / wid
            kk, kd = g("kink"), g("kinkd")
            kd = np.where(lat * fr["steep"] > 0, (1 - kk) / 0.9 + 0.06, kd)
            # Narrow floor, then two planar facets per wall.
            inner = 1 - (1 - kd) * np.clip((x - 0.1) / (kk - 0.1), 0, 1)
            prof = np.clip(np.where(x < kk, inner, kd * (1 - x) / (1 - kk)), 0, 1)
            prof = np.clip(prof + 0.08 * g("facet") * np.sin(np.pi * np.clip(x, 0, 1)) * np.sign(lat), 0, 1.05)
            d = dep * prof
            up = d > best[i]
            # Shading mixes absolute depth with how enclosed the point is.
            encl = np.clip(dep / wid, 0, 2.0) / 2.0
            shade[i[up]] = (prof[up] * np.clip(dep[up] / 0.4, 0, 1) ** 0.6 * (0.55 + 0.45 * encl[up]))
            best[i[up]] = d[up]
            move[i[up]] = -d[up, None] * fr["n"]
            if fr["offset"]:
                side = lat * fr["osg"]
                o = fr["offset"] * g("env") * fade * np.clip(1 - side / (fr["W"] + 2.5), 0, 1) * ss(-0.15, 0.15, side)
                up = o > shift[i]
                shift[i[up]] = o[up]
                smove[i[up]] = -o[up, None] * fr["n"]
        return P + move + smove, np.clip(shade, 0, 1)

    # ------------------------------------------------------------ distribution
    def site(self, c, major):
        if self.near_plant(c, 2.5):
            return None
        n = self.grad(c)
        if n[2] < -0.2 or n[2] > (0.45 if major else 0.7):
            return None
        if self.at(c + n * 1.5) < (1.25 if major else 1.1) or -self.at(c - n * 1.8) < 1.2:
            return None
        return self.project(c), n

    def far(self, c, dist, kinds=None):
        return all(np.linalg.norm(c - f["c"]) > dist for f in self.fractures if kinds is None or f["kind"] in kinds)

    def best(self, P, kind, tries, spacing, front):
        """Try several sites and keep the one that allows the longest break."""
        rng, k = self.rng, self.k
        order = np.argsort(rng.random(len(P)) + front * (P[:, 1] > 0))
        found = []
        for i in order[:4000]:
            c = P[i]
            if c[2] < 4.5 or not self.far(c, spacing):
                continue
            st = self.site(c, True)
            if st is None:
                continue
            c, n = st
            tilt = self.lean + rng.normal(0, 0.3)
            if kind == "dominant":
                L, W, Dp = rng.uniform(10, 14), rng.uniform(0.4, 0.48), rng.uniform(0.72, 0.85) * k
            else:
                L, W, Dp = rng.uniform(6, 9), rng.uniform(0.29, 0.36), rng.uniform(0.48, 0.6) * k
            fr = self.plan(c, n, self.direction(n, tilt), L, W, Dp, kind)
            if fr:
                fr["tilt"] = tilt
                found.append(fr)
                if len(found) >= tries:
                    break
        if not found:
            return None
        return self.cut(max(found, key=lambda f: f["L"] + 0.5 * min(f["P"][:, 2].mean(), 10)))

    def secondary(self, c, n, tilt, scale=1.0, branch=False):
        rng = self.rng
        L = rng.uniform(3.5, 6) * scale
        W = rng.uniform(0.14, 0.21)
        Dp = rng.uniform(0.22, 0.34) * self.k
        d = self.direction(n, tilt)
        if branch and rng.random() < 0.5:
            d = -d
        fr = self.plan(c, n, d, L, W, Dp, "secondary", branch)
        return self.cut(fr) if fr else None

    def branch_off(self, fr, kind="secondary"):
        rng = self.rng
        for _ in range(10):
            j = int(rng.integers(len(fr["P"]) // 4, 3 * len(fr["P"]) // 4))
            if any(abs(j - q) < len(fr["P"]) // 5 for q in fr.get("forks", [])):
                continue
            tilt = fr.get("tilt", 0) + rng.choice([-1, 1]) * rng.uniform(0.4, 0.8)
            if abs(tilt) > 1.0:
                continue
            if kind == "secondary":
                out = self.secondary(fr["P"][j], fr["n"], tilt, 0.9, True)
            else:
                d = self.direction(fr["n"], tilt) * rng.choice([-1, 1])
                out = self.plan(fr["P"][j], fr["n"], d, fr["L"] * 0.55, fr["W"] * 0.7, fr["D"] * 0.7, "major", True)
                out = self.cut(out) if out else None
            if out:
                fr.setdefault("forks", []).append(j)
                out["parent"] = fr
                return out

    def distribute(self, P):
        rng = self.rng
        nd, nm, nc, ni, self.k = STYLE[self.name]
        self.lean = self.f.lean[1] * 1.5
        for i in range(nd):
            fr = self.best(P, "dominant", 8, 12, 0.8 if i == 0 else 0.2)
            if fr:
                if rng.random() < 0.6:
                    self.branch_off(fr, "major")
                self.branch_off(fr)
        for i in range(nm):
            fr = self.best(P, "major", 4, 9, 0.6 if i == 0 else 0.0)
            if fr and rng.random() < 0.5:
                self.branch_off(fr)
        # Clusters: a handful of related cracks sharing a direction.
        centres = []
        for i in range(nc):
            order = np.argsort(rng.random(len(P)) + (0.7 if i == 0 else 0.0) * (P[:, 1] > 0))
            for j in order[:3000]:
                c = P[j]
                if c[2] < 3 or not self.far(c, 5) or any(np.linalg.norm(c - q) < 12 for q in centres):
                    continue
                st = self.site(c, False)
                if st is None:
                    continue
                c, n = st
                tilt = self.lean + rng.normal(0, 0.5)
                first = self.secondary(c, n, tilt, 1.2)
                if not first:
                    continue
                centres.append(c)
                near = P[np.linalg.norm(P - c, axis=1) < 3.5]
                want, got = int(rng.integers(3, 5)), 1
                for q in near[rng.permutation(len(near))[:150]]:
                    if got >= want:
                        break
                    if not self.far(q, 1.6):
                        continue
                    st = self.site(q, False)
                    if st and self.secondary(st[0], st[1], tilt + rng.normal(0, 0.25), rng.uniform(0.8, 1.0)):
                        got += 1
                break
        got = 0
        for j in rng.permutation(len(P))[:3000]:
            if got >= ni:
                break
            c = P[j]
            if c[2] < 2 or not self.far(c, 8):
                continue
            st = self.site(c, False)
            if st and self.secondary(st[0], st[1], self.lean + rng.normal(0, 0.7)):
                got += 1
        # Record a few untouched faces for review cameras.
        self.intact = []
        for j in rng.permutation(len(P))[:2000]:
            c = P[j]
            if c[2] < 4 or not self.far(c, 6):
                continue
            st = self.site(c, True)
            if st:
                self.intact.append(st)
                if len(self.intact) > 40:
                    break

    def carve(self):
        f, u, v = self.f, self.u, self.f.voxel
        self.rng = np.random.default_rng(f.seed + 900)
        D0 = self.D0
        lim = 4 * u
        self.REF = rc.blur(np.clip(D0, -lim, lim), max(1, int(round(0.5 * u / v))))
        self.zmin = 0.8
        m = (D0 > -2.5 * u - 4 * v) & (D0 < 4 * v)
        x, y, z = (A[m] for A in self.W)
        del self.W
        # Same relief as Prototype 04.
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
        self.B = np.clip(D0, -lim, lim).astype(F)
        self.B[m] += base
        self.FACE = rc.blur(self.B, 5)
        self.fractures = []
        self.distribute(self.candidates())
        cnt = {k: sum(fr["kind"] == k for fr in self.fractures) for k in ("dominant", "major", "secondary")}
        print(f"{self.name}: {cnt}", flush=True)
        D = np.maximum(self.B, F(f.floor) - self.grid[2])
        D[0], D[-1], D[:, 0], D[:, -1], D[:, :, 0], D[:, :, -1] = 1, 1, 1, 1, 1, 1
        f.D = D.astype(F)
        seam = np.clip(self.seam / max(f.groove * 1.15, 1e-3) * 1.3 - 0.5, 0, 1) * 0.7
        self.CAV = (seam * (D0 < 1.0 * u)).astype(F)
        del self.grid, self.seam, self.B
        return f


def bake(pol, P, N, scale, moss, recess):
    """P and N describe the surface before the fractures were pressed in."""
    # Reuse the Prototype 04 bake for occlusion, wear, tone, seams and moss.
    occ, wear, crease, cover, tone, _ = rp.bake(pol, P, N, scale, moss)
    # `recess` is the per-vertex enclosure computed from the cut geometry.
    cut = np.clip(recess, 0, 1)
    cav = np.maximum(cut, crease)
    occ = occ * (1 - 0.3 * cut)
    return occ, wear * (1 - cut), cav, cover, tone

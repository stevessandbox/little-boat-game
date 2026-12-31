"""Environment-agnostic placement for underwater dressing.

`Seabed` combines a terrain height function with the real triangles of any
rocks. `place` seats one instance on that surface and rejects it when it would
float, cut into rock, crowd a neighbour or reach too close to the surface.
Layout space, metres, Z up. Output transforms are in Unreal space.
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
sys.path.append(str(Path(__file__).resolve().parent.parent / "Prototype06"))
from ground_scatter import fbm, ss  # noqa: E402,F401

NONE = -1e4


class Seabed:
    def __init__(self, terrain, kit, samples, half=128.0, cell=0.2, water=0.0, seed=0):
        self.terrain, self.kit, self.samples = terrain, kit, samples
        self.half, self.cell, self.water = half, cell, water
        self.n = int(round(2 * half / cell))
        self.rock = np.full((self.n, self.n), NONE, np.float32)
        self.owner = np.full((self.n, self.n), -1, np.int16)
        self.rng = np.random.default_rng(seed)
        self.taken = {}
        self.out, self.placed = [], []
        self.rejected = {}
        self.limit = lambda x, y: water - 0.35   # highest allowed top
        self.allowed = lambda x, y: True

    # ------------------------------------------------------------ surface
    def add_rock(self, tris, owner=0, ceiling=1.5):
        """Rasterise world-space triangles. Geometry far above `ceiling` is
        ignored so open passages such as arches stay usable."""
        if not len(tris) or tris[:, :, 2].min() > ceiling:
            return
        if tris[:, :, 2].max() <= ceiling:
            for i, j, z in self._points(tris):
                np.maximum.at(self.rock, (j, i), z)
                self.owner[j, i] = owner
            return
        i0, j0 = self.idx(tris[:, :, 0].min()), self.idx(tris[:, :, 1].min())
        sl = (slice(j0, self.idx(tris[:, :, 1].max()) + 1), slice(i0, self.idx(tris[:, :, 0].max()) + 1))
        top = np.full(self.rock[sl].shape, NONE, np.float32)
        bot = np.full(top.shape, -NONE, np.float32)
        for i, j, z in self._points(tris):
            np.maximum.at(top, (j - j0, i - i0), z)
            np.minimum.at(bot, (j - j0, i - i0), z)
        # A column is solid when rock spans it from below the ceiling.
        hit = bot < ceiling
        val = np.minimum(top, ceiling)
        win = hit & (val > self.rock[sl])
        self.rock[sl][win] = val[win]
        self.owner[sl][win] = owner

    def _points(self, tris):
        e = np.maximum(np.linalg.norm(tris[:, 1] - tris[:, 0], axis=1), np.linalg.norm(tris[:, 2] - tris[:, 0], axis=1))
        steps = np.clip(np.ceil(e / (self.cell * 0.7)).astype(int), 1, 60)
        for k in np.unique(steps):
            A = tris[steps == k]
            u, v = np.meshgrid(np.arange(k + 1), np.arange(k + 1))
            m = (u + v) <= k
            u, v = u[m] / k, v[m] / k
            for c in range(0, len(A), max(1, 400000 // len(u))):
                B = A[c:c + max(1, 400000 // len(u))]
                P = (B[:, :1] + (B[:, 1:2] - B[:, :1]) * u[None, :, None] + (B[:, 2:3] - B[:, :1]) * v[None, :, None]).reshape(-1, 3)
                yield self.idx(P[:, 0]), self.idx(P[:, 1]), P[:, 2]

    def close(self):
        """Fill pinholes left by rasterisation."""
        P = np.pad(self.rock, 1, constant_values=NONE)
        nb = np.stack([P[1:-1, :-2], P[1:-1, 2:], P[:-2, 1:-1], P[2:, 1:-1]])
        hole = (self.rock <= NONE) & ((nb > NONE).sum(0) >= 3)
        self.rock[hole] = np.where(nb > NONE, nb, 0).sum(0)[hole] / (nb > NONE).sum(0)[hole]

    def idx(self, v):
        return np.clip(((np.asarray(v) + self.half) / self.cell).astype(int), 0, self.n - 1)

    def rock_at(self, x, y):
        return self.rock[self.idx(y), self.idx(x)]

    def surface(self, x, y):
        return np.maximum(self.terrain(x, y), self.rock_at(x, y))

    def depth(self, x, y):
        return self.water - float(self.surface(x, y))

    def normal(self, x, y, e=0.4):
        gx = (float(self.surface(x + e, y)) - float(self.surface(x - e, y))) / (2 * e)
        gy = (float(self.surface(x, y + e)) - float(self.surface(x, y - e))) / (2 * e)
        n = np.array([-gx, -gy, 1.0])
        return n / np.linalg.norm(n)

    # ------------------------------------------------------------ occupancy
    def _cells(self, x, y, r):
        for i in range(int(math.floor((x - r) / 2)), int(math.floor((x + r) / 2)) + 1):
            for j in range(int(math.floor((y - r) / 2)), int(math.floor((y + r) / 2)) + 1):
                yield i, j

    def free(self, x, y, r):
        return all(math.hypot(x - a, y - b) >= r + q for c in self._cells(x, y, r + 2) for a, b, q in self.taken.get(c, ()))

    def reserve(self, x, y, r):
        self.taken.setdefault((int(math.floor(x / 2)), int(math.floor(y / 2))), []).append((x, y, r))

    def _no(self, why):
        self.rejected[why] = self.rejected.get(why, 0) + 1
        return None

    # ------------------------------------------------------------ placement
    def place(self, mesh, x, y, s=1.0, palette=None, yaw=None, on_rock=False, align=None, space=0.85, pad=0.05):
        k = self.kit[mesh]
        soft = k["family"] == "Seaweed"
        H, R, foot = k["max"][2] * s, k["radius"] * s, max(0.08, k["foot"] * s)
        if not self.allowed(x, y):
            return self._no("reserved")
        g, r = float(self.terrain(x, y)), float(self.rock_at(x, y))
        rocky = r > g + 0.02
        if rocky != on_rock:
            return self._no("substrate")
        z = r if rocky else g
        top = self.limit(x, y)
        if z + H > top:
            s2 = s * (top - z) / H
            if s2 < s * 0.7:
                return self._no("shallow")
            H, R, foot, s = H * s2 / s, R * s2 / s, foot * s2 / s, s2
        occ = R * space
        if not self.free(x, y, occ):
            return self._no("crowded")
        nrm = self.normal(x, y, max(0.3, foot))
        if nrm[2] < (0.7 if rocky else 0.75):
            return self._no("steep")
        if align is None:
            align = 0.25 if soft and H > 0.7 else 0.5 if H > 0.8 else 0.9
        up = nrm * [align, align, 1]
        up /= np.linalg.norm(up)
        yaw = self.rng.uniform(0, math.tau) if yaw is None else yaw
        f = np.array([math.cos(yaw), math.sin(yaw), 0.0])
        f -= up * f.dot(up)
        f /= np.linalg.norm(f)
        M = np.stack([f, np.cross(up, f), up], 1)
        L = self.samples[mesh] * s
        W = L @ M.T + [x, y, z]
        # Seat the footprint: lower the instance until no base point floats.
        a = np.linspace(0, math.tau, 10, endpoint=False)
        ring = (np.stack([np.cos(a), np.sin(a), np.zeros(10)], 1) * foot * 0.8) @ M.T + [x, y, z]
        gap = ring[:, 2] - self.surface(ring[:, 0], ring[:, 1])
        drop = max(0.0, float(gap.max()))
        if drop > max(0.12, (0.7 if rocky else 0.45) * foot) or -gap.min() > max(0.15, 0.6 * H):
            return self._no("uneven")
        sink = drop + 0.02 + 0.02 * s
        W[:, 2] -= sink
        z -= sink
        rk = self.rock_at(W[:, 0], W[:, 1])
        if rocky:
            body = L[:, 2] > max(0.08, 0.25 * H)
            if (rk[body] > W[body, 2] + 0.03).any():
                return self._no("clip")
        else:
            if (rk > W[:, 2] - pad).any() or (rk > g + 0.02)[L[:, 2] < 0.3].any():
                return self._no("clip")
            if soft and pad > 0.1:
                b = np.linspace(0, math.tau, 12, endpoint=False)
                if (self.rock_at(x + np.cos(b) * (R + pad), y + np.sin(b) * (R + pad)) > g + 0.1).any():
                    return self._no("clip")
        self.reserve(x, y, occ)
        pal = palette or k["palette"]
        self.out.append((mesh, pal, [round(float(v), 4) for v in (x * 100, -y * 100, z * 100, f[0], -f[1], f[2], up[0], -up[1], up[2], s)]))
        rec = dict(mesh=mesh, pal=pal, p=(x, y, z), s=s, rock=rocky, top=z + H)
        self.placed.append(rec)
        return rec

    def group(self, mix, x, y, n, r, srange, palette=None, stretch=1.5, **kw):
        """Uneven elongated group. Members shrink toward the edge."""
        a = self.rng.uniform(0, math.pi)
        made = []
        for _ in range(n * 4):
            if len(made) >= n:
                break
            u, v = self.rng.normal(0, r * 0.5) * stretch, self.rng.normal(0, r * 0.5) / stretch
            px, py = x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a)
            q = min(1.0, math.hypot(u, v) / (r * 1.3))
            s = (srange[1] + (srange[0] - srange[1]) * q) * self.rng.uniform(0.9, 1.1)
            m = mix[self.rng.integers(len(mix))]
            rec = self.place(m, px, py, s, palette(m) if callable(palette) else palette, **kw)
            if rec:
                made.append(rec)
        return made

    def crevice(self, owner, dmin=1.0, dmax=5.0):
        """Find the deepest notch on one rock with open water above it."""
        jj, ii = np.nonzero(self.owner == owner)
        if not len(jj):
            return None
        j0, i0 = max(jj.min() - 8, 0), max(ii.min() - 8, 0)
        sl = (slice(j0, jj.max() + 9), slice(i0, ii.max() + 9))
        R = self.rock[sl].astype(float)
        Y, X = np.mgrid[sl]
        X, Y = (X + 0.5) * self.cell - self.half, (Y + 0.5) * self.cell - self.half
        G = self.terrain(X, Y)
        S = np.maximum(R, G)
        best, score = None, 0.12
        k = 3
        for j, i in zip(*np.nonzero((self.owner[sl] == owner) & (R > G + 0.15))):
            if not (k <= j < S.shape[0] - k and k <= i < S.shape[1] - k):
                continue
            h = S[j, i]
            if not dmin <= self.water - h <= dmax:
                continue
            # A notch has higher rock on two opposite sides.
            opp = max(min(S[j + dj, i + di], S[j - dj, i - di]) for dj, di in ((0, k), (k, 0), (k, k), (k, -k), (0, 2), (2, 0))) - h
            if score < opp < 0.9 and h - max(S[j - 1:j + 2, i - 1:i + 2].max(), h) > -0.5:
                score, best = opp, (float(X[j, i]), float(Y[j, i]), float(h), float(opp))
        return best

    def instances(self):
        out = {}
        for m, p, row in self.out:
            out.setdefault(m + "|" + p, []).append(row)
        return out

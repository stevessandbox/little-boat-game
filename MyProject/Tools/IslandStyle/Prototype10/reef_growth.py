"""Organic, layered growth on top of the Prototype 09 `Seabed`.

A `Patch` is an irregular region grown along a wandering spine with side
branches. Inside it, `colonies` places tight knots of one species, and `fringe`
scatters stragglers beyond the ragged edge. Independent of any one island.
Layout space, metres, Z up.
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
sys.path.append(str(Path(__file__).resolve().parent.parent / "Prototype09"))
from seabed_scatter import NONE, Seabed, fbm, ss  # noqa: E402,F401


def blur(A, r):
    """Separable box blur, applied twice."""
    for _ in range(2):
        for ax in (0, 1):
            P = np.pad(A, [(r + 1, r) if a == ax else (0, 0) for a in (0, 1)], mode="edge")
            c = np.cumsum(P, axis=ax, dtype=np.float64)
            A = (np.take(c, range(2 * r + 1, c.shape[ax]), ax) - np.take(c, range(0, c.shape[ax] - 2 * r - 1), ax)) / (2 * r + 1)
    return A.astype(np.float32)


class Reef(Seabed):
    """Seabed with per-instance proportions, lean and variable overlap."""

    def prepare(self):
        a = (np.arange(self.n) + 0.5) * self.cell - self.half
        X, Y = np.meshgrid(a, a)
        self.ground = self.terrain(X, Y).astype(np.float32)
        self.surf = np.maximum(self.ground, self.rock)
        self.solid = self.rock > self.ground + 0.02
        # Positive in hollows: surface lies below its surroundings.
        self.hollow = blur(self.surf, 5) - self.surf
        self.near = blur(self.solid.astype(np.float32), 8)
        self.fields = [fbm(X, Y, s, 300 + i * 7).astype(np.float32) for i, s in enumerate((7.0, 2.2, 14.0))]
        self.blocked = []

    def field(self, k, x, y):
        return self.fields[k][self.idx(y), self.idx(x)]

    def at(self, A, x, y):
        return A[self.idx(y), self.idx(x)]

    def block(self, x, y, r):
        """Hard exclusion, unaffected by overlap settings."""
        self.blocked.append((x, y, r))

    def place(self, mesh, x, y, s=1.0, palette=None, yaw=None, on_rock=False, align=None, space=0.85, pad=0.05,
              stretch=1.0, lean=None, shrink=0.7):
        """As Seabed.place. `stretch` scales height separately, `lean` is an
        (x, y) tilt added to the up axis, `space` below 0.7 lets crowns overlap."""
        k = self.kit[mesh]
        soft = k["family"] == "Seaweed"
        H, R, foot = k["max"][2] * s * stretch, k["radius"] * s, max(0.08, k["foot"] * s)
        if not self.allowed(x, y) or any(math.hypot(x - a, y - b) < q + R * 0.6 for a, b, q in self.blocked):
            return self._no("reserved")
        g, r = float(self.terrain(x, y)), float(self.rock_at(x, y))
        rocky = r > g + 0.02
        if rocky != on_rock:
            return self._no("substrate")
        z = r if rocky else g
        top = self.limit(x, y)
        if z + H > top:
            f2 = (top - z) / H
            if f2 < shrink:
                return self._no("shallow")
            H, R, foot, s = H * f2, R * f2, foot * f2, s * f2
        # Bases never coincide even when crowns overlap.
        occ = max(R * space, min(foot, R) * 0.75)
        if not self.free(x, y, occ):
            return self._no("crowded")
        nrm = self.normal(x, y, max(0.3, min(foot, 0.5)))
        if nrm[2] < (0.62 if rocky else 0.75):
            return self._no("steep")
        if align is None:
            align = 0.25 if soft and H > 0.7 else 0.5 if H > 0.8 else 0.9
        up = nrm * [align, align, 1]
        if lean is not None:
            up = up + [lean[0], lean[1], 0]
        up /= np.linalg.norm(up)
        yaw = self.rng.uniform(0, math.tau) if yaw is None else yaw
        f = np.array([math.cos(yaw), math.sin(yaw), 0.0])
        f -= up * f.dot(up)
        f /= np.linalg.norm(f)
        M = np.stack([f, np.cross(up, f), up], 1)
        L = self.samples[mesh] * [s, s, s * stretch]
        W = L @ M.T + [x, y, z]
        a = np.linspace(0, math.tau, 10, endpoint=False)
        ring = (np.stack([np.cos(a), np.sin(a), np.zeros(10)], 1) * foot * 0.8) @ M.T + [x, y, z]
        gap = ring[:, 2] - self.surface(ring[:, 0], ring[:, 1])
        drop = max(0.0, float(gap.max()))
        if drop > max(0.12, (0.8 if rocky else 0.45) * foot) or -gap.min() > max(0.15, 0.6 * H):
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
        self.out.append((mesh, pal, [round(float(v), 4) for v in (x * 100, -y * 100, z * 100, f[0], -f[1], f[2], up[0], -up[1], up[2], s, s * stretch)]))
        rec = dict(mesh=mesh, pal=pal, p=(x, y, z), s=s, sz=s * stretch, rock=rocky, top=z + H, r=R)
        self.placed.append(rec)
        return rec

    # ------------------------------------------------------------ helpers
    def pick(self, seq):
        return seq[self.rng.integers(len(seq))]

    def size(self, lo, hi, skew=1.6):
        """Skewed toward small, with the occasional large specimen."""
        return lo + (hi - lo) * self.rng.random() ** skew

    def tilt(self, amount, toward=None):
        a = self.rng.uniform(0, math.tau) if toward is None else toward + self.rng.normal(0, 0.5)
        m = amount * self.rng.uniform(0.3, 1.0)
        return (math.cos(a) * m, math.sin(a) * m)

    def knot(self, mix, x, y, n, spread, srange, palette=None, space=(0.45, 0.8), lean=0.0, stretch=(1, 1), drift=None, **kw):
        """One tight colony. Members bud off earlier members, so the outline
        grows unevenly. `mix` may be a single mesh."""
        mix = [mix] if isinstance(mix, str) else mix
        made, seeds = [], [(x, y)]
        heading = self.rng.uniform(0, math.tau)
        for _ in range(n * 5):
            if len(made) >= n:
                break
            px, py = seeds[self.rng.integers(len(seeds))] if made else (x, y)
            if made or _:
                a = heading + self.rng.normal(0, 1.3) if self.rng.random() < 0.6 else self.rng.uniform(0, math.tau)
                d = spread * self.rng.uniform(0.5, 1.5)
                px, py = px + math.cos(a) * d, py + math.sin(a) * d
            m = self.pick(mix)
            s = self.size(*srange) * (1.15 if not made else 1.0)
            rec = self.place(m, px, py, s, palette(m, px, py) if callable(palette) else palette,
                             space=self.rng.uniform(*space), lean=self.tilt(lean, drift) if lean else None,
                             stretch=self.rng.uniform(*stretch), **kw)
            if rec:
                made.append(rec)
                seeds.append((px, py))
        return made

    def rock_sites(self, owner, reach=2.4):
        """Candidate points around one rock: (base points with outward angle,
        hollow points on the rock, all points on the rock)."""
        jj, ii = np.nonzero((self.owner == owner) & self.solid)
        if not len(jj):
            return None
        m = int(reach / self.cell) + 2
        j0, i0 = max(jj.min() - m, 0), max(ii.min() - m, 0)
        sl = (slice(j0, jj.max() + m), slice(i0, ii.max() + m))
        own = (self.owner[sl] == owner) & self.solid[sl]
        near = blur(own.astype(np.float32), int(reach / self.cell / 1.6))
        gy, gx = np.gradient(near)
        Y, X = np.mgrid[sl]
        X, Y = (X + 0.5) * self.cell - self.half, (Y + 0.5) * self.cell - self.half
        base = (~self.solid[sl]) & (near > 0.04) & (near < 0.45)
        top = own & (self.surf[sl] < self.water - 0.7)
        hol = top & (self.hollow[sl] > 0.06)
        return dict(base=np.stack([X[base], Y[base], np.arctan2(-gy[base], -gx[base]), near[base]], 1),
                    hollow=np.stack([X[hol], Y[hol]], 1), top=np.stack([X[top], Y[top]], 1),
                    centre=(float(X[own].mean()), float(Y[own].mean())))


class Patch:
    """Irregular growth region. `density(x, y)` is 1 in the core, 0 outside."""

    def __init__(self, reef, x, y, length, width, heading=None, branches=None, wander=0.5):
        self.B, rng = reef, reef.rng
        self.c = (x, y)
        h = rng.uniform(0, math.tau) if heading is None else heading
        self.heading = h
        self.nodes = []   # x, y, radius
        steps = max(3, int(length / (width * 0.6)))
        # Grow both ways from the centre so the anchor stays inside.
        spine = []
        for sign in (1, -1):
            px, py, a = x, y, h + (0 if sign > 0 else math.pi)
            run = length * rng.uniform(0.35, 0.65) / 2
            n = max(2, steps // 2)
            for i in range(n + (sign > 0)):
                t = i / n
                rad = width * (1 - 0.55 * t) * rng.uniform(0.6, 1.3)
                spine.append((px, py, rad, a))
                a += rng.normal(0, wander * 0.6)
                px, py = px + math.cos(a) * run / n, py + math.sin(a) * run / n
        self.nodes += [s[:3] for s in spine]
        for _ in range(rng.integers(1, 4) if branches is None else branches):
            px, py, rad, a = spine[rng.integers(len(spine))]
            a += rng.choice([-1, 1]) * rng.uniform(0.7, 1.5)
            for i in range(rng.integers(2, 5)):
                a += rng.normal(0, 0.35)
                rad *= 0.82
                px, py = px + math.cos(a) * rad * 0.9, py + math.sin(a) * rad * 0.9
                self.nodes.append((px, py, rad))
        self.N = np.array(self.nodes)
        self.width = width
        self.lo = self.N[:, :2].min(0) - width * 2.2
        self.hi = self.N[:, :2].max(0) + width * 2.2

    def density(self, x, y):
        x, y = np.asarray(x, float), np.asarray(y, float)
        d = np.hypot(x[..., None] - self.N[:, 0], y[..., None] - self.N[:, 1]) / self.N[:, 2]
        q = d.min(-1) + 0.55 * self.B.field(0, x, y) + 0.35 * self.B.field(1, x, y)
        return 1 - ss(0.35, 1.15, q)

    def sample(self, n, lo=0.3, hi=1.01, weighted=True):
        """Up to n points whose density lies in [lo, hi)."""
        P = self.B.rng.uniform(self.lo, self.hi, (max(400, n * 60), 2))
        d = self.density(P[:, 0], P[:, 1])
        ok = (d >= lo) & (d < hi)
        if weighted:
            ok &= self.B.rng.random(len(d)) < d + 0.15
        return [(float(p[0]), float(p[1]), float(v)) for p, v in zip(P[ok][:n], d[ok][:n])]

    def area(self):
        xs, ys = np.meshgrid(np.arange(self.lo[0], self.hi[0], 0.5), np.arange(self.lo[1], self.hi[1], 0.5))
        return float((self.density(xs, ys) > 0.3).sum() * 0.25)

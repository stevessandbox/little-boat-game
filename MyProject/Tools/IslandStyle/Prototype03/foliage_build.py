"""Vegetation meshes for Prototype 03, mapped onto the shared foliage atlas.

Pure numpy. Each builder returns vertices, triangles, UVs, custom normals and
tint colours. Canopy cards carry outward clump normals so crowns shade softly.
"""
import math

import numpy as np

# Must match ATLAS in make_textures.py.
_ORDER = ("canopy canopy2 canopy3 blossom palm fern broad banana "
          "petal grass bark core vine cover palmbark solid").split()
ATLAS = {k: (i % 4, i // 4) for i, k in enumerate(_ORDER)}

UP = np.array([0.0, 0.0, 1.0])


def nz(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v) + 1e-9)


def cell_uv(cell, u, v, inset=0.02):
    cx, cy = ATLAS[cell]
    u = inset + (1 - 2 * inset) * np.asarray(u)
    v = inset + (1 - 2 * inset) * np.asarray(v)
    return np.stack([(cx + u) / 4, (3 - cy + v) / 4], -1)


def frame(d, ref=UP):
    d = nz(d)
    s = np.cross(d, ref)
    if np.linalg.norm(s) < 1e-3:
        s = np.cross(d, [1.0, 0, 0])
    s = nz(s)
    return s, np.cross(s, d)


def spline(pts, n):
    """Catmull-Rom resample."""
    p = np.asarray(pts, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    segs = len(p) - 3
    for t in np.linspace(0, segs, n):
        i = min(int(t), segs - 1)
        f = t - i
        a, b, c, d = p[i:i + 4]
        out.append(0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3))
    return np.array(out)


class Mesh:
    def __init__(self, seed):
        self.v, self.t, self.uv, self.n, self.c = [], [], [], [], []
        self.count = 0
        self.rng = np.random.default_rng(seed)

    def grid(self, P, UV, N, C):
        """P: (rows, cols, 3)."""
        r, c = P.shape[:2]
        i, j = np.meshgrid(np.arange(r - 1), np.arange(c - 1), indexing="ij")
        a = (i * c + j).ravel() + self.count
        self.t.append(np.concatenate([np.stack([a, a + 1, a + c + 1], 1), np.stack([a, a + c + 1, a + c], 1)]))
        self.v.append(P.reshape(-1, 3))
        self.uv.append(UV.reshape(-1, 2))
        self.n.append(N.reshape(-1, 3))
        self.c.append(np.broadcast_to(np.asarray(C, float), P.shape).reshape(-1, 3))
        self.count += r * c

    def tube(self, pts, radii, sides=8, cell="bark", tint=(1, 1, 1), flute=0.0, seg=3):
        pts = np.asarray(pts, float)
        radii = np.asarray(radii, float)
        ang = np.linspace(0, math.tau, sides + 1)
        s, _ = frame(pts[1] - pts[0])
        P, N = [], []
        ph = self.rng.uniform(0, 6)
        for i, p in enumerate(pts):
            d = nz(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)])
            s = nz(s - d * s.dot(d))
            b = np.cross(d, s)
            dirs = np.cos(ang)[:, None] * s + np.sin(ang)[:, None] * b
            fl = flute[i] if np.ndim(flute) else flute
            rr = radii[i] * (1 + fl * np.sin(ang * 5 + ph + i * 0.25))
            P.append(p + dirs * rr[:, None])
            N.append(dirs)
        P, N = np.array(P), np.array(N)
        # Split along the length so the bark cell repeats without leaving its tile.
        k = 0
        while k < len(pts) - 1:
            e = min(len(pts) - 1, k + seg)
            m = e - k + 1
            u, v = np.meshgrid(np.linspace(0, 1, sides + 1), np.linspace(0, 1, m))
            shade = np.linspace(0.75, 1.0, len(pts))[k:e + 1, None, None]
            self.grid(P[k:e + 1], cell_uv(cell, u, v, 0.04), N[k:e + 1], np.array(tint) * shade)
            k = e

    def card(self, c, normal, size, cell, tint, shade_n=None, fold=0.18):
        """Folded 3x3 leaf-cluster card."""
        normal = nz(normal)
        s, b = frame(normal, nz(self.rng.normal(size=3)))
        g = np.linspace(-1, 1, 3)
        x, y = np.meshgrid(g, g)
        bulge = (1 - (x ** 2 + y ** 2) * 0.5) * fold * size
        P = c + (x[..., None] * s + y[..., None] * b) * size * 0.5 + bulge[..., None] * normal
        N = shade_n(P.reshape(-1, 3)).reshape(3, 3, 3) if shade_n else np.broadcast_to(normal, P.shape)
        self.grid(P, cell_uv(cell, x * 0.5 + 0.5, y * 0.5 + 0.5), N, tint)

    def blade(self, base, heading, length, width, rise, droop, cell, tint=(1, 1, 1), segs=6, fold=0.15, twist=0.0):
        """Arched leaf or frond. rise is the launch angle, droop the bend."""
        h = np.array([math.cos(heading), math.sin(heading), 0])
        side = np.array([-h[1], h[0], 0])
        p = np.asarray(base, float).copy()
        P, N, C = [], [], []
        for i in range(segs + 1):
            t = i / segs
            a = rise - droop * t
            d = h * math.cos(a) + UP * math.sin(a)
            n = np.cross(d, side)
            tw = twist * t
            sd = side * math.cos(tw) + n * math.sin(tw)
            nn = np.cross(d, sd)
            w = width * 0.5
            P.append([p - sd * w - nn * fold * w, p, p + sd * w - nn * fold * w])
            N.append([nz(nn - sd * 0.3 + UP * 0.5), nz(nn + UP * 0.5), nz(nn + sd * 0.3 + UP * 0.5)])
            C.append([np.array(tint) * (0.6 + 0.4 * min(1, t * 1.6))] * 3)
            p = p + d * length / segs
        u, v = np.meshgrid([0, 0.5, 1], np.linspace(0, 1, segs + 1))
        self.grid(np.array(P), cell_uv(cell, u, v), np.array(N), np.array(C))

    def blob(self, c, r, cell="core", tint=(1, 1, 1), nu=10, nv=6, lump=0.12):
        th, ph = np.meshgrid(np.linspace(0, math.tau, nu + 1), np.linspace(-math.pi / 2, math.pi / 2, nv + 1))
        D = np.stack([np.cos(ph) * np.cos(th), np.cos(ph) * np.sin(th), np.sin(ph)], -1)
        k = self.rng.uniform(0, 6)
        L = 1 + lump * np.sin(th * 3 + k) * np.cos(ph * 2 + k)
        P = c + D * np.asarray(r) * L[..., None]
        self.grid(P, cell_uv(cell, th / math.tau, ph / math.pi + 0.5, 0.05), D, tint)

    def clump(self, c, r, cells, crown_c=None, density=1.0, card=None, flat=0.72, tint=(1, 1, 1)):
        c = np.asarray(c, float)
        R = np.array([r, r, r * flat])
        crown_c = c if crown_c is None else np.asarray(crown_c)
        self.blob(c, R * 0.66, tint=np.array(tint) * 0.9)

        def shade(P):
            a = P - c
            a /= np.linalg.norm(a, axis=1, keepdims=True) + 1e-9
            b = P - crown_c
            b /= np.linalg.norm(b, axis=1, keepdims=True) + 1e-9
            n = a * 0.65 + b * 0.35 + UP * 0.25
            return n / np.linalg.norm(n, axis=1, keepdims=True)

        size = card or r * 0.95
        n = int(30 * density * (r * 0.95 / size) ** 1.4)
        for i in range(n):
            z = 1 - 1.6 * (i + 0.5) / n
            a = i * 2.39996 + self.rng.uniform(-0.3, 0.3)
            q = math.sqrt(max(0, 1 - z * z))
            d = np.array([q * math.cos(a), q * math.sin(a), z])
            p = c + d * R * self.rng.uniform(0.78, 0.98)
            light = 0.62 + 0.38 * (z * 0.5 + 0.5)
            jit = self.rng.uniform(0.9, 1.05)
            col = np.minimum(1, np.array(tint) * light * jit)
            nrm = nz(d + self.rng.normal(size=3) * 0.5 + UP * 0.25)
            self.card(p, nrm, size * self.rng.uniform(0.85, 1.15), cells[self.rng.integers(len(cells))], col, shade)

    def flower(self, c, normal, R, col, petals=5):
        normal = nz(normal)
        s, b = frame(normal)
        for i in range(petals):
            a = i * math.tau / petals
            d = s * math.cos(a) + b * math.sin(a)
            w = np.cross(normal, d)
            t = np.linspace(0, 1, 4)[:, None, None]
            x = np.array([-1, 0, 1])[None, :, None]
            lift = R * (0.35 * t ** 1.5 - 0.25 * t ** 3) + 0.08 * R * x ** 2
            P = c + d * R * t + w * x * R * 0.62 + normal * lift
            u, v = np.meshgrid([0, 0.5, 1], np.linspace(0, 1, 4))
            self.grid(P, cell_uv("petal", u, v), np.broadcast_to(nz(normal + d * 0.3), P.shape), col)
        self.blob(c + normal * R * 0.12, (R * 0.16,) * 3, "solid", (1.0, 0.65, 0.08), 6, 4, 0)

    def arrays(self):
        return (np.concatenate(self.v), np.concatenate(self.t), np.concatenate(self.uv),
                np.concatenate(self.n), np.concatenate(self.c))


def limb(m, start, d, length, r0, r1, bend=0.3, n=7, sides=8):
    d = nz(d)
    wob = m.rng.normal(size=3) * 0.2
    pts = [np.asarray(start, float)]
    for i in range(n):
        t = (i + 1) / n
        dd = nz(d + UP * bend * (t - 0.3) + wob * math.sin(t * 5))
        pts.append(pts[-1] + dd * length / n)
    pts = np.array(pts)
    m.tube(pts, np.linspace(r0, r1, n + 1), sides)
    return pts


def tree(seed, trunk_h, trunk_r, spread, limbs, clump_r, cells, lift=0.5, roots=6, vines=0, card=None, lean=0.6):
    m = Mesh(seed)
    rng = m.rng
    la = rng.uniform(0, 6)
    L = np.array([math.cos(la), math.sin(la), 0]) * lean
    S = np.array([-L[1], L[0], 0])
    ctrl = [np.array([0, 0, -0.8]), L * 0.1 - S * 0.3 + UP * trunk_h * 0.3, L * 0.8 + S * 0.5 + UP * trunk_h * 0.65, L + UP * trunk_h]
    pts = spline(ctrl, 13)
    t = np.linspace(0, 1, 13)
    rad = trunk_r * (1.05 - 0.3 * t) * (1 + 0.8 * np.exp(-t * 6)) * (1 + 0.06 * np.sin(t * 14))
    m.tube(pts, rad, 16, flute=0.12 + 0.25 * np.exp(-t * 5))
    for i in range(roots):
        a = i * math.tau / roots + rng.uniform(-0.3, 0.3)
        h = np.array([math.cos(a), math.sin(a), 0])
        sd = np.array([-h[1], h[0], 0]) * rng.uniform(-0.6, 0.6)
        reach = trunk_r * rng.uniform(3.0, 4.8)
        rp = spline([h * trunk_r * 0.3 + UP * trunk_r * 1.6, h * trunk_r * 1.4 + UP * trunk_r * 0.5,
                     h * reach * 0.65 + sd * trunk_r + UP * 0.12, h * reach + sd * trunk_r * 1.5 - UP * 0.35], 9)
        m.tube(rp, np.linspace(trunk_r * 0.5, trunk_r * 0.08, 9), 8)
    top = pts[-1]
    crown = top + UP * spread * 0.25
    clumps = []
    for i in range(limbs):
        a = i * math.tau / limbs + rng.uniform(-0.4, 0.4)
        h = np.array([math.cos(a), math.sin(a), 0])
        start = pts[-1 - (i * 2) % 5]
        ln = spread * rng.uniform(0.65, 1.1)
        lf = lift + (0.35 if i % 2 else -0.15) + rng.uniform(-0.1, 0.15)
        br = limb(m, start - UP * 0.3, h + UP * lf, ln, trunk_r * 0.62, trunk_r * 0.16, 0.45, 9, 10)
        clumps.append((br[-1] + UP * clump_r * 0.4, clump_r * rng.uniform(0.85, 1.2)))
        for k, sgn in ((5, 1), (6, -1)):
            b = a + sgn * rng.uniform(0.6, 1.1)
            sd = np.array([math.cos(b), math.sin(b), lf + rng.uniform(0.0, 0.5)])
            sub = limb(m, br[k], sd, ln * rng.uniform(0.4, 0.6), trunk_r * 0.28, trunk_r * 0.08, 0.4, 5, 6)
            clumps.append((sub[-1] + UP * clump_r * 0.35, clump_r * rng.uniform(0.65, 0.95)))
        if vines and rng.random() < vines:
            p = br[5]
            w = np.array([-h[1], h[0], 0]) * 0.6
            drop = UP * rng.uniform(1.8, 3.0)
            P = np.array([[p - w, p + w], [p - w - drop, p + w - drop]])
            m.grid(P, cell_uv("vine", [[0, 1], [0, 1]], [[1, 1], [0, 0]]), np.broadcast_to(h, P.shape), (0.85, 0.85, 0.85))
    for i in range(2):
        a = rng.uniform(0, 6)
        br = limb(m, top - UP * 0.3, np.array([math.cos(a) * 0.5, math.sin(a) * 0.5, 1]), spread * 0.6, trunk_r * 0.45, trunk_r * 0.12)
        clumps.append((br[-1] + UP * 0.4, clump_r * 1.15))
    for c, r in clumps:
        m.clump(c, r, cells, crown - UP * 2, card=card, flat=0.68)
    return m


def palm(seed, height=8.5, lean=2.2):
    m = Mesh(seed)
    rng = m.rng
    pts = spline([(0, 0, -0.5), (lean * 0.15, 0, height * 0.3), (lean * 0.6, 0.2, height * 0.7), (lean, 0.2, height)], 17)
    t = np.linspace(0, 1, 17)
    m.tube(pts, 0.30 * (1 - 0.35 * t) * (1 + 0.6 * np.exp(-t * 10)), 10, "palmbark", seg=2)
    top = pts[-1]
    for i in range(13):
        a = i * 2.4
        tier = i / 12
        m.blade(top, a + rng.uniform(-0.2, 0.2), rng.uniform(4.0, 4.8) * (0.8 + 0.25 * tier), 2.0,
                1.15 - 0.85 * tier, 1.3 + 0.4 * tier, "palm", (1, 1, 0.95) if i % 2 else (0.9, 1, 0.9), 8, 0.35, rng.uniform(-0.3, 0.3))
    for i in range(4):
        a = i * 1.6
        m.blob(top + np.array([math.cos(a) * 0.3, math.sin(a) * 0.3, -0.35]), (0.2, 0.2, 0.22), "solid", (0.25, 0.16, 0.06), 8, 5, 0)
    return m


def bush(seed, r, cells, n=4):
    m = Mesh(seed)
    for i in range(n):
        a = i * 2.4 + m.rng.uniform(-0.3, 0.3)
        d = 0 if i == 0 else r * m.rng.uniform(0.7, 1.05)
        rr = r * (0.9 if i == 0 else m.rng.uniform(0.55, 0.8))
        c = np.array([math.cos(a) * d, math.sin(a) * d, rr * (0.62 if i == 0 else 0.45)])
        m.clump(c, rr, cells, np.array([0, 0, -0.5 * r]), 0.75, card=rr * 0.85, flat=0.75)
    return m


def rosette(seed, cell, n, length, width, rise, droop, stem=0.0):
    m = Mesh(seed)
    rng = m.rng
    for i in range(n):
        a = i * 2.4 + rng.uniform(-0.2, 0.2)
        k = i / n
        base = np.array([math.cos(a) * 0.08, math.sin(a) * 0.08, -0.02])
        if stem:
            hgt = stem * (1.2 - 0.7 * k) * rng.uniform(0.8, 1.1)
            tip = base + np.array([math.cos(a) * 0.35, math.sin(a) * 0.35, hgt])
            m.tube(spline([base, base + UP * hgt * 0.6, tip], 4), [0.035, 0.03, 0.025, 0.02], 5, "solid", (0.12, 0.22, 0.04))
            base = tip
        g = rng.uniform(0.85, 1.0)
        m.blade(base, a, length * rng.uniform(0.8, 1.15), width * rng.uniform(0.85, 1.1),
                rise - 0.6 * k, droop, cell, (g, 1, g * 0.95), 6, 0.2, rng.uniform(-0.3, 0.3))
    return m


def hibiscus(seed, col):
    m = rosette(seed, "banana", 12, 1.5, 0.9, 1.3, 1.4)
    for i, (x, y, z) in enumerate([(0, 0, 1.35), (0.55, 0.3, 1.05), (-0.45, 0.4, 1.0), (0.05, -0.55, 1.0)]):
        c = np.array([x, y, z])
        m.tube([np.array([0, 0, 0]), c * 0.5 + UP * 0.1, c], [0.04, 0.03, 0.03], 5, "solid", (0.12, 0.22, 0.04))
        m.flower(c, nz(np.array([x, y, 0]) * 1.2 + UP), 0.55 if i == 0 else 0.42, col)
    return m


def small_flowers(seed):
    m = Mesh(seed)
    rng = m.rng
    for i in range(5):
        a = i * 1.3
        m.card(np.array([math.cos(a) * 0.3, math.sin(a) * 0.3, 0.15]), (math.cos(a) * 0.4, math.sin(a) * 0.4, 1), 0.7, "cover", (0.9, 0.9, 0.9))
    for i in range(9):
        a, r = rng.uniform(0, 6.3), rng.uniform(0, 0.55)
        c = np.array([math.cos(a) * r, math.sin(a) * r, rng.uniform(0.3, 0.55)])
        m.tube([c * [0.8, 0.8, 0], c], [0.012, 0.01], 4, "solid", (0.12, 0.22, 0.04))
        m.flower(c, (rng.normal() * 0.3, rng.normal() * 0.3, 1), 0.13, (1, 0.85, 0.75) if i % 3 else (1, 0.6, 0.1))
    return m


def grass(seed, n=7, size=0.8, spread=0.6, tall=1.0, tint=(1, 1, 1)):
    m = Mesh(seed)
    rng = m.rng
    for i in range(n):
        a = i * 2.4
        c = np.array([math.cos(a), math.sin(a), 0]) * spread * math.sqrt(rng.random())
        b = rng.uniform(0, 6.3)
        w = np.array([math.cos(b), math.sin(b), 0]) * size * 0.5
        lean = np.array([-w[1], w[0], 0]) * 0.6 * tall
        h = UP * size * tall * rng.uniform(0.75, 1.2)
        P = np.array([[c - w * 0.6 - UP * 0.05, c + w * 0.6 - UP * 0.05], [c - w + h * 0.5 + lean * 0.3, c + w + h * 0.5 + lean * 0.3], [c - w * 1.3 + h + lean, c + w * 1.3 + h + lean]])
        u, v = np.meshgrid([0, 1], [0, 0.5, 1])
        C = np.array(tint) * np.array([0.55, 0.85, 1.0])[:, None, None]
        m.grid(P, cell_uv("grass", u, v), np.broadcast_to(nz(UP + c * 0.5), P.shape), C)
    return m


def cover(seed):
    m = Mesh(seed)
    for i in range(9):
        a = i * 2.4
        r = 0.25 * i ** 0.8
        c = np.array([math.cos(a) * r, math.sin(a) * r, 0.12 + 0.08 * m.rng.random()])
        m.card(c, (m.rng.normal() * 0.3, m.rng.normal() * 0.3, 1), 1.0, "cover", (0.95, 1, 0.9),
               lambda P: np.broadcast_to(UP, P.shape), 0.25)
    return m


def roots(seed):
    m = Mesh(seed)
    rng = m.rng
    for i in range(4):
        a = -1.0 + i * 0.65 + rng.uniform(-0.2, 0.2)
        h = np.array([math.cos(a), math.sin(a), 0])
        s = np.array([-h[1], h[0], 0]) * rng.choice([-1, 1])
        L = rng.uniform(2.8, 4.5)
        p = spline([-h * 0.4 - UP * 0.3, h * L * 0.2 + UP * 0.22, h * L * 0.45 + s * 0.5 + UP * 0.02,
                    h * L * 0.72 + s * 0.2 + UP * 0.14, h * L + s * 0.7 - UP * 0.25], 12)
        m.tube(p, np.linspace(0.2, 0.04, 12), 8)
        q = spline([p[5], p[5] + h * 0.6 - s * 0.5 + UP * 0.06, p[5] + h * 1.3 - s * 0.9 - UP * 0.2], 6)
        m.tube(q, np.linspace(0.09, 0.03, 6), 6)
    return m


def vine(seed):
    m = Mesh(seed)
    for i in range(2):
        a = i * 1.2
        w = np.array([math.cos(a), math.sin(a), 0]) * 0.7
        o = np.array([0.5 * i - 0.25, 0, 0])
        L = 3.0 - 0.8 * i
        P = np.array([[o - w, o + w], [o - w * 0.8 - UP * L, o + w * 0.8 - UP * L]])
        m.grid(P, cell_uv("vine", [[0, 1], [0, 1]], [[1, 1], [0, 0]]), np.broadcast_to(nz([-w[1], w[0], 0.5]), P.shape), (1, 1, 1))
    return m


G1, G2, G3 = ("canopy", "canopy2"), ("canopy", "canopy3"), ("canopy2", "canopy2", "canopy")
VEG = {
    "SM_TreeHero": lambda: tree(3, 5.0, 1.3, 9.0, 6, 3.3, G1, 0.5, 8, 0.5, 2.5, 1.4),
    "SM_TreeTall": lambda: tree(8, 6.5, 0.8, 6.0, 5, 2.4, G2, 0.7, 6, 0.4, 2.2, 1.4),
    "SM_TreeSpread": lambda: tree(12, 3.6, 0.8, 6.8, 6, 2.9, G3, 0.4, 6, 0.0, 2.4, 1.6),
    "SM_TreeFlower": lambda: tree(21, 3.2, 0.55, 5.0, 5, 1.9, ("blossom", "blossom", "canopy"), 0.5, 5, 0.0, 1.8, 1.0),
    "SM_Palm": lambda: palm(4),
    "SM_PalmB": lambda: palm(9, 6.5, 3.0),
    "SM_BushDense": lambda: bush(1, 1.4, G2, 5),
    "SM_BushOpen": lambda: bush(2, 1.0, G3, 4),
    "SM_BushFlower": lambda: bush(3, 1.1, ("blossom", "canopy"), 4),
    "SM_Broadleaf": lambda: rosette(5, "broad", 11, 1.1, 1.0, 0.9, 1.3, 0.8),
    "SM_Banana": lambda: rosette(6, "banana", 10, 2.4, 1.3, 1.35, 1.5, 0.5),
    "SM_Fern": lambda: rosette(7, "fern", 11, 1.4, 0.75, 1.15, 1.6),
    "SM_Grass": lambda: grass(8, 6, 0.8, 0.5, 0.8),
    "SM_Reed": lambda: grass(10, 7, 1.1, 0.4, 1.5, (0.85, 0.95, 0.8)),
    "SM_GroundCover": lambda: cover(11),
    "SM_Hibiscus": lambda: hibiscus(13, (1.0, 0.16, 0.12)),
    "SM_HibiscusPink": lambda: hibiscus(14, (1.0, 0.38, 0.5)),
    "SM_Flower": lambda: small_flowers(15),
    "SM_Roots": lambda: roots(16),
    "SM_Vine": lambda: vine(17),
}

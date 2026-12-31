"""Reusable stylised underwater kit. Pure numpy, metres, Z up, origin at the
seabed. Every asset extends a little below z = 0 so it seats on uneven ground.

Meshes carry no colour. The same vertex contract serves every family, so any
mesh can be recoloured through a material instance:
  VC.r  gradient: 0 at the base, 1 at tips and rims
  VC.g  openness: 0 deep in a crevice, 1 fully exposed
  VC.b  accent: per-part variation or a secondary marking
  UV    (position across a leaf, 0.5 on solids; sway weight)
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / "Prototype03"), str(HERE.parent / "Prototype06")]
import rock_carve as rc  # noqa: E402
from ground_kit import UP, Kit, disc, heading, nz  # noqa: E402

F = np.float32
ss = rc.smoothstep


def vc(g, ao=1.0, acc=0.5):
    g, ao, acc = np.broadcast_arrays(np.asarray(g, float), np.asarray(ao, float), np.asarray(acc, float))
    return np.stack([g, ao, acc], -1)


# ------------------------------------------------------------------ solids
class Solid:
    """Signed distance volume with per-voxel gradient and accent channels."""

    def __init__(self, lo, hi, v, seed):
        self.lo, self.v = np.array(lo, float) - 3 * v, v
        n = np.ceil((np.array(hi, float) + 3 * v - self.lo) / v).astype(int) + 1
        self.D = np.full(n, 1.0, F)
        self.G = np.zeros(n, F)
        self.A = np.full(n, 0.5, F)
        self.noise = rc.Noise3(seed)
        self.rng = np.random.default_rng(seed)

    def box(self, lo, hi):
        i0 = np.clip(np.floor((np.asarray(lo) - self.lo) / self.v).astype(int), 0, self.D.shape)
        i1 = np.clip(np.ceil((np.asarray(hi) - self.lo) / self.v).astype(int) + 1, i0, self.D.shape)
        sl = tuple(slice(a, b) for a, b in zip(i0, i1))
        ax = [(self.lo[k] + np.arange(i0[k], i1[k]) * self.v).astype(F) for k in range(3)]
        return (sl,) + tuple(np.meshgrid(*ax, indexing="ij"))

    def put(self, sl, d, k, g, a):
        old = self.D[sl]
        w = np.clip(0.5 + 0.5 * (old - d) / max(k, self.v), 0, 1)
        self.G[sl] = self.G[sl] * (1 - w) + g * w
        self.A[sl] = self.A[sl] * (1 - w) + a * w
        self.D[sl] = rc.smin(old, d, k)

    def cut(self, sl, d, k, g=0.0):
        old = self.D[sl]
        w = np.clip(0.5 + 0.5 * (d + old) / max(k, self.v), 0, 1) * (d < k)
        self.G[sl] = self.G[sl] * (1 - w) + g * w
        self.D[sl] = rc.smax(old, -d, k)

    def cap(self, a, b, ra, rb, k=0.03, g=(0.5, 0.5), acc=0.5, carve=False):
        a, b = np.asarray(a, F), np.asarray(b, F)
        m = max(ra, rb) + k + 2 * self.v
        sl, X, Y, Z = self.box(np.minimum(a, b) - m, np.maximum(a, b) + m)
        e = b - a
        t = np.clip(((X - a[0]) * e[0] + (Y - a[1]) * e[1] + (Z - a[2]) * e[2]) / (e @ e + 1e-9), 0, 1)
        d = np.sqrt((X - a[0] - t * e[0]) ** 2 + (Y - a[1] - t * e[1]) ** 2 + (Z - a[2] - t * e[2]) ** 2) - (ra + (rb - ra) * t)
        if carve:
            self.cut(sl, d, k, g[0])
        else:
            self.put(sl, d, k, g[0] + (g[1] - g[0]) * t, acc)

    def ball(self, c, r, k=0.03, g=(0.2, 0.8), acc=0.5, carve=False):
        c, r = np.asarray(c, F), np.broadcast_to(np.asarray(r, F), 3)
        m = r + k + 2 * self.v
        sl, X, Y, Z = self.box(c - m, c + m)
        q = np.sqrt(((X - c[0]) / r[0]) ** 2 + ((Y - c[1]) / r[1]) ** 2 + ((Z - c[2]) / r[2]) ** 2)
        d = (q - 1) * r.min()
        if carve:
            self.cut(sl, d, k, g[0])
        else:
            self.put(sl, d, k, g[0] + (g[1] - g[0]) * np.clip((Z - c[2]) / r[2] * 0.6 + 0.4, 0, 1), acc)

    def path(self, P, R, G, k=0.03, acc=0.5):
        for i in range(len(P) - 1):
            self.cap(P[i], P[i + 1], R[i], R[i + 1], k, (G[i], G[i + 1]), acc)

    def grid(self):
        hi = self.lo + (np.array(self.D.shape) - 1) * self.v
        return self.box(self.lo, hi)[1:]

    def displace(self, amp, size):
        X, Y, Z = self.grid()
        near = np.abs(self.D) < amp * 3 + self.v * 2
        n = self.noise(X[near] / size + 5.3, Y[near] / size, Z[near] / size)
        self.D[near] += n * amp
        return n

    def mesh(self, floor=-0.12, reach=0.12):
        X, Y, Z = self.grid()
        self.D = np.maximum(self.D, floor - Z)
        for ax in range(3):
            for i in (0, -1):
                sl = [slice(None)] * 3
                sl[ax] = i
                self.D[tuple(sl)] = 1.0
        V, Q = rc.surface_nets(self.D, self.lo, self.v)
        T = np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])
        gr = np.gradient(self.D)
        N = nz(np.stack([rc.sample(c, self.lo, self.v, V) for c in gr], 1))
        # Drop faces buried well below the seabed.
        T = T[(V[T][:, :, 2] > floor + self.v * 1.5).any(1)]
        occ = np.clip((self.D < 0).astype(F), 0, 1)
        B = rc.blur(occ, max(1, int(reach / self.v / 1.5)))
        o = rc.sample(B, self.lo, self.v, V + N * reach * 0.5)
        ao = np.clip(1.25 - o * 2.2, 0, 1) * (0.55 + 0.45 * ss(-0.02, reach * 1.5, V[:, 2]))
        C = vc(rc.sample(self.G, self.lo, self.v, V), ao, rc.sample(self.A, self.lo, self.v, V))
        k = Kit(0)
        used, inv = np.unique(T, return_inverse=True)
        k.add(V[used], inv.reshape(-1, 3), np.array([0.5, 0.0]), N[used], C[used])
        return k


def curve(p0, d, L, n, up=0.5, rng=None, wob=0.15):
    P, d = [np.asarray(p0, float)], nz(d)
    drift = rng.normal(0, wob, 3) if rng is not None else 0
    for _ in range(n):
        d = nz(d + UP * up / n + drift / n)
        P.append(P[-1] + d * L / n)
    return np.array(P)


def branch(S, p0, d, L, r, depth, g0, g1, spread=0.7, up=0.6, kids=2, tip=0.8, acc=0.5, flat=None):
    rng = S.rng
    n = 4
    P = curve(p0, d, L, n, up, rng, 0.3)
    if flat is not None:
        P[:, 1] = p0[1] + (P[:, 1] - p0[1]) * flat
        P[:, 2] = np.maximum.accumulate(P[:, 2] + np.arange(n + 1) * L * 0.06)
    t = np.linspace(0, 1, n + 1)
    gm = g0 + (g1 - g0) * (1.0 if depth == 0 else 0.4)
    S.path(P, r * (1 - (1 - tip) * t), g0 + (gm - g0) * t, r * 0.8, acc)
    if depth == 0:
        S.ball(P[-1], r * tip * 1.18, r * 0.5, (g1, g1), acc)
        return
    e = nz(P[-1] - P[-2])
    s = nz(np.cross(e, [0, 1.0, 0] if flat is not None else rng.normal(size=3)))
    b = np.cross(e, s)
    a0 = rng.uniform(0, 6.28) if flat is None else 0
    for i in range(kids):
        a = a0 + i * math.tau / kids + rng.normal(0, 0.3 if flat is None else 0.05)
        o = s * math.cos(a) + b * math.sin(a)
        st = P[-1] if i < 2 else P[2]
        branch(S, st, e + o * spread * rng.uniform(0.8, 1.3), L * rng.uniform(0.7, 0.95), r * tip * 0.95, depth - 1, gm, g1,
               spread, up, 2, tip, acc, flat)


def branching(seed, arms=5, L=0.3, r=0.055, depth=2, lean=0.9, size=(0.75, 0.95)):
    S = Solid((-size[0], -size[0], -0.15), (size[0], size[0], size[1]), 0.016, seed)
    rng = S.rng
    S.ball((0, 0, -0.03), (0.2, 0.18, 0.13), 0.05, (0, 0.2))
    for i in range(arms):
        a = i * math.tau / arms + rng.normal(0, 0.3)
        d = heading(a) * lean * rng.uniform(0.6, 1.2) + UP
        branch(S, heading(a) * 0.06 + [0, 0, -0.02], d, L * rng.uniform(0.8, 1.15), r, depth, 0.05, 1.0, acc=rng.random())
    branch(S, (0, 0, 0), UP + rng.normal(0, 0.15, 3), L * 1.1, r, depth, 0.05, 1.0, acc=rng.random())
    S.displace(0.006, 0.06)
    return S.mesh()


def fingers(seed, n=16, R=0.36, H=0.42):
    S = Solid((-0.6, -0.6, -0.15), (0.6, 0.6, 0.65), 0.014, seed)
    rng = S.rng
    S.ball((0, 0, -0.06), (R, R * 0.9, 0.16), 0.05, (0, 0.2))
    for i in range(n):
        q = math.sqrt((i + 0.5) / n)
        a = i * 2.4
        o = heading(a)
        p = o * R * 0.75 * q + [0, 0, 0.0]
        L = H * (1 - 0.5 * q) * rng.uniform(0.8, 1.15)
        r = rng.uniform(0.045, 0.06)
        P = curve(p, o * (0.2 + q) + UP, L, 4, 0.5, rng)
        t = np.linspace(0, 1, 5)
        acc = rng.random()
        S.path(P, r * (1.1 - 0.25 * t), 0.1 + 0.85 * t, 0.04, acc)
        if rng.random() < 0.4:
            Q = curve(P[2], o + heading(a + 1.5) * 0.8 + UP, L * 0.5, 3, 0.4, rng)
            S.path(Q, r * np.linspace(0.85, 0.75, 4), np.linspace(0.5, 0.95, 4), 0.03, acc)
    S.displace(0.005, 0.05)
    return S.mesh()


def dome(seed, R=0.42, H=0.32, lobes=1):
    """Brain-like mound with meandering grooves."""
    S = Solid((-0.75, -0.75, -0.15), (0.75, 0.75, 0.55), 0.012, seed)
    rng = S.rng
    S.ball((0, 0, -0.02), (R, R * 0.9, H), 0.05, (0.1, 0.7))
    for i in range(lobes):
        S.ball(heading(i * 2.3 + 0.5) * R * 0.75 + [0, 0, -0.02], (R * 0.55, R * 0.5, H * 0.62), 0.06, (0.1, 0.6), rng.random())
    X, Y, Z = S.grid()
    near = np.abs(S.D) < 0.08
    x, y, z = X[near], Y[near], Z[near]
    w = S.noise(x * 5, y * 5, z * 5)
    m = np.sin((x * 0.8 + y * 0.6) * 16 + w * 9 + S.noise(x * 4 + 9, y * 4, z * 4) * 11)
    groove = ss(0.2, 0.95, m)
    S.D[near] += groove * 0.028
    S.G[near] = np.clip(S.G[near] * 0.6 + 0.45 * (1 - groove) - 0.1, 0, 1)
    return S.mesh(reach=0.07)


def tubes(seed, n=7, R=0.3, H=0.6, r=0.1):
    e = R + r + 0.4
    S = Solid((-e, -e, -0.15), (e, e, H + 0.4), 0.014, seed)
    rng = S.rng
    S.ball((0, 0, -0.05), (R, R, 0.14), 0.05, (0, 0.15))
    holes = []
    for i in range(n):
        q = 0 if i == 0 else 0.55 + 0.45 * (i % 2) * 0.7
        o = heading(i * 2.4)
        p = o * R * q * 0.8 + [0, 0, -0.05]
        L = H * (1.1 if i == 0 else rng.uniform(0.45, 0.9))
        rr = r * rng.uniform(0.8, 1.15) * (1.2 if i == 0 else 1)
        P = curve(p, o * q * 0.7 + UP, L, 4, 0.6, rng)
        t = np.linspace(0, 1, 5)
        S.path(P, rr * (0.85 + 0.2 * np.sin(t * 2.6) + 0.15 * t ** 4), 0.1 + 0.9 * t, 0.04, rng.random())
        holes.append((P, rr))
    for P, rr in holes:
        d = nz(P[-1] - P[-2])
        S.cap(P[-1] + d * rr * 1.5, P[-1] - d * rr * 1.6, rr * 0.68, rr * 0.5, 0.02, (0.0, 0), carve=True)
    S.displace(0.006, 0.07)
    return S.mesh(reach=0.1)


def knobs(seed, n=22, R=0.4):
    """Compact cushion of rounded knobs."""
    S = Solid((-0.6, -0.6, -0.15), (0.6, 0.6, 0.45), 0.012, seed)
    rng = S.rng
    S.ball((0, 0, -0.06), (R * 0.9, R * 0.8, 0.2), 0.04, (0, 0.1))
    for i in range(n):
        q = math.sqrt((i + 0.3) / n)
        o = heading(i * 2.4 + rng.normal(0, 0.2))
        z = 0.2 * math.sqrt(max(0, 1 - q * q))
        c = o * R * 0.85 * q + [0, 0, z]
        r = rng.uniform(0.055, 0.085) * (1.15 - 0.3 * q)
        S.cap(c * [0.8, 0.8, 0] - [0, 0, 0.05], c, r * 0.7, r, 0.025, (0.1, 0.75), rng.random())
        S.ball(c + [0, 0, r * 0.3], r * 0.9, 0.02, (0.6, 1.0), rng.random())
    return S.mesh(reach=0.08)


def crust(seed, R=0.6, n=9, bumps=26, stretch=1.0):
    """Low encrusting mat with raised nodules."""
    S = Solid((-R * 1.5 * stretch, -R * 1.5, -0.15), (R * 1.5 * stretch, R * 1.5, 0.25), 0.014, seed)
    rng = S.rng
    cs = []
    for i in range(n):
        c = disc(rng, R * 0.65) * [stretch, 1, 0] if i else np.zeros(3)
        r = rng.uniform(0.22, 0.36) * R / 0.6
        cs.append((c, r))
        S.ball(c - [0, 0, 0.04], (r, r * 0.85, 0.11), 0.08, (0.0, 0.5), rng.random())
        S.cap(c - [0, 0, 0.03], (0, 0, -0.03), 0.08, 0.08, 0.06, (0.3, 0.3))
    X, Y, Z = S.grid()
    S.D += S.noise(X * 6, Y * 6, Z * 6) * 0.025
    for i in range(bumps):
        c, r = cs[i % n]
        p = c + disc(rng, r * 0.7) + [0, 0, 0.05]
        s = rng.uniform(0.03, 0.055)
        S.ball(p, (s, s, s * 0.9), 0.025, (0.55, 1.0), rng.random())
    return S.mesh(floor=-0.1, reach=0.06)


def shelves(seed, R=0.55):
    """Overlapping low plates."""
    S = Solid((-0.85, -0.85, -0.15), (0.85, 0.85, 0.4), 0.013, seed)
    rng = S.rng
    S.ball((0, 0, -0.05), (0.3, 0.3, 0.14), 0.05, (0, 0.2))
    for i in range(7):
        o = heading(i * 2.4)
        c = o * (0.12 + 0.3 * (i / 7)) * R / 0.55 + [0, 0, 0.2 - 0.025 * i]
        plate(S, c, 0.26 + 0.02 * i, 0.03, nz(UP + o * 0.25), rng.random())
    return S.mesh(reach=0.08)


def plate(S, c, R, th, nrm, acc):
    c = np.asarray(c, F)
    m = np.array([R, R, R * 0.5]) + 0.1
    sl, X, Y, Z = S.box(c - m, c + m)
    x, y, z = X - c[0], Y - c[1], Z - c[2]
    h = x * nrm[0] + y * nrm[1] + z * nrm[2]
    rad = np.sqrt(x * x + y * y)
    ang = np.arctan2(y, x)
    edge = R * (1 + 0.08 * np.sin(ang * 5 + acc * 9) + 0.04 * np.sin(ang * 11 + acc * 4))
    q = rad / edge
    h = h - 0.18 * R * q ** 2 - 0.006 * np.sin(ang * 14)
    t = th * (1.5 - 0.8 * np.clip(q, 0, 1))
    d = rc.smax(np.abs(h) - t, rad - edge, 0.02)
    S.put(sl, d, 0.03, np.clip(0.15 + 0.85 * q ** 1.5, 0, 1), acc)


# ------------------------------------------------------------------ large specimens
def table(seed):
    S = Solid((-1.3, -1.3, -0.2), (1.3, 1.3, 1.4), 0.022, seed)
    rng = S.rng
    S.ball((0, 0, -0.08), (0.4, 0.38, 0.25), 0.08, (0, 0.15))
    S.cap((0, 0, 0), (0.05, 0, 1.0), 0.2, 0.12, 0.08, (0.0, 0.3))
    for i, (z, R, off) in enumerate(((1.02, 0.85, 0.0), (0.68, 0.62, 0.5), (0.42, 0.5, 0.55), (0.85, 0.4, 0.6))):
        o = heading(i * 2.3)
        c = o * off + [0.03, 0, z]
        if off:
            S.cap((0, 0, z - 0.3), c, 0.11, 0.08, 0.06, (0.1, 0.3))
        plate(S, c, R, 0.045, nz(UP + o * (0.18 if off else 0.06)), rng.random())
        for j in range(int(R * 22)):
            p = c + disc(rng, R * 0.8)
            p[2] += 0.04 + 0.18 * R * (np.linalg.norm(p[:2] - c[:2]) / R) ** 2
            if i == 0:
                S.cap(p, p + [0, 0, rng.uniform(0.04, 0.1)], 0.035, 0.03, 0.02, (0.5, 0.95), rng.random())
    return S.mesh(-0.18, 0.2)


def fan(seed):
    S = Solid((-1.7, -0.4, -0.2), (1.7, 0.4, 2.1), 0.018, seed)
    rng = S.rng
    S.ball((0, 0, -0.06), (0.28, 0.22, 0.18), 0.06, (0, 0.15))
    for i, a in enumerate((-0.95, -0.45, 0.0, 0.45, 0.95)):
        d = np.array([math.sin(a), 0, math.cos(a)])
        branch(S, (0, 0, 0.05), d, 0.5 - 0.1 * abs(a), 0.07, 3, 0.05, 1.0, 0.55, 0.35, 2, 0.78, rng.random(), flat=0.15)
    return S.mesh(-0.18, 0.15)


def great_tree(seed):
    S = Solid((-1.7, -1.7, -0.2), (1.7, 1.7, 2.2), 0.024, seed)
    rng = S.rng
    S.ball((0, 0, -0.08), (0.42, 0.4, 0.26), 0.08, (0, 0.15))
    P = curve((0, 0, -0.1), UP + [0.15, 0, 0], 0.45, 4, 0.2, rng)
    S.path(P, np.linspace(0.22, 0.15, 5), np.linspace(0, 0.2, 5), 0.08)
    for i in range(6):
        o = heading(i * math.tau / 6 + rng.normal(0, 0.2))
        branch(S, P[-1], o * 1.2 + UP * 0.6, 0.6, 0.11, 2, 0.2, 1.0, 0.8, 0.7, 3, 0.8, rng.random())
    branch(S, P[-1], UP, 0.55, 0.11, 2, 0.2, 1.0, 0.8, 0.7, 3, 0.8, rng.random())
    S.displace(0.01, 0.12)
    return S.mesh(-0.18, 0.2)


# ------------------------------------------------------------------ parametric surfaces
def surf(k, P, C, UV=(0.5, 0.0), out=None, soft=0.0):
    """Grid surface with normals from the geometry. `out` is a point inside."""
    du, dv = np.gradient(P, axis=0), np.gradient(P, axis=1)
    N = nz(np.cross(du, dv))
    bad = np.linalg.norm(N, axis=-1) < 0.5
    N[bad] = UP
    if out is not None and ((P - out) * N).sum() < 0:
        N = -N
    if soft:
        N = nz(N * (1 - soft) + UP * soft)
    k.strip(P, UV, N, C)


def stalk(k, P, R, G, acc=0.5, sides=6, sway=None, ao=1.0):
    P = np.asarray(P, float)
    D = nz(np.gradient(P, axis=0))
    s = nz(np.cross(D[0], UP if abs(D[0][2]) < 0.95 else [1.0, 0, 0]))
    ang = np.linspace(0, math.tau, sides + 1)
    Gm, N = [], []
    for p, d, r in zip(P, D, np.broadcast_to(R, len(P))):
        s = nz(s - d * s.dot(d))
        dirs = np.cos(ang)[:, None] * s + np.sin(ang)[:, None] * np.cross(d, s)
        Gm.append(p + dirs * r)
        N.append(dirs)
    Gm = np.array(Gm)
    C = np.broadcast_to(vc(np.broadcast_to(G, len(P)), ao, acc)[:, None], Gm.shape)
    w = np.zeros(len(P)) if sway is None else sway
    UV = np.stack([np.full(Gm.shape[:2], 0.5), np.broadcast_to(np.asarray(w)[:, None], Gm.shape[:2])], -1)
    k.strip(Gm, UV, np.array(N), C)


def bead(k, c, R, g, acc=0.5, sway=0.0, nu=8, nv=5, rough=0.0, ao=1.0, rot=None):
    th, ph = np.meshgrid(np.linspace(0, math.tau, nu + 1), np.linspace(-math.pi / 2, math.pi / 2, nv + 1))
    D = np.stack([np.cos(ph) * np.cos(th), np.cos(ph) * np.sin(th), np.sin(ph)], -1)
    q = k.rng.uniform(0, 6, 3)
    L = 1 + rough * (np.sin(th * 2 + q[0]) + 0.6 * np.sin(th * 3 + ph * 2 + q[1]) + 0.4 * np.sin(th * 5 - ph * 3 + q[2])) * np.cos(ph)
    R = np.broadcast_to(np.asarray(R, float), 3)
    P, N = D * R * L[..., None], nz(D / R)
    if rot is not None:
        P, N = P @ rot.T, N @ rot.T
    P = P + c
    P[0], P[-1] = P[0].mean(0), P[-1].mean(0)
    z = N[..., 2] * 0.5 + 0.5
    k.strip(P, np.array([0.5, sway]), N, vc(np.clip(g + (z - 0.5) * 0.4, 0, 1), ao * (0.45 + 0.55 * z), acc))


def frond(k, P, W, shape="lance", g=(0, 1), sway=(0, 1), acc=None, ruffle=0.0, twist=0.0, roll=0.0, fold=0.25,
          cols=3, side=None, wave=5.0, soft=0.3):
    """Leaf along spine P. Shapes: lance, strap, round, ruffle, paddle."""
    rng = k.rng
    acc = rng.random() if acc is None else acc
    n = len(P)
    t = np.linspace(0, 1, n)
    D = nz(np.gradient(P, axis=0))
    if side is None:
        side = np.cross(D[n // 2], UP)
        side = nz(side if np.linalg.norm(side) > 0.05 else heading(rng.uniform(0, 6.28)))
    prof = {"lance": np.sin(np.pi * t ** 0.75) ** 0.8,
            "strap": (0.7 + 0.3 * np.sin(np.pi * t)) * np.sqrt(np.clip(1 - t ** 6, 0, 1)),
            "round": np.sqrt(np.clip(1 - (2 * t - 1) ** 2, 0, 1)),
            "paddle": np.sin(np.pi * t ** 1.5) ** 0.7,
            "ruffle": np.sin(np.pi * t ** 0.8) ** 0.6 * (1 + 0.1 * np.sin(t * wave * math.tau))}[shape].copy()
    prof[-1] = 0
    if shape != "strap":
        prof[0] = 0.08
    x = np.linspace(-1, 1, cols)
    G = np.zeros((n, cols, 3))
    N = np.zeros((n, cols, 3))
    s = np.asarray(side, float)
    ph = rng.uniform(0, 6)
    for i in range(n):
        s = nz(s - D[i] * s.dot(D[i]))
        nn = np.cross(D[i], s)
        a = roll + twist * t[i]
        s2, n2 = s * math.cos(a) + nn * math.sin(a), nn * math.cos(a) - s * math.sin(a)
        w = W * 0.5 * prof[i]
        lift = np.abs(x) * fold * w + ruffle * W * np.abs(x) * np.sin(t[i] * wave * math.tau + ph + x * 1.3)
        G[i] = P[i] + x[:, None] * s2 * w + lift[:, None] * n2
        N[i] = nz(n2 - x[:, None] * s2 * 0.4)
    N = np.where(N[..., 2:] < -0.2, -N, N)
    N = nz(N * (1 - soft) + UP * soft)
    UV = np.stack([np.broadcast_to(x * 0.5 + 0.5, (n, cols)), np.broadcast_to((sway[0] + (sway[1] - sway[0]) * t)[:, None], (n, cols))], -1)
    gg = g[0] + (g[1] - g[0]) * t
    k.strip(G, UV, N, vc(gg[:, None] + 0 * x, 0.6 + 0.4 * gg[:, None], acc))


def along(P, f):
    f = np.clip(f, 0, 1) * (len(P) - 1)
    i = min(int(f), len(P) - 2)
    return P[i] + (P[i + 1] - P[i]) * (f - i)


def stem(base, a, L, lean, n=8, wob=0.05, rng=None, up=0.8):
    t = np.linspace(0, 1, n + 1)
    o, s = heading(a), heading(a + 1.57)
    ph = rng.uniform(0, 6)
    out = L * lean * (t - up * 0.4 * t ** 2)
    return (np.asarray(base, float) + o * out[:, None] + s * (wob * L * np.sin(t * 5 + ph) * t)[:, None]
            + UP * (L * t * (1 - 0.25 * lean))[:, None])


# ------------------------------------------------------------------ seaweed
def seagrass(seed, n=22, R=0.28, L=(0.25, 0.5), W=0.045, shape="strap"):
    k = Kit(seed)
    r = k.rng
    for i in range(n):
        b = disc(r, R) - [0, 0, 0.05]
        a = r.uniform(0, 6.28)
        _, P, _, _ = k.spine(b, a, r.uniform(*L), r.uniform(1.2, 1.5), r.uniform(0.3, 0.9), 7, r.normal(0, 0.6))
        frond(k, P, W * r.uniform(0.8, 1.3), shape, sway=(0, 0.8), twist=r.normal(0, 1.2), roll=r.normal(0, 0.5))
    return k


def lettuce(seed, n=11, L=0.36):
    """Rosette of broad ruffled leaves."""
    k = Kit(seed)
    r = k.rng
    for i in range(n):
        a = i * 2.4
        q = i / n
        _, P, _, _ = k.spine(heading(a) * 0.03 - [0, 0, 0.04], a, L * (1.1 - 0.4 * q) * r.uniform(0.85, 1.1),
                             0.55 + 0.8 * q, 0.5 - 0.2 * q, 10, r.normal(0, 0.3))
        frond(k, P, L * 0.75, "ruffle", sway=(0, 0.5), ruffle=0.12, wave=3, cols=5, fold=0.3, twist=r.normal(0, 0.4))
    return k


def paddles(seed, n=12, L=0.4):
    k = Kit(seed)
    r = k.rng
    for i in range(n):
        b = disc(r, 0.25) - [0, 0, 0.04]
        a = r.uniform(0, 6.28)
        _, P, _, _ = k.spine(b, a, L * r.uniform(0.7, 1.2), r.uniform(1.1, 1.45), r.uniform(0.4, 0.9), 8, r.normal(0, 0.4))
        frond(k, P, 0.13, "paddle", sway=(0, 0.7), twist=r.normal(0, 0.6), cols=5, fold=0.2)
    return k


def bushy(seed, stems=5, H=1.0, shape="lance", W=0.1, Ll=0.26, forks=3, per=6):
    """Medium branching seaweed."""
    k = Kit(seed)
    r = k.rng
    sw = lambda z: float(np.clip(z / H, 0, 1)) ** 1.3

    def shoot(P, rad, acc):
        stalk(k, P, np.linspace(rad, rad * 0.35, len(P)), np.clip(P[:, 2] / H, 0, 1) * 0.6, acc, 5, [sw(z) for z in P[:, 2]], 0.7)
        a0 = r.uniform(0, 6)
        for j in range(per + 1):
            f = 0.25 + 0.75 * j / per
            p = along(P, f)
            a = a0 + j * 2.4
            _, Q, _, _ = k.spine(p, a, Ll * r.uniform(0.8, 1.2) * (1.1 - 0.4 * f), r.uniform(0.6, 1.1) if j < per else 1.4, 0.5, 6, r.normal(0, 0.3))
            g0 = 0.2 + 0.5 * np.clip(p[2] / H, 0, 1)
            frond(k, Q, W, shape, (g0, min(1, g0 + 0.4)), (sw(p[2]), min(1, sw(p[2]) + 0.15)), acc, twist=r.normal(0, 0.5),
                  ruffle=0.06 if shape == "ruffle" else 0, wave=3)
    for i in range(stems):
        a = i * 2.4 + r.normal(0, 0.3)
        P = stem(heading(a) * 0.05 - [0, 0, 0.06], a, H * r.uniform(0.75, 1.1), r.uniform(0.25, 0.6), 8, 0.06, r)
        acc = r.random()
        shoot(P, 0.018, acc)
        for j in range(forks):
            p = along(P, 0.3 + 0.18 * j)
            shoot(stem(p, a + (1.2 if j % 2 else -1.2) * r.uniform(0.7, 1.3), H * 0.42, 0.8, 5, 0.06, r), 0.011, acc)
    return k


def kelp(seed, stems=3, H=3.0, Ll=1.0, W=0.26, bladders=True, shape="ruffle", spacing=0.17):
    k = Kit(seed)
    r = k.rng
    sw = lambda z: float(np.clip(z / H, 0, 1)) ** 1.2
    bead(k, np.array([0, 0, 0.0]), (0.14, 0.14, 0.1), 0.05, rough=0.25, ao=0.7)
    for i in range(stems):
        a = i * 2.4 + r.uniform(0, 1)
        h = H * (1.0 if i == 0 else r.uniform(0.65, 0.9))
        P = stem(heading(a) * 0.05 - [0, 0, 0.08], a, h, r.uniform(0.12, 0.25), 16, 0.05, r, 0.3)
        acc = r.random()
        stalk(k, P, np.linspace(0.03, 0.012, len(P)), np.clip(P[:, 2] / H, 0, 1) * 0.6, acc, 6, [sw(z) for z in P[:, 2]], 0.8)
        m = int(h / spacing)
        for j in range(2, m + 1):
            f = j / m
            p = along(P, f)
            b = a + j * 2.4
            L = Ll * r.uniform(0.8, 1.15) * (1.0 - 0.45 * max(0, f - 0.6) / 0.4)
            if bladders and j < m:
                q = p + heading(b) * 0.07 + [0, 0, 0.04]
                stalk(k, [p, q], [0.01, 0.01], 0.4, acc, 4, [sw(p[2])] * 2)
                bead(k, q, 0.04, 0.8, acc, sw(p[2]), 6, 4)
                p = q
            _, Q, _, _ = k.spine(p, b, L, r.uniform(0.7, 1.1) if j < m else 1.4, r.uniform(0.2, 0.7), 14, r.normal(0, 0.5))
            g0 = 0.15 + 0.5 * f
            frond(k, Q, W * r.uniform(0.85, 1.15), shape, (g0, min(1, g0 + 0.4)), (sw(p[2]), min(1, sw(p[2]) + 0.1)), acc,
                  ruffle=0.07 if shape == "ruffle" else 0.04, wave=3, twist=r.normal(0, 0.7), roll=r.normal(0, 0.5), cols=3)
    return k


def ribbons(seed, n=9, H=2.2, W=0.16):
    """Tall strap kelp rising straight from the holdfast."""
    k = Kit(seed)
    r = k.rng
    bead(k, np.zeros(3), (0.13, 0.13, 0.09), 0.05, rough=0.25, ao=0.7)
    for i in range(n):
        a = i * 2.4
        P = stem(heading(a) * 0.07 - [0, 0, 0.05], a, H * r.uniform(0.6, 1.05), r.uniform(0.15, 0.4), 18, 0.07, r, 0.2)
        frond(k, P, W * r.uniform(0.8, 1.2), "strap", ruffle=0.12, wave=6, twist=r.normal(0, 2.0), side=heading(a + 1.57), cols=5, fold=0.15)
    return k


# ------------------------------------------------------------------ dressing
def rotz(a, tilt=0.0):
    c, s, ct, st = math.cos(a), math.sin(a), math.cos(tilt), math.sin(tilt)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, ct, -st], [0, st, ct]])


def scallop(k, c, R, M, acc):
    u, v = np.meshgrid(np.linspace(-1, 1, 29), np.linspace(0.04, 1, 8))
    ang = u * 1.15
    rib = np.cos(u * math.pi * 7)
    rad = R * v * (1 - 0.25 * u ** 2) * (1 + 0.03 * rib * v)
    z = R * 0.42 * np.sin(np.pi * v ** 0.8 * 0.92) * (1 - 0.5 * u ** 2) + R * 0.045 * rib * v - 0.01
    P = np.stack([np.sin(ang) * rad, np.cos(ang) * rad - R * 0.5, z], -1)
    C = vc(0.25 + 0.45 * v + 0.2 * rib, 0.6 + 0.4 * (rib * 0.5 + 0.5), acc)
    surf(k, P @ M.T + c, C, out=c - [0, 0, 1])
    # underside
    Q = P * [1, 1, 0] - [0, 0, 0.02]
    surf(k, Q @ M.T + c, vc(0.3, 0.4, acc) * np.ones_like(Q), out=c + [0, 0, 1])


def spiral(k, c, L, M, acc):
    turns = 4.5
    t, a = np.meshgrid(np.linspace(0, 1, 70), np.linspace(0, math.tau, 11), indexing="ij")
    th = t * turns * math.tau
    grow = 0.06 + 0.94 * t ** 1.6
    tube = L * 0.2 * grow * (1 + 0.08 * np.sin(th * 6))
    ring = L * 0.13 * grow
    rad = ring + tube * np.cos(a)
    x = L * (t ** 1.3) * 0.85 + tube * 1.3 * np.sin(a) - L * 0.5
    P = np.stack([rad * np.cos(th), x, rad * np.sin(th) + L * 0.16], -1)
    band = 0.5 + 0.5 * np.sin(a * 3 + th)
    C = vc(0.3 + 0.5 * t + 0.15 * band, 0.5 + 0.5 * (np.cos(a) * 0.5 + 0.5), acc)
    N = np.stack([np.cos(a) * np.cos(th), np.sin(a), np.cos(a) * np.sin(th)], -1)
    P[-1] = P[-1].mean(0)
    k.strip(P @ M.T + c, np.array([0.5, 0.0]), N @ M.T, C)


def shells(seed, kind):
    k = Kit(seed)
    r = k.rng
    spots = [np.zeros(3)] + [heading(i * 2.1 + 0.4) * r.uniform(0.2, 0.3) for i in range(3 if kind == "mix" else 1)]
    for i, p in enumerate(spots):
        M = rotz(r.uniform(0, 6.28), r.normal(0, 0.12))
        s = 1.0 if i == 0 else r.uniform(0.55, 0.8)
        acc = r.random()
        if kind == "scallop" or (kind == "mix" and i % 2 == 0):
            scallop(k, p, 0.16 * s, M, acc)
        elif kind == "spiral" or kind == "mix":
            spiral(k, p, 0.26 * s, M, acc)
        else:  # cowrie
            bead(k, p + [0, 0, 0.02], (0.07 * s, 0.1 * s, 0.055 * s), 0.6, acc, nu=14, nv=8, rot=M)
    return k


def pebbles(seed, n=12, R=0.45, size=(0.04, 0.12)):
    k = Kit(seed)
    r = k.rng
    placed = []
    for _ in range(400):
        if len(placed) >= n:
            break
        s = r.uniform(*size) if placed else size[1] * 1.3
        p = disc(r, R) if placed else np.zeros(3)
        if any(np.linalg.norm(p - q) < (s + t) * 1.05 for q, t in placed):
            continue
        placed.append((p, s))
        bead(k, p + [0, 0, s * 0.15], (s * 1.2, s, s * r.uniform(0.5, 0.75)), r.uniform(0.3, 0.7), r.random(),
             nu=10, nv=6, rough=0.1, rot=rotz(r.uniform(0, 6)))
    return k


def tufts(seed, n=7):
    """Small rosettes of aquatic plants."""
    k = Kit(seed)
    r = k.rng
    for i in range(n):
        c = disc(r, 0.3) if i else np.zeros(3)
        s = r.uniform(0.7, 1.2)
        acc = r.random()
        for j in range(7):
            a = j * 2.4
            _, P, _, _ = k.spine(c - [0, 0, 0.02], a, 0.16 * s * (1 - 0.3 * j / 7), 0.5 + 0.12 * j, 0.4, 5)
            frond(k, P, 0.07 * s, "round", (0.1, 1), (0, 0.3), acc)
    return k


def sprouts(seed, n=14):
    """Creeping runner with paired round leaves."""
    k = Kit(seed)
    r = k.rng
    for b in range(3):
        a = b * 2.1 + r.normal(0, 0.3)
        t = np.linspace(0, 1, 10)
        P = heading(a) * (t * 0.5)[:, None] + heading(a + 1.57) * (0.08 * np.sin(t * 5 + b))[:, None] + [0, 0, 0.005]
        stalk(k, P, 0.008, 0.2, 0.5, 4)
        for j in range(1, n // 3 + 2):
            p = along(P, j / (n // 3 + 1))
            h = r.uniform(0.06, 0.16)
            top = p + [0, 0, h]
            stalk(k, [p, top], 0.006, 0.3, 0.5, 4, [0, 0.3])
            for sgn in (-1, 1):
                _, Q, _, _ = k.spine(top, a + sgn * 1.4, 0.09, 0.5, 0.5, 5)
                frond(k, Q, 0.075, "round", (0.4, 1), (0.3, 0.4))
    return k


def spires(seed):
    """Cluster of weathered, leaning stone spires."""
    S = Solid((-1.0, -1.0, -0.25), (1.0, 1.0, 1.7), 0.025, seed)
    rng = S.rng
    S.ball((0, 0, -0.12), (0.65, 0.55, 0.3), 0.1, (0, 0.2))
    for i, (x, y, h, r) in enumerate(((0, 0, 1.35, 0.26), (0.38, 0.15, 0.85, 0.2), (-0.32, 0.2, 0.65, 0.18), (0.05, -0.38, 0.45, 0.17))):
        top = np.array([x * 1.3 + 0.12, y * 1.3, h])
        S.cap((x, y, -0.1), top, r * 1.2, r * 0.55, 0.1, (0.1, 0.9), rng.random())
    X, Y, Z = S.grid()
    w = S.noise(X * 2, Y * 2, Z * 2)
    S.D += w * 0.06 + 0.012 * np.sin(Z * 11 + w * 2) + S.noise(X * 7, Y * 7, Z * 7) * 0.015
    return S.mesh(-0.22, 0.2)


def hoop(seed):
    """Small eroded stone hoop."""
    S = Solid((-1.3, -0.6, -0.25), (1.3, 0.6, 1.4), 0.025, seed)
    t = np.linspace(-0.15, math.pi + 0.15, 16)
    P = np.stack([np.cos(t) * 0.8 + 0.1 * np.sin(t), 0.08 * np.sin(t * 2), np.sin(t) * 1.0], 1)
    R = 0.2 + 0.12 * np.abs(np.cos(t)) ** 2 + 0.04 * np.cos(t)
    S.path(P, R, 0.1 + 0.8 * np.clip(np.sin(t), 0, 1), 0.08)
    S.ball((0.85, 0.1, 0), (0.35, 0.35, 0.3), 0.1, (0, 0.3), 0.8)
    S.ball((-0.8, -0.1, 0), (0.3, 0.3, 0.22), 0.1, (0, 0.3), 0.2)
    X, Y, Z = S.grid()
    w = S.noise(X * 2.5, Y * 2.5, Z * 2.5)
    S.D += w * 0.08 + S.noise(X * 8, Y * 8, Z * 8) * 0.015
    return S.mesh(-0.22, 0.2)


def vents(seed):
    """Hollow chimneys, a natural host for bubbles."""
    return tubes(seed, 4, 0.4, 0.75, 0.17)


# name: (builder, family, default palette)
KIT = {
    "SM_Coral_BranchA": (lambda: branching(1), "Coral", "Coral"),
    "SM_Coral_BranchB": (lambda: branching(2, 4, 0.36, 0.05, 2, 0.5, (0.7, 1.15)), "Coral", "Violet"),
    "SM_Coral_Fingers": (lambda: fingers(3), "Coral", "Amber"),
    "SM_Coral_Dome": (lambda: dome(4), "Coral", "Ochre"),
    "SM_Coral_Tubes": (lambda: tubes(5), "Coral", "Violet"),
    "SM_Coral_Cushion": (lambda: knobs(6), "Coral", "Rose"),
    "SM_Coral_CrustA": (lambda: crust(7), "Coral", "Rose"),
    "SM_Coral_CrustB": (lambda: crust(8, 0.5, 8, 18, 1.5), "Coral", "Teal"),
    "SM_Coral_Shelves": (lambda: shelves(9), "Coral", "Teal"),
    "SM_Coral_GrandTable": (lambda: table(10), "Coral", "Amber"),
    "SM_Coral_GrandFan": (lambda: fan(11), "Coral", "Rose"),
    "SM_Coral_GrandTree": (lambda: great_tree(12), "Coral", "Coral"),
    "SM_Weed_Seagrass": (lambda: seagrass(20), "Seaweed", "Green"),
    "SM_Weed_Lettuce": (lambda: lettuce(21), "Seaweed", "Green"),
    "SM_Weed_Paddle": (lambda: paddles(22), "Seaweed", "Olive"),
    "SM_Weed_Branching": (lambda: bushy(23), "Seaweed", "Olive"),
    "SM_Weed_Feather": (lambda: bushy(24, 4, 1.2, "round", 0.11, 0.15, 3, 8), "Seaweed", "Russet"),
    "SM_Weed_Kelp": (lambda: kelp(25), "Seaweed", "Golden"),
    "SM_Weed_KelpBroad": (lambda: kelp(26, 2, 2.6, 1.0, 0.36, False, "lance", 0.3), "Seaweed", "Olive"),
    "SM_Weed_Ribbon": (lambda: ribbons(27), "Seaweed", "Green"),
    "SM_Bed_Scallop": (lambda: shells(30, "scallop"), "Dressing", "Shell"),
    "SM_Bed_Spiral": (lambda: shells(31, "spiral"), "Dressing", "Shell"),
    "SM_Bed_Cowrie": (lambda: shells(32, "cowrie"), "Dressing", "Shell"),
    "SM_Bed_ShellMix": (lambda: shells(33, "mix"), "Dressing", "Shell"),
    "SM_Bed_Pebbles": (lambda: pebbles(34), "Dressing", "Stone"),
    "SM_Bed_Stones": (lambda: pebbles(35, 5, 0.6, (0.12, 0.24)), "Dressing", "Stone"),
    "SM_Bed_Tufts": (lambda: tufts(36), "Seaweed", "Green"),
    "SM_Bed_Sprouts": (lambda: sprouts(37), "Seaweed", "Olive"),
    "SM_Bed_Spires": (lambda: spires(38), "Dressing", "Stone"),
    "SM_Bed_Hoop": (lambda: hoop(39), "Dressing", "Stone"),
    "SM_Bed_Vents": (lambda: vents(40), "Dressing", "Stone"),
}

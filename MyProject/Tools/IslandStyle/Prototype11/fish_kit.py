"""Parametric stylised fish. Every mesh is one metre long with the nose at
+X = 0.5 and the tail tip at -X = -0.5; species scale it at runtime.

Vertex data read by M_Fish:
  UV0 = (along 0 nose .. 1 tail, up 0 bottom .. 1 top)
  UV1 = (jaw weight, pectoral flap weight)
  VC  = (fin amount, eye amount, mouth interior)
UVs are stored in the orientation Unreal sees after import.
"""
import math

import numpy as np


def curve(keys, t):
    """Smooth interpolation through (t, value) keys."""
    k = np.array(keys, float)
    t = np.clip(np.asarray(t, float), k[0, 0], k[-1, 0])
    i = np.clip(np.searchsorted(k[:, 0], t, side="right") - 1, 0, len(k) - 2)
    y0, y1, y2, y3 = (k[np.clip(i + o, 0, len(k) - 1), 1] for o in (-1, 0, 1, 2))
    u = (t - k[i, 0]) / (k[i + 1, 0] - k[i, 0])
    return 0.5 * (2 * y1 + (y2 - y0) * u + (2 * y0 - 5 * y1 + 4 * y2 - y3) * u ** 2 + (3 * y1 - y0 - 3 * y2 + y3) * u ** 3)


def nz(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)


class Mesh:
    def __init__(self):
        self.parts = []

    def grid(self, P, fin=0.0, eye=0.0, mouth=0.0, jaw=0.0, flap=0.0, wrap=False, uv=None, out=None):
        """Quad grid (rows, cols, 3). Normals face away from `out` or the centroid."""
        P = np.asarray(P, float)
        r, c = P.shape[:2]
        idx = np.arange(r * c).reshape(r, c)
        a, b = idx[:-1], idx[1:]
        a1, b1 = (np.roll(a, -1, 1), np.roll(b, -1, 1)) if wrap else (a[:, 1:], b[:, 1:])
        if not wrap:
            a, b = a[:, :-1], b[:, :-1]
        T = np.concatenate([np.stack([a, b, b1], -1).reshape(-1, 3), np.stack([a, b1, a1], -1).reshape(-1, 3)])
        V = P.reshape(-1, 3)
        f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        ref = (V[T].mean(1) - (V.mean(0) if out is None else out)) if out is None or np.ndim(out) == 1 else np.asarray(out).reshape(-1, 3)[T].mean(1)
        if ((f * ref).sum(1) > 0).mean() < 0.5:
            T, f = T[:, ::-1], -f
        N = np.zeros_like(V)
        for k in range(3):
            np.add.at(N, T[:, k], f)
        ch = lambda v: np.broadcast_to(np.asarray(v, float), (r, c)).reshape(-1)
        self.parts.append(dict(V=V, T=T, N=nz(N), C=np.stack([ch(fin), ch(eye), ch(mouth)], 1),
                               A=np.stack([ch(jaw), ch(flap)], 1), UV=None if uv is None else np.asarray(uv).reshape(-1, 2)))

    def arrays(self, top, bottom):
        V, T, N, C, A, UV, o = [], [], [], [], [], [], 0
        for p in self.parts:
            v = p["V"]
            uv = p["UV"] if p["UV"] is not None else np.stack([0.5 - v[:, 0], (v[:, 2] - bottom) / (top - bottom)], 1)
            V.append(v); T.append(p["T"] + o); N.append(p["N"]); C.append(p["C"]); A.append(p["A"]); UV.append(uv)
            o += len(v)
        return [np.concatenate(q) for q in (V, T, N, C, UV, A)]


class Body:
    """Lofted body. t runs 0 at the nose to 1 at the tail root."""

    def __init__(self, length, up, down, width, spine=((0, 0), (1, 0)), square=1.0):
        self.L, self.up, self.down, self.w, self.spine, self.sq = length, up, down, width, spine, square

    def x(self, t):
        return 0.5 - np.asarray(t) * self.L

    def zc(self, t):
        return curve(self.spine, t)

    def at(self, t, ang, grow=1.0):
        t, ang = np.broadcast_arrays(np.asarray(t, float), np.asarray(ang, float))
        s, c = np.sin(ang), np.cos(ang)
        h = np.where(s > 0, curve(self.up, t), curve(self.down, t))
        sh = lambda q: np.sign(q) * np.abs(q) ** self.sq
        return np.stack([self.x(t), curve(self.w, t) * sh(c) * grow, self.zc(t) + np.maximum(h, 0.002) * sh(s) * grow], -1)

    def top(self, t):
        return self.zc(t) + curve(self.up, t)

    def bot(self, t):
        return self.zc(t) - curve(self.down, t)


def fin(m, root, edge, rows=4, bulge=0.0, side=None, **kw):
    """Sheet between a root polyline and an edge polyline."""
    root, edge = np.asarray(root, float), np.asarray(edge, float)
    v = np.linspace(0, 1, rows)[:, None]
    P = root[None] + (edge - root)[None] * v[..., None]
    if side is not None:
        P = P + np.asarray(side) * (np.sin(v * math.pi) * bulge)[..., None]
    u = np.linspace(0, 1, len(root))[None].repeat(rows, 0)
    V = v.repeat(len(root), 1)
    out = np.broadcast_to(np.asarray(side if side is not None else (0, -1, 0), float), P.shape)
    extra = {k: (f(u, V) if callable(f) else f) for k, f in kw.items()}
    m.grid(P, fin=0.25 + 0.75 * V, uv=np.stack([u, V], -1), out=out, **extra)


def eye(m, c, n, r, seg=10, rings=4):
    n = nz(np.asarray(n, float))
    a = nz(np.cross(n, (0, 0, 1)))
    b = np.cross(n, a)
    th = np.linspace(0, math.tau, seg, endpoint=False)[None]
    ph = np.linspace(0.02, 1.9, rings)[:, None]
    d = (np.cos(th) * np.sin(ph))[..., None] * a + (np.sin(th) * np.sin(ph))[..., None] * b + np.cos(ph)[..., None] * n * 0.6
    # Eye amount 1 at the pupil centre falling to 0.5 at the rim.
    m.grid(np.asarray(c) + d * r, eye=np.broadcast_to(1 - 0.5 * np.clip(ph / 1.57, 0, 1), (rings, seg)), wrap=True, out=np.asarray(c))


def fish(body, tail, fins, eyes, pecs, seg=(22, 16), mouth=None, fin_rows=4, eye_seg=12):
    m = Mesh()
    nr, nc = seg
    t = np.linspace(0, 1, nr) ** 1.25
    ang = np.linspace(0, math.tau, nc, endpoint=False)
    T, A = np.meshgrid(t, ang, indexing="ij")
    P = body.at(T, A)
    jaw, inner = 0.0, 0.0
    if mouth:
        # The lower front of the head hinges open. Four vertices at each lip
        # form a thin seam that stretches into the inside of the mouth.
        mt, mz = mouth
        a0 = math.asin(mz)
        seam = np.array([0.05, 0.012, -0.012, -0.05])
        upper = np.linspace(a0 + 0.3, math.pi - a0 - 0.3, nc // 2)
        lower = np.linspace(math.pi - a0 + 0.3, math.tau + a0 - 0.3, nc // 2)
        ang = np.concatenate([a0 + seam[::-1], upper, math.pi - a0 - seam, lower])
        kind = np.concatenate([[3, 2, 1, 0], np.zeros(nc // 2), [0, 1, 2, 3], np.full(nc // 2, 3)])
        T, A = np.meshgrid(t, ang, indexing="ij")
        K = np.broadcast_to(kind, T.shape)
        reach = np.clip((mt - T) / (mt * 0.35), 0, 1)
        P = body.at(T, A, 1 - 0.12 * ((K == 1) | (K == 2)) * reach)
        jaw = (K >= 2) * reach
        inner = ((K == 1) | (K == 2)) * (reach > 0.05)
    centre = np.stack([body.x(T), np.zeros_like(T), body.zc(T)], -1)
    centre[0, :, 0] -= 0.05
    m.grid(P, jaw=jaw, mouth=inner, wrap=True, out=P - centre)

    # Tail: fan from the root to an outline given as (back, height) in tail units.
    tl, th, shape = tail
    x0, z0 = float(body.x(1.0)) + 0.02, float(body.zc(1.0))
    s = np.linspace(-1, 1, 13 if nr > 10 else 5)
    r0 = float(curve(body.up, 1.0))
    edge = np.stack([x0 - tl * shape(s), np.zeros_like(s), z0 + th * s], 1)
    root = np.stack([np.full_like(s, x0), np.zeros_like(s), z0 + r0 * 0.9 * s], 1)
    fin(m, root, edge, fin_rows)

    for sign, t0, t1, prof, sweep in fins:
        tt = np.linspace(t0, t1, 13 if nr > 10 else 4)
        u = np.linspace(0, 1, len(tt))
        z = (body.top(tt) if sign > 0 else body.bot(tt)) - sign * 0.012
        h = np.maximum(curve(prof, u), 0.004)
        root = np.stack([body.x(tt), np.zeros_like(tt), z], 1)
        edge = root + np.stack([-sweep * h, np.zeros_like(tt), sign * h], 1)
        fin(m, root, edge, fin_rows)

    if pecs:
        pt, pa, pl, pw = pecs
        for sd in (1, -1):
            base = body.at(pt, pa if sd > 0 else math.pi - pa, 0.9)
            u = np.linspace(-1, 1, 5)
            root = base + np.stack([0.01 * u, np.zeros(5), 0.3 * pw * u], 1)
            d = nz(np.array([-1.0, 0.75 * sd, -0.25]))
            e = nz(np.cross(d, (0, sd, 0.6)))
            edge = base + d * (pl * (1 - 0.35 * u ** 2))[:, None] + e * (pw * u)[:, None]
            fin(m, root, edge, fin_rows, side=(0, sd, 0.3), flap=lambda u, v: v)

    if eyes:
        et, ea, er = eyes
        for sd in (1, -1):
            a = ea if sd > 0 else math.pi - ea
            c = body.at(et, a, 0.93)
            eye(m, c, (0.35, sd, 0.25), er, eye_seg, 4 if eye_seg > 6 else 3)

    ts = np.linspace(0, 1, 50)
    V, Tr, N, C, UV, AUX = m.arrays(float(body.top(ts).max()), float(body.bot(ts).min()))
    # Normalise to exactly one metre.
    lo, hi = V[:, 0].min(), V[:, 0].max()
    k = 1 / (hi - lo)
    V = (V - [(lo + hi) / 2, 0, 0]) * k
    bodyv = C[:, 0] == 0
    UV[bodyv, 0] = 0.5 - V[bodyv, 0]
    return V, Tr, N, C, np.clip(UV, 0, 1), AUX


def round_tail(s):
    return 1 - 0.45 * s ** 2


def fork_tail(s):
    return 0.45 + 0.55 * np.abs(s) ** 1.3


def lyre_tail(s):
    return 0.6 + 0.4 * np.abs(s) ** 2 - 0.15 * (np.abs(s) > 0.99)


def buttonfish():
    """Small, plump, round-tailed reef fish."""
    b = Body(0.74, [(0, .03), (.08, .17), (.3, .27), (.6, .22), (.9, .09), (1, .08)],
             [(0, .03), (.08, .15), (.35, .25), (.65, .18), (.9, .08), (1, .075)],
             [(0, .04), (.1, .13), (.35, .17), (.7, .1), (1, .04)])
    return fish(b, (0.3, 0.2, round_tail),
                [(1, .25, .85, [(0, .02), (.25, .13), (.5, .09), (.75, .14), (1, .02)], .5),
                 (-1, .6, .88, [(0, .02), (.5, .11), (1, .02)], .6)],
                (.2, .35, .065), (.36, -.3, .2, .08))


def sailfin():
    """Medium, tall disc with long swept fins."""
    b = Body(0.72, [(0, .02), (.1, .1), (.25, .27), (.45, .33), (.75, .2), (.95, .06), (1, .055)],
             [(0, .02), (.1, .09), (.28, .25), (.48, .3), (.78, .17), (.95, .055), (1, .05)],
             [(0, .03), (.12, .09), (.4, .13), (.75, .08), (1, .035)], [ (0, -.03), (.3, 0), (1, 0)])
    return fish(b, (0.32, 0.2, lyre_tail),
                [(1, .22, .9, [(0, .02), (.3, .2), (.62, .3), (.8, .16), (1, .02)], .9),
                 (-1, .35, .9, [(0, .02), (.35, .18), (.65, .24), (.82, .12), (1, .02)], .9)],
                (.22, .3, .05), (.36, -.25, .17, .06))


def snapjaw():
    """Large, heavy-headed hunter with an opening jaw."""
    b = Body(0.8, [(0, .02), (.04, .09), (.12, .14), (.28, .2), (.5, .18), (.85, .08), (1, .065)],
             [(0, .02), (.04, .09), (.12, .13), (.3, .17), (.6, .14), (.88, .07), (1, .06)],
             [(0, .03), (.05, .11), (.14, .16), (.3, .19), (.65, .12), (1, .04)], [(0, -.02), (.3, 0), (1, 0)], 0.9)
    return fish(b, (0.27, 0.2, fork_tail),
                [(1, .32, .55, [(0, .02), (.2, .16), (.6, .08), (1, .02)], .6),
                 (1, .66, .86, [(0, .02), (.3, .1), (1, .02)], .8),
                 (-1, .66, .86, [(0, .02), (.3, .09), (1, .02)], .8)],
                (.17, .55, .05), (.34, -.35, .2, .07), seg=(28, 18), mouth=(0.24, -0.2))


def glimmer():
    """Tiny, slender schooling fish with very little geometry."""
    b = Body(0.76, [(0, .015), (.15, .1), (.4, .13), (.8, .05), (1, .03)],
             [(0, .015), (.15, .09), (.4, .12), (.8, .045), (1, .03)],
             [(0, .015), (.15, .08), (.4, .1), (.8, .035), (1, .02)])
    return fish(b, (0.27, 0.13, fork_tail), [(1, .4, .62, [(0, .01), (.3, .08), (1, .01)], .8)],
                (.18, .3, .03), None, seg=(8, 8), fin_rows=2, eye_seg=6)


KIT = {"Buttonfish": buttonfish, "Sailfin": sailfin, "Snapjaw": snapjaw, "Glimmer": glimmer}

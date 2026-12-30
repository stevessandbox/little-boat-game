"""Reusable grass and ground-cover kit. Pure numpy, metres, Z up.

Every asset is opaque modelled geometry: blades, leaves, petals, roots and
stones have real silhouettes, so nothing depends on alpha-masked cards.

Vertex data contract (read by materials_ground06.py):
  Grass   VC = (per-blade variation, position along blade, dryness)
  Cover   VC = linear base colour
  UV      = (position across the leaf, wind weight). A rigid part uses (0.5, 0).
"""
import math

import numpy as np

UP = np.array([0.0, 0.0, 1.0])


def nz(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)


def lin(c):
    """sRGB authoring colour to linear."""
    return np.asarray(c, float) ** 2.2


def heading(a):
    return np.array([math.cos(a), math.sin(a), 0.0])


class Kit:
    def __init__(self, seed):
        self.rng = np.random.default_rng(seed)
        self.V, self.T, self.UV, self.N, self.C = [], [], [], [], []
        self.n = 0
        self.blades = 0

    def add(self, V, T, UV, N, C):
        V = np.asarray(V, float).reshape(-1, 3)
        k = len(V)
        self.V.append(V)
        self.T.append(np.asarray(T) + self.n)
        self.UV.append(np.broadcast_to(UV, (k, 2)).astype(float))
        self.N.append(np.broadcast_to(N, (k, 3)).astype(float))
        self.C.append(np.broadcast_to(C, (k, 3)).astype(float))
        self.n += k

    def strip(self, P, UV, N, C):
        """P (rows, cols, 3). Rows of zero width collapse into a point."""
        r, c = P.shape[:2]
        i, j = np.meshgrid(np.arange(r - 1), np.arange(c - 1), indexing="ij")
        a = (i * c + j).ravel()
        T = np.concatenate([np.stack([a, a + 1, a + c + 1], 1), np.stack([a, a + c + 1, a + c], 1)])
        V = P.reshape(-1, 3)
        # Merge coincident vertices so pointed tips stay a single vertex.
        key = np.round(V * 2e4).astype(np.int64)
        _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
        inv = inv.ravel()
        T = inv[T]
        T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
        take = lambda A, d: np.broadcast_to(A, (r, c, d)).reshape(-1, d)[first]
        self.add(V[first], T, take(UV, 2), take(N, 3), take(C, 3))

    # ------------------------------------------------------------ primitives
    def spine(self, base, a, L, rise, droop, segs, sway=0.0, kink=0.0):
        t = np.linspace(0, 1, segs + 1)
        ang = rise - droop * t ** 1.4 - kink * (t > 0.55)
        hd = a + sway * t
        D = np.stack([np.cos(ang) * np.cos(hd), np.cos(ang) * np.sin(hd), np.sin(ang)], 1)
        P = np.asarray(base, float) + np.vstack([[0, 0, 0], np.cumsum(D[:-1] * L / segs, 0)])
        return t, P, D, hd

    def ribbon(self, P, D, hd, W, C, wind, cols=2, fold=0.0, twist=0.0, roll=0.0, soft=0.6):
        t = np.linspace(0, 1, len(P))[:, None]
        side = np.stack([-np.sin(hd), np.cos(hd), np.zeros_like(hd)], 1)
        n = nz(np.cross(D, side))
        tw = roll + twist * t
        s = side * np.cos(tw) + n * np.sin(tw)
        n = nz(np.cross(D, s))
        x = np.linspace(-1, 1, cols)[None, :, None]
        w = (np.asarray(W) * 0.5)[:, None, None]
        G = P[:, None] + s[:, None] * x * w + n[:, None] * np.abs(x) * fold * w
        N = nz(n[:, None] - s[:, None] * x * 0.35)
        N = nz(N * (1 - soft) + UP * soft)
        UV = np.stack([np.broadcast_to(x[..., 0] * 0.5 + 0.5, G.shape[:2]),
                       np.broadcast_to(np.asarray(wind).reshape(-1, 1), G.shape[:2])], -1)
        C = np.asarray(C, float)
        if C.ndim == 2:
            C = C[:, None]
        self.strip(G, UV, N, C)

    def blade(self, base, a, L, W, rise, droop, dry=0.0, shape="taper", segs=5, cols=2):
        r = self.rng
        kink = r.uniform(0.3, 0.6) if r.random() < 0.03 else 0.0
        t, P, D, hd = self.spine(base, a, L, rise, droop, segs, r.normal(0, 0.35), kink)
        if shape == "taper":
            prof = (0.75 + 0.25 * np.sin(np.pi * np.minimum(t * 1.6, 1))) * (1 - t ** 2.2)
        elif shape == "lance":
            prof = np.sin(np.pi * (0.08 + 0.92 * t ** 0.8)) ** 0.8
        else:  # strap
            prof = (0.85 + 0.15 * np.sin(np.pi * t)) * (1 - t ** 4)
        prof[-1] = 0
        C = np.stack([np.full_like(t, r.random()), t, np.full_like(t, dry)], 1)
        self.ribbon(P, D, hd, W * prof, C, t ** 1.5 * min(1.0, 0.4 + L), cols,
                    0.35 if cols == 3 else 0, r.normal(0, 0.7), r.normal(0, 0.35), 0.55)
        self.blades += 1
        return P

    def leaf(self, base, a, L, W, rise, droop, col, segs=5, shape=0.8, wind=0.5, fold=0.25, w0=0.0, cols=3):
        r = self.rng
        t, P, D, hd = self.spine(base, a, L, rise, droop, segs, r.normal(0, 0.2))
        prof = np.sin(np.pi * t ** shape) ** 0.75
        prof[0] = prof[-1] = 0
        C = np.asarray(col) * (0.7 + 0.4 * t)[:, None]
        self.ribbon(P, D, hd, W * prof, C, w0 + (wind - w0) * t, cols, fold, r.normal(0, 0.3), r.normal(0, 0.2), 0.4)
        return P

    def tube(self, P, R, col, sides=6, wind=0.0, squash=1.0, lump=0.0):
        P = np.asarray(P, float)
        D = nz(np.gradient(P, axis=0))
        s = nz(np.cross(D[0], UP if abs(D[0][2]) < 0.95 else [1.0, 0, 0]))
        ang = np.linspace(0, math.tau, sides + 1)
        G, N = [], []
        ph = self.rng.uniform(0, 6)
        for i, (p, d) in enumerate(zip(P, D)):
            s = nz(s - d * s.dot(d))
            b = np.cross(d, s)
            dirs = np.cos(ang)[:, None] * s + np.sin(ang)[:, None] * b
            rr = R[i] * (1 + lump * np.sin(ang * 3 + ph + i * 0.9))
            G.append(p + dirs * rr[:, None] * [1, 1, squash])
            N.append(dirs)
        G, N = np.array(G), np.array(N)
        t = np.linspace(0, 1, len(P))
        C = np.broadcast_to(np.asarray(col, float).reshape(-1, 1, 3), G.shape) * (0.75 + 0.3 * N[..., 2:])
        UV = np.stack([np.full(G.shape[:2], 0.5), np.broadcast_to((t * wind)[:, None], G.shape[:2])], -1)
        self.strip(G, UV, N, C)

    def lump(self, c, R, col, nu=10, nv=6, rough=0.15, top=None, wind=0.0, flat=0.0):
        """Irregular rounded solid. `top` tints upward faces (moss)."""
        r = self.rng
        th, ph = np.meshgrid(np.linspace(0, math.tau, nu + 1), np.linspace(-1.2, math.pi / 2, nv + 1))
        D = np.stack([np.cos(ph) * np.cos(th), np.cos(ph) * np.sin(th), np.sin(ph)], -1)
        k = r.uniform(0, 6, 4)
        L = 1 + rough * (np.sin(th * 2 + k[0]) + 0.6 * np.sin(th * 3 + ph * 2 + k[1]) + 0.4 * np.sin(th * 5 - ph * 4 + k[2])) * np.cos(ph)
        P = np.asarray(c) + D * np.asarray(R) * L[..., None]
        P[-1] = P[-1].mean(0)
        C = np.asarray(col) * (0.65 + 0.4 * (D[..., 2:] * 0.5 + 0.5)) * (1 + 0.8 * (L[..., None] - 1))
        if top is not None:
            m = np.clip((D[..., 2] - 0.45 + 0.25 * np.sin(th * 3 + k[3])) * 4, 0, 1)[..., None]
            C = C * (1 - m) + np.asarray(top) * (0.8 + 0.4 * (L[..., None] - 1 + 0.5)) * m
        self.strip(P, np.array([0.5, wind]), nz(D / np.asarray(R) * np.mean(R)), C)

    def arrays(self):
        return tuple(np.concatenate(a) for a in (self.V, self.T, self.UV, self.N, self.C))


# ------------------------------------------------------------------ grass
def disc(r, R):
    a, d = r.uniform(0, math.tau), R * math.sqrt(r.random())
    return heading(a) * d


def meadow(seed, n=56, R=0.32, L=(0.14, 0.32), W=(0.016, 0.028), droop=(0.3, 1.2)):
    """Loose spread of blades gathered in a few uneven groups."""
    k = Kit(seed)
    r = k.rng
    groups = [disc(r, R * 0.7) for _ in range(5)]
    flow = r.uniform(0, 6.3)
    for i in range(n):
        g = groups[i % 5]
        p = g + disc(r, 0.11) if r.random() < 0.7 else disc(r, R)
        a = flow + r.normal(0, 1.3)
        dry = r.uniform(0.5, 1.0) if r.random() < 0.03 else 0.0
        k.blade(p - UP * 0.05, a, r.uniform(*L), r.uniform(*W), r.uniform(1.15, 1.52), r.uniform(*droop), dry,
                "lance" if r.random() < 0.2 else "taper", 5)
    return k


def tuft(seed, n=38, L=(0.24, 0.42), W=(0.02, 0.032), R=0.07, spread=0.75, droop=(0.6, 1.5), shape="taper",
         dry=0.04, segs=5, cols=2, seeds=0):
    k = Kit(seed)
    r = k.rng
    for i in range(n):
        a = i * 2.4 + r.normal(0, 0.4)
        q = math.sqrt(r.random())
        d = r.uniform(0.5, 1.0) if r.random() < dry else 0.0
        k.blade(heading(a) * R * q - UP * 0.06, a, r.uniform(*L) * (1.1 - 0.3 * q), r.uniform(*W),
                1.5 - spread * q + r.normal(0, 0.1), r.uniform(*droop), d, shape, segs, cols)
    for i in range(seeds):
        a = r.uniform(0, 6.3)
        t, P, D, hd = k.spine(disc(r, R), a, L[1] * r.uniform(1.15, 1.4), 1.45, 0.35, 8)
        prof = np.where(t > 0.7, np.sin(np.pi * np.clip((t - 0.7) / 0.3, 0, 1)) * 0.022 + 0.006, 0.01)
        prof[-1] = 0
        C = np.stack([np.full_like(t, 0.7), t, np.where(t > 0.7, 1.0, 0.2)], 1)
        for roll in (0, 1.57):
            k.ribbon(P, D, hd, prof, C, t ** 1.5, 2, roll=roll)
    return k


def sparse(seed, n=9):
    """A few separate blades for thin edges and bare soil."""
    k = Kit(seed)
    r = k.rng
    for i in range(n):
        k.blade(disc(r, 0.22) - UP * 0.05, r.uniform(0, 6.3), r.uniform(0.12, 0.28), r.uniform(0.016, 0.026),
                r.uniform(1.1, 1.5), r.uniform(0.4, 1.2), 0.5 if i == 0 else 0.0, "taper", 5)
    return k


# ------------------------------------------------------------------ plants
GREEN = [lin(c) for c in ((0.24, 0.42, 0.12), (0.30, 0.48, 0.13), (0.20, 0.38, 0.15), (0.36, 0.50, 0.14))]
STEM = lin((0.30, 0.40, 0.14))


def pick(r, pal=GREEN, j=0.12):
    return pal[r.integers(len(pal))] * r.uniform(1 - j, 1 + j)


def fern(seed, n=9, L=0.62):
    k = Kit(seed)
    r = k.rng
    for i in range(n):
        a = i * 2.4 + r.normal(0, 0.2)
        q = i / n
        t, P, D, hd = k.spine(heading(a) * 0.03 - UP * 0.03, a, L * r.uniform(0.75, 1.15), 1.35 - 0.6 * q, 1.5, 11, r.normal(0, 0.3))
        col = pick(r)
        k.ribbon(P, D, hd, 0.014 * (1 - t), STEM, t * 0.6)
        for j in range(2, 11):
            env = math.sin(math.pi * (0.1 + 0.9 * t[j])) ** 0.8
            pitch = math.asin(np.clip(D[j][2], -1, 1))
            for s in (-1, 1):
                k.leaf(P[j], hd[j] + s * 1.15, 0.15 * env + 0.02, 0.045 * (0.5 + 0.5 * env), pitch * 0.5, 0.5,
                       col * (0.75 + 0.4 * t[j]), 2, 0.8, t[j] * 0.6 + 0.1, 0.2, t[j] * 0.6, cols=2 if j % 2 else 3)
    return k


def broadleaf(seed, n=8, L=0.34):
    k = Kit(seed)
    r = k.rng
    for i in range(n):
        a = i * 2.4 + r.normal(0, 0.25)
        q = i / n
        h = 0.36 * (1 - 0.6 * q) * r.uniform(0.8, 1.2)
        t, P, D, hd = k.spine(-UP * 0.03, a, h + 0.1, 1.45 - 0.5 * q, 0.4, 3)
        k.tube(P, np.linspace(0.012, 0.008, 4), STEM, 4, 0.3)
        k.leaf(P[-1], a, L * r.uniform(0.8, 1.2), L * 0.62, 0.55 - 0.3 * q, 0.9, pick(r, GREEN[:3]), 6, 0.65, 0.6, 0.3, 0.3)
    return k


def creeper(seed, runners=6, R=0.55):
    """Low runners with paired round leaves hugging the ground."""
    k = Kit(seed)
    r = k.rng
    for i in range(runners):
        a = i * math.tau / runners + r.normal(0, 0.4)
        L = R * r.uniform(0.6, 1.2)
        t = np.linspace(0, 1, 8)
        hd = a + 0.6 * np.sin(t * 3 + i)
        P = np.vstack([[0, 0, 0], np.cumsum(np.stack([np.cos(hd), np.sin(hd), 0 * hd], 1)[:-1] * L / 7, 0)])
        P[:, 2] = 0.02 + 0.02 * np.sin(t * 9 + i)
        k.tube(P, np.linspace(0.008, 0.004, 8), STEM * 0.8, 3)
        col = pick(r, [GREEN[0], GREEN[2], GREEN[1]])
        for j in range(1, 8):
            for s in (-1, 1):
                sz = r.uniform(0.08, 0.14) * (1.15 - 0.4 * t[j])
                k.leaf(P[j], hd[j] + s * r.uniform(0.6, 1.4), sz, sz * 0.8, r.uniform(0.3, 0.9), 0.8,
                       col * r.uniform(0.85, 1.15), 3, 1.0, 0.15, 0.2)
    return k


def blossom(k, c, nrm, R, col, petals=5, wind=0.7):
    nrm = nz(nrm)
    s = nz(np.cross(nrm, [1.0, 0.1, 0]))
    b = np.cross(nrm, s)
    t = np.linspace(0, 1, 6)
    x = np.array([-1, 0, 1.0])[None, :, None]
    prof = np.array([0.15, 0.6, 0.95, 1.0, 0.8, 0.0])[:, None, None] * R * 0.4
    for i in range(petals):
        a = i * math.tau / petals
        d = s * math.cos(a) + b * math.sin(a)
        w = np.cross(nrm, d)
        P = c + d * R * t[:, None, None] + w * x * prof + nrm * (R * 0.35 * t ** 1.3)[:, None, None]
        C = (np.asarray(col) * (0.6 + 0.45 * t)[:, None])[:, None]
        k.strip(P, np.array([0.5, wind]), nz(nrm + UP), C)
    k.lump(c + nrm * R * 0.1, (R * 0.25,) * 3, lin((0.95, 0.72, 0.15)), 5, 2, 0, wind=wind)


def flowers(seed, col, n=6, h=0.36, R=0.05, petals=5):
    k = Kit(seed)
    r = k.rng
    for i in range(10):
        k.leaf(-UP * 0.02, i * 2.4, r.uniform(0.14, 0.22), 0.07, r.uniform(0.6, 1.1), 1.0, pick(r), 4, 0.8, 0.3)
    for i in range(n):
        a = r.uniform(0, 6.3)
        t, P, D, hd = k.spine(disc(r, 0.06), a, h * r.uniform(0.75, 1.2), r.uniform(1.15, 1.5), 0.3, 3)
        k.tube(P, [0.007, 0.006, 0.005, 0.005], STEM, 3, 0.7)
        k.leaf(P[1], a + 1.5, 0.1, 0.04, 0.7, 0.8, pick(r), 3, 0.8, 0.35, 0.2, 0.2)
        blossom(k, P[-1], D[-1] + UP, R * r.uniform(0.8, 1.2), lin(col) * r.uniform(0.85, 1.05), petals)
    return k


# ------------------------------------------------------------------ floor debris
LITTER = [lin(c) for c in ((0.46, 0.32, 0.18), (0.54, 0.41, 0.22), (0.38, 0.27, 0.17), (0.47, 0.43, 0.22), (0.52, 0.32, 0.19))]
BARK = lin((0.40, 0.28, 0.18))
STONE = lin((0.30, 0.28, 0.28))
MOSS = lin((0.30, 0.42, 0.13))


def litter(seed, n=14, R=0.5, L=(0.12, 0.24), pal=LITTER):
    k = Kit(seed)
    r = k.rng
    for i in range(n):
        p = disc(r, R) + UP * (0.012 + 0.002 * i)
        ln = r.uniform(*L)
        k.leaf(p, r.uniform(0, 6.3), ln, ln * r.uniform(0.35, 0.55), r.uniform(0.0, 0.25), r.uniform(-0.2, 0.4),
               pick(r, pal, 0.2), 4, 0.8, 0.0, r.uniform(0.2, 0.7))
    return k


def twigs(seed):
    k = Kit(seed)
    r = k.rng
    for i in range(3):
        a = r.uniform(0, 6.3)
        t = np.linspace(0, 1, 6)
        hd = a + 0.3 * np.sin(t * 4 + i)
        P = disc(r, 0.3) + np.vstack([[0, 0, 0], np.cumsum(np.stack([np.cos(hd), np.sin(hd), 0 * hd], 1)[:-1] * r.uniform(0.08, 0.14), 0)])
        P[:, 2] = 0.02 + 0.015 * np.sin(t * 5)
        k.tube(P, np.linspace(0.02, 0.008, 6), BARK * 1.1, 5)
        q = P[3] + np.outer(np.linspace(0, 0.25, 3), heading(a + 0.7))
        k.tube(q, [0.01, 0.007, 0.004], BARK, 4)
    return k


def root(seed, L=2.4, R=0.11, forks=2):
    """A surface root running along +X that dips in and out of the soil."""
    k = Kit(seed)
    r = k.rng

    def run(p0, a, L, R, n=14, start=True):
        t = np.linspace(0, 1, n)
        ph = r.uniform(0, 6)
        hd = a + 0.45 * np.sin(t * 5 + ph) * t
        P = p0 + np.vstack([[0, 0, 0], np.cumsum(np.stack([np.cos(hd), np.sin(hd), 0 * hd], 1)[:-1] * L / (n - 1), 0)])
        rad = R * (1 - 0.85 * t)
        P[:, 2] = rad * (0.5 + 0.7 * np.sin(t * 8 + ph)) * (1 - t) - 0.12 * t ** 3 + (p0[2] * (1 - t) ** 4)
        if start:
            P[0, 2] = -R * 1.5
        k.tube(P, rad, BARK * (1.05 - 0.3 * t)[:, None], 8, squash=0.8, lump=0.12)
        return P, hd, rad
    P, hd, rad = run(np.array([0, 0, 0.12]), 0.0, L, R)
    for i in range(forks):
        j = 4 + 3 * i
        run(P[j], hd[j] + (0.7 if i % 2 else -0.7), L * 0.45, rad[j] * 0.6, 8, False)
    return k


def stones(seed, n=6, R=0.4, size=(0.04, 0.11), moss=False):
    k = Kit(seed)
    r = k.rng
    for i in range(n):
        s = size[1] if i == 0 else r.uniform(*size) * 0.8
        c = disc(r, R) if i else np.zeros(3)
        k.lump(c + UP * s * 0.15, (s * r.uniform(1, 1.4), s, s * r.uniform(0.55, 0.8)), STONE * r.uniform(0.8, 1.25),
               12 if s > 0.12 else 8, 6 if s > 0.12 else 4, 0.16, MOSS if moss and i < 2 else None)
    return k


def moss(seed):
    """Low irregular mat with a bumpy surface and a feathered edge."""
    k = Kit(seed)
    r = k.rng
    th, rad = np.meshgrid(np.linspace(0, math.tau, 33), np.linspace(0, 1, 9))
    ph = r.uniform(0, 6, 3)
    edge = 0.36 * (1 + 0.25 * np.sin(2 * th + ph[0]) + 0.15 * np.sin(5 * th + ph[1]) + 0.08 * np.sin(9 * th + ph[2]))
    x, y = np.cos(th) * rad * edge * 1.3, np.sin(th) * rad * edge
    bump = np.sin(x * 31 + ph[0]) * np.sin(y * 27 + ph[1]) + 0.5 * np.sin((x + y) * 53)
    z = 0.06 * (1 - rad ** 2) + 0.018 * bump * (1 - rad) - 0.03 * rad ** 6
    P = np.stack([x, y, z], -1)
    N = nz(np.stack([x * 1.5 + 0.3 * np.cos(x * 31 + ph[0]), y * 1.5 + 0.3 * np.cos(y * 27 + ph[1]), np.ones_like(x)], -1))
    C = MOSS * (0.9 + 0.25 * bump - 0.3 * rad)[..., None]
    k.strip(P, np.array([0.5, 0.0]), N, C)
    return k


# name: (builder, family)
KIT = {
    "SM_Grass_MeadowA": (lambda: meadow(1), "Grass"),
    "SM_Grass_MeadowB": (lambda: meadow(2, 48, 0.3, (0.22, 0.42), (0.014, 0.024), (0.6, 1.6)), "Grass"),
    "SM_Grass_Tuft": (lambda: tuft(3), "Grass"),
    "SM_Grass_Tall": (lambda: tuft(4, 32, (0.45, 0.7), (0.022, 0.034), 0.1, 0.6, (0.7, 1.6), "taper", 0.06, 7, seeds=1), "Grass"),
    "SM_Grass_Broad": (lambda: tuft(5, 16, (0.26, 0.42), (0.05, 0.07), 0.06, 0.8, (0.8, 1.5), "lance", 0.05, 6, 3), "Grass"),
    "SM_Grass_Sparse": (lambda: sparse(6), "Grass"),
    "SM_Grass_Dune": (lambda: tuft(7, 26, (0.35, 0.7), (0.016, 0.026), 0.08, 0.7, (0.8, 1.8), "taper", 0.3, 6), "Grass"),
    "SM_Grass_Sedge": (lambda: tuft(8, 36, (0.6, 1.1), (0.03, 0.045), 0.12, 0.5, (0.5, 1.4), "strap", 0.1, 6, 3), "Grass"),
    "SM_Plant_FernSmall": (lambda: fern(11), "Plants"),
    "SM_Plant_Broadleaf": (lambda: broadleaf(12), "Plants"),
    "SM_Plant_Creeper": (lambda: creeper(13), "Plants"),
    "SM_Plant_CreeperB": (lambda: creeper(14, 4, 0.75), "Plants"),
    "SM_Flower_White": (lambda: flowers(15, (0.95, 0.92, 0.82)), "Plants"),
    "SM_Flower_Coral": (lambda: flowers(16, (0.95, 0.45, 0.35), 5, 0.42, 0.06), "Plants"),
    "SM_Flower_Gold": (lambda: flowers(17, (0.98, 0.75, 0.2), 7, 0.28, 0.04, 6), "Plants"),
    "SM_Litter_LeavesA": (lambda: litter(21), "Debris"),
    "SM_Litter_LeavesB": (lambda: litter(22, 8, 0.45, (0.22, 0.36)), "Debris"),
    "SM_Litter_Petals": (lambda: litter(23, 22, 0.6, (0.05, 0.08), [lin((0.95, 0.5, 0.5)), lin((0.9, 0.62, 0.6))]), "Debris"),
    "SM_Litter_Twigs": (lambda: twigs(24), "Debris"),
    "SM_Root_A": (lambda: root(25), "Debris"),
    "SM_Root_B": (lambda: root(26, 1.6, 0.07, 1), "Debris"),
    "SM_Stones_Small": (lambda: stones(27), "Debris"),
    "SM_Stones_Mossy": (lambda: stones(28, 4, 0.45, (0.12, 0.3), True), "Debris"),
    "SM_Moss_Cushion": (lambda: moss(29), "Debris"),
}

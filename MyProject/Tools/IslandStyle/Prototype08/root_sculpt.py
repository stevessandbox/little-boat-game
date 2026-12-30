"""Reusable continuous trunk-and-root geometry. Metres, Z up, any terrain.

`layout` grows a non-crossing set of root spines over a `ground(x, y)`
function. `sculpt` fuses those spines with a trunk spine into one closed
surface through a smooth union of signed distance fields.
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "Prototype03"))
from rock_carve import Noise3, sample, smin, surface_nets  # noqa: E402

# length, radius and rise are multiples of the trunk radius.
# sweep: share of the length spent descending from the trunk to the ground.
# forks: (position along parent, turn in radians, relative length).
FAMILIES = {
    "Buttress": dict(length=4.6, radius=0.50, rise=2.7, sweep=0.68, wander=0.22, forks=[(0.68, 0.55, 0.34)]),
    "Runner": dict(length=6.2, radius=0.40, rise=2.0, sweep=0.5, wander=0.42, forks=[(0.55, 0.6, 0.36), (0.72, -0.55, 0.28)]),
    "Fork": dict(length=4.8, radius=0.45, rise=2.3, sweep=0.6, wander=0.3, forks=[(0.55, 0.7, 0.55)]),
    "Grip": dict(length=3.4, radius=0.36, rise=1.6, sweep=0.72, wander=0.2, forks=[]),
}


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def blur1(v, k=2, n=2):
    for _ in range(n):
        v = np.convolve(np.pad(v, k, mode="edge"), np.ones(2 * k + 1) / (2 * k + 1), "valid")
    return v


class Root:
    def __init__(self, P, R, web, family, parent=-1):
        self.P, self.R, self.web, self.family, self.parent = P, R, web, family, parent


def clearance(xy, R, others):
    d = np.full(len(xy), 99.0)
    for o in others:
        d = np.minimum(d, (np.linalg.norm(xy[:, None] - o.P[None, :, :2], axis=2) - o.R[None] * 1.2 - R[:, None] * 1.2).min(1))
    return d


def grow(ground, start, heading, length, radius, rng, fam, z0, rmin, blocked=None, others=(), turn=0.0, child=False):
    """Grow one root over `ground`."""
    f = FAMILIES[fam]
    n = int(np.clip(length / 0.18, 16, 40))
    t = np.linspace(0, 1, n)
    ph, fr = rng.uniform(0, 6), rng.uniform(0.6, 1.1)
    drift = rng.normal(0, 0.35)
    # Children leave along the parent and curve away gradually.
    a = heading + turn * ss(0.0, 0.4, t) + (drift * t + f["wander"] * np.sin(t * math.tau * fr + ph)) * ss(0.15, 0.55, t)
    step = np.stack([np.cos(a), np.sin(a)], 1) * length / (n - 1)
    s0 = np.asarray(start[:2], float)
    xy = s0 + np.vstack([[0, 0], np.cumsum(step[:-1], 0)])

    def taper(t):
        r = rmin + (radius - rmin) * (1 - t) ** (1.0 if child else 1.15) * (1 + 0.06 * np.sin(t * 8 + ph))
        # Main roots swell gradually out of the trunk wall.
        return r if child else r * (0.55 + 0.45 * ss(0.0, 0.25, t))

    stop = n
    if blocked is not None:
        hit = np.where(blocked(xy[:, 0], xy[:, 1]) & (t > 0.3))[0]
        if len(hit):
            stop = max(hit[0], n // 2)
    if len(others):
        hit = np.where((clearance(xy, taper(t), others) < 0.08) & (t > (0.2 if child else 0.3)))[0]
        if len(hit):
            stop = min(stop, max(hit[0], 6 if child else n // 2))
    if child and stop < n * 0.5:
        return None
    if stop < n:
        u = np.linspace(0, stop - 1, max(stop, 14))
        xy = np.stack([np.interp(u, np.arange(n), xy[:, k]) for k in (0, 1)], 1)
        n = len(xy)
        t = np.linspace(0, 1, n)
    R = taper(t)
    g = np.asarray(ground(xy[:, 0], xy[:, 1]), float)
    gs = blur1(g, 2)
    wave = 0.25 * np.sin(t * math.tau * 1.1 + ph * 2)
    dive = ss(0.68, 1.0, t)
    rest = np.minimum(gs, g + R * 0.5) + R * (0.3 + wave) - (R * 1.8 + 0.12) * dive
    # Concave sweep from inside the trunk down onto the ground.
    span = 0.35 if child else f["sweep"]
    w = (1 - np.clip(t / span, 0, 1)) ** (1.5 if child else 3.0)
    z = rest + (z0 - rest[0]) * w
    z = blur1(z, 2, 2)
    z += (z0 - z[0]) * (1 - ss(0, 0.25, t))
    z = np.minimum(z, np.where(t > 0.85, g - (R + 0.08) * ss(0.85, 1, t) + (1 - ss(0.85, 1, t)), z))
    P = np.column_stack([xy, z])
    # The web fills everything under the spine, so roots stay seated on slopes.
    web = np.maximum(z - g, 0) + R + 0.3
    return Root(P, R, web, fam)


def spread_headings(headings, count, min_frac=0.7):
    """Keep up to `count` headings and push crowded neighbours apart."""
    h = list(np.sort(np.mod(headings, math.tau)))
    while len(h) > count:
        a = np.array(h)
        gap = np.diff(np.append(a, a[0] + math.tau))
        h.pop((int(gap.argmin()) + 1) % len(h))
    a = np.array(h)
    need = math.tau / len(a) * min_frac
    for _ in range(50):
        gap = np.diff(np.append(a, a[0] + math.tau))
        for i in np.where(gap < need)[0]:
            push = (need - gap[i]) / 2
            a[i] -= push
            a[(i + 1) % len(a)] += push
    return a


def layout(ground, axis, tr, count, rng, rmin=0.05, blocked=None, headings=None, top=None):
    """Grow `count` main roots around a trunk.

    axis(z): trunk centre (x, y) at height z. top: highest allowed start.
    """
    if headings is None:
        headings = rng.uniform(0, math.tau) + (np.arange(count) + rng.uniform(-0.15, 0.15, count)) * math.tau / count
    order = ["Buttress", "Runner", "Fork", "Grip", "Buttress", "Fork", "Runner", "Grip"]
    off = int(rng.integers(len(order)))
    mains = []
    for i, h in enumerate(headings):
        fam = order[(off + i) % len(order)]
        f = FAMILIES[fam]
        d = np.array([math.cos(h), math.sin(h)])
        g = float(ground(*(np.asarray(axis(None)) + d * tr * 1.2)))
        z0 = g + tr * f["rise"] * rng.uniform(0.85, 1.15)
        if top is not None:
            z0 = min(z0, top)
        # Anchor between the upper and lower trunk centres so leaning trunks hold the root.
        start = 0.5 * (np.asarray(axis(z0)) + np.asarray(axis(g + (z0 - g) * 0.4))) + d * tr * 0.35
        L = tr * (f["length"] * rng.uniform(0.85, 1.15) + 0.8) + 0.5
        mains.append(grow(ground, start, h, L, tr * f["radius"] * rng.uniform(0.92, 1.08), rng, fam, z0, rmin, blocked, mains))
    roots = list(mains)
    for pi, r in enumerate(mains):
        L = np.linalg.norm(np.diff(r.P[:, :2], axis=0), axis=1).sum()
        side = rng.choice([-1, 1])
        for at, ang, rel in FAMILIES[r.family]["forks"]:
            k = int(at * (len(r.P) - 1))
            dd = r.P[k + 1, :2] - r.P[k - 1, :2]
            others = [o for j, o in enumerate(roots) if j != pi]
            for sgn in (side, -side):
                c = grow(ground, r.P[k], math.atan2(dd[1], dd[0]), max(L * rel, 1.0), r.R[k] * 0.8, rng, r.family, r.P[k, 2], rmin,
                         blocked, others, ang * sgn * rng.uniform(0.9, 1.15), True)
                if c is not None:
                    c.parent = pi
                    roots.append(c)
                    break
    return roots


class Volume:
    def __init__(self, lo, hi, v):
        self.lo, self.v = np.asarray(lo, float), v
        self.shape = tuple(int(s) for s in np.ceil((np.asarray(hi) - self.lo) / v).astype(int) + 1)
        self.D = np.full(self.shape, 10.0, np.float32)
        self.ax = [(self.lo[k] + np.arange(self.shape[k]) * v).astype(np.float32) for k in range(3)]

    def box(self, lo, hi):
        i0 = np.clip(np.floor((lo - self.lo) / self.v).astype(int), 0, self.shape)
        i1 = np.clip(np.ceil((hi - self.lo) / self.v).astype(int) + 1, 0, self.shape)
        return i0, i1

    def chain(self, P, R, web, pad, flute=None):
        e = R.max() * 1.8 + pad
        o, o1 = self.box(P.min(0) - [e, e, e + (0 if web is None else web.max())], P.max(0) + e)
        D = np.full(tuple(o1 - o), 10.0, np.float32)
        for i in range(len(P) - 1):
            a, b = P[i], P[i + 1]
            e = max(R[i], R[i + 1]) * 1.8 + pad
            dn = 0 if web is None else max(web[i], web[i + 1])
            i0, i1 = self.box(np.minimum(a, b) - [e, e, e + dn], np.maximum(a, b) + e)
            i0, i1 = np.maximum(i0, o), np.minimum(i1, o1)
            x = self.ax[0][i0[0]:i1[0]][:, None, None] - a[0]
            y = self.ax[1][i0[1]:i1[1]][None, :, None] - a[1]
            z = self.ax[2][i0[2]:i1[2]][None, None, :] - a[2]
            ab = b - a
            if web is not None:
                t = np.clip((x * ab[0] + y * ab[1]) / max(ab[0] ** 2 + ab[1] ** 2, 1e-8), 0, 1)
                r = R[i] + (R[i + 1] - R[i]) * t
                w = web[i] + (web[i + 1] - web[i]) * t
                dz = z - ab[2] * t
                # Spread outward below the spine, like a foot settling into soil.
                foot = 1.0 + 0.3 * np.clip((-dz - r * 0.3) / (r * 2.0 + 0.15), 0, 1)
                dzc = np.where(dz < 0, np.minimum(dz + w, 0), dz)
                h = np.sqrt((x - ab[0] * t) ** 2 + (y - ab[1] * t) ** 2) / foot
                d = np.sqrt(h ** 2 + dzc ** 2) - r
            else:
                t = np.clip((x * ab[0] + y * ab[1] + z * ab[2]) / (ab @ ab), 0, 1)
                r = R[i] + (R[i + 1] - R[i]) * t
                qx, qy, qz = x - ab[0] * t, y - ab[1] * t, z - ab[2] * t
                if flute is not None:
                    amp, ph = flute
                    am = amp[i] + (amp[i + 1] - amp[i]) * t
                    r = r * (1 + am * np.sin(np.arctan2(qy, qx) * 5 + ph + (a[2] + ab[2] * t) * 0.5))
                d = np.sqrt(qx ** 2 + qy ** 2 + qz ** 2) - r
            loc = tuple(slice(p - q, p1 - q) for p, p1, q in zip(i0, i1, o))
            D[loc] = np.minimum(D[loc], d)
        return tuple(slice(p, p1) for p, p1 in zip(o, o1)), D

    def add(self, P, R, web=None, k=0.0, flute=None):
        sl, D = self.chain(np.asarray(P, float), np.asarray(R, float), web, max(k, 0.5) + 3 * self.v, flute)
        self.D[sl] = smin(self.D[sl], D, k)


def sculpt(trunk_P, trunk_R, roots, tr, v, ground, seed=0, flute=None, collars=()):
    """Fuse trunk and roots into one surface. Returns (vertices, quads, volume)."""
    trunk_P, trunk_R = np.asarray(trunk_P, float), np.asarray(trunk_R, float)
    pts = np.vstack([trunk_P] + [r.P for r in roots] + [np.asarray(c[0]) for c in collars])
    m = trunk_R.max() + tr + 0.3
    vol = Volume(pts.min(0) - m, pts.max(0) + m, v)
    vol.add(trunk_P, trunk_R, flute=flute)
    for P, R in collars:
        vol.add(P, R, k=tr * 0.4)
    for r in roots:
        vol.add(r.P, r.R, r.web, k=max(tr * (0.38 if r.parent < 0 else 0.2), 2.5 * v))
    idx = np.argwhere(np.abs(vol.D) < tr * 0.4)
    Q = (vol.lo + idx * v).astype(np.float32)
    n1, n2 = Noise3(seed), Noise3(seed + 1)
    f = 1.2 / tr
    vol.D[tuple(idx.T)] += (n1(Q[:, 0] * f, Q[:, 1] * f, Q[:, 2] * f * 0.45) * 0.06 * tr
                            + n2(Q[:, 0] * f * 2.6, Q[:, 1] * f * 2.6, Q[:, 2] * f * 1.6) * min(0.025 * tr, 0.02))
    # Close the hidden underside a little below the soil.
    G = np.asarray(ground(*np.meshgrid(vol.ax[0], vol.ax[1], indexing="ij")), np.float32)
    vol.D = np.maximum(vol.D, (G - 0.45)[..., None] - vol.ax[2][None, None])
    for ax in range(3):
        for e in (0, -1):
            s = [slice(None)] * 3
            s[ax] = e
            vol.D[tuple(s)] = 1.0
    V, Qd = surface_nets(vol.D, vol.lo, v)
    return V, Qd, vol


def occlusion(vol, P, N, tr):
    occ = np.zeros(len(P))
    for s in (0.2, 0.45):
        dist = min(s * tr + 0.05, 0.5)
        occ += np.clip(sample(vol.D, vol.lo, vol.v, P + N * dist) / dist, 0, 1) / 2
    return occ

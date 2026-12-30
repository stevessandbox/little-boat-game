"""Reusable terrain fitting for trees and roots. Layout space, metres, Z up.

`Terrain` samples a heightfield. `root_variants` holds a small set of reusable
root shapes described in plan view. `grow` drapes one variant over the sampled
terrain and `tube` turns the draped spine into geometry.
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "Prototype03"), str(HERE.parent / "Prototype06")]
import foliage_build as fb  # noqa: E402

SAVED = HERE.parents[2] / "Saved" / "IslandStyle" / "Prototype07"
TREES = {"SM_TreeHero": (1.3, 8), "SM_TreeTall": (0.8, 6), "SM_TreeSpread": (0.8, 6), "SM_TreeFlower": (0.55, 5)}


class Terrain:
    """Bilinear sampler for a square heightfield; row index grows with +y."""

    def __init__(self, H, origin, step):
        self.H, self.o, self.step = H, origin, step

    def __call__(self, x, y):
        n = self.H.shape[0] - 1.001
        fx = np.clip((np.asarray(x, float) - self.o) / self.step, 0, n)
        fy = np.clip((np.asarray(y, float) - self.o) / self.step, 0, n)
        i, j = fx.astype(int), fy.astype(int)
        tx, ty = fx - i, fy - j
        H = self.H
        return (H[j, i] * (1 - tx) + H[j, i + 1] * tx) * (1 - ty) + (H[j + 1, i] * (1 - tx) + H[j + 1, i + 1] * tx) * ty

    def ring(self, x, y, r, n=24):
        a = np.linspace(0, math.tau, n, endpoint=False)
        return self(x + np.cos(a) * r, y + np.sin(a) * r)

    def slope(self, x, y, r=2.0):
        gx = (self(x + r, y) - self(x - r, y)) / (2 * r)
        gy = (self(x, y + r) - self(x, y - r)) / (2 * r)
        return float(np.hypot(gx, gy))


def island_terrain():
    """Heights read back from the actual landscape (Unreal rows flipped to layout)."""
    return Terrain(np.fromfile(SAVED / "heights.bin", np.float32).reshape(505, 505)[::-1].astype(float) / 100, -201.6, 0.8)


def spines(mesh):
    """Recover the tube spines of a Prototype 03 mesh and the vertex ranges they own."""
    rec, orig = [], fb.Mesh.tube

    def spy(self, pts, radii, *a, **k):
        s = self.count
        orig(self, pts, radii, *a, **k)
        rec.append((np.array(pts, float), np.array(radii, float), s, self.count))
    fb.Mesh.tube = spy
    try:
        m = fb.VEG[mesh]()
    finally:
        fb.Mesh.tube = orig
    return m, rec


def to_world(P, pos, yaw, s):
    c, n = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    P = np.asarray(P, float) * s
    return np.stack([P[:, 0] * c - P[:, 1] * n, P[:, 0] * n + P[:, 1] * c, P[:, 2]], 1) + pos


# ------------------------------------------------------------------ variants
# length and radius are multiples of the trunk radius; bend is lateral wander;
# forks are (position along parent, angle, relative length).
VARIANTS = {
    "Buttress": dict(length=4.6, radius=0.46, bend=0.10, flare=1.5, forks=[(0.5, 0.55, 0.45)]),
    "Runner": dict(length=6.2, radius=0.30, bend=0.16, flare=1.0, forks=[(0.4, -0.6, 0.4), (0.65, 0.5, 0.3)]),
    "Fork": dict(length=4.4, radius=0.38, bend=0.12, flare=1.2, forks=[(0.38, 0.75, 0.65)]),
    "Grip": dict(length=3.2, radius=0.42, bend=0.08, flare=1.6, forks=[]),
}


def smooth(v, k=2):
    p = np.pad(v, k, mode="edge")
    return np.convolve(p, np.ones(2 * k + 1) / (2 * k + 1), "valid")


def grow(ground, start, heading, length, radius, rng, bend=0.12, lift=0.0, z0=None, n=None, blocked=None):
    """Drape one root over `ground`. Returns (spine, radius).

    The spine leaves `start` at height `lift` above ground, settles so that
    about half the root is buried, and dives below the surface at the tip.
    """
    n = n or int(np.clip(length / 0.22, 10, 26))
    t = np.linspace(0, 1, n)
    ph, f = rng.uniform(0, 6), rng.uniform(0.7, 1.4)
    curve = rng.normal(0, 0.5)
    a = heading + curve * t + bend * 4 * np.sin(t * math.tau * f + ph) * np.minimum(t * 3, 1)
    step = np.stack([np.cos(a), np.sin(a)], 1) * length / (n - 1)
    xy = np.asarray(start[:2], float) + np.vstack([[0, 0], np.cumsum(step[:-1], 0)])
    if blocked is not None:
        hit = np.where(blocked(xy[:, 0], xy[:, 1]) & (t > 0.2))[0]
        if len(hit):
            m = max(hit[0], 6)
            xy, t, n = xy[:m], np.linspace(0, 1, m), m
    R = radius * (1 - 0.9 * t ** 0.7) * (1 + 0.08 * np.sin(t * 11 + ph))
    g = ground(xy[:, 0], xy[:, 1])
    gs = smooth(g, 1)
    wave = 0.25 * np.sin(t * math.tau * 1.3 + ph * 2)
    dive = np.clip((t - 0.72) / 0.28, 0, 1)
    z = gs + R * (0.0 + wave) - (R * 1.6 + 0.12) * dive ** 1.5
    if z0 is None:
        z0 = g[0] + lift
    w = (1 - np.clip(t / 0.45, 0, 1)) ** 2
    z = z + (z0 - z[0]) * w
    # Never let the underside clear the ground once the root has settled.
    settled = t > 0.4
    z[settled] = np.minimum(z[settled], g[settled] + R[settled] * 0.35)
    return np.column_stack([xy, z]), R


def root_system(ground, centre, trunk_r, headings, rng, blocked=None, base_z=None):
    """Grow a full set of roots around a trunk. Returns a list of (spine, radius, flare)."""
    out = []
    names = list(VARIANTS)
    for i, h in enumerate(headings):
        v = VARIANTS[names[(i + int(rng.integers(2))) % len(names)]]
        L = trunk_r * v["length"] * rng.uniform(0.8, 1.2) + 0.6
        R = trunk_r * v["radius"] * rng.uniform(0.85, 1.15)
        d = np.array([math.cos(h), math.sin(h)])
        p0 = np.asarray(centre[:2]) + d * trunk_r * 0.45
        g0 = float(ground(*p0))
        z0 = max(g0, base_z if base_z is not None else g0) + trunk_r * rng.uniform(1.3, 1.8)
        P, Rs = grow(ground, p0, h, L + trunk_r, R, rng, v["bend"], z0=z0, blocked=blocked)
        out.append((P, Rs, v["flare"]))
        for at, ang, rel in v["forks"]:
            k = int(at * (len(P) - 1))
            dd = P[k + 1, :2] - P[k, :2]
            Q, Rq = grow(ground, P[k], math.atan2(dd[1], dd[0]) + ang * rng.uniform(0.8, 1.2), L * rel, Rs[k] * 0.7, rng,
                         v["bend"], z0=P[k, 2], blocked=blocked)
            out.append((Q, Rq, 1.0))
    return out


def tube(m, P, R, flare=1.0, sides=10, ground=None, seed=0):
    """Root tube on a foliage_build.Mesh using the shared bark atlas cell.

    The section is taller near the trunk, flattens and spreads where it meets
    the soil, and darkens toward the ground line.
    """
    n = len(P)
    D = np.gradient(P, axis=0)
    D /= np.linalg.norm(D, axis=1, keepdims=True)
    side = np.cross(D, [0, 0, 1.0])
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    up = np.cross(side, D)
    ang = np.linspace(0, math.tau, sides + 1)
    c, s = np.cos(ang)[None, :, None], np.sin(ang)[None, :, None]
    t = np.linspace(0, 1, n)[:, None, None]
    tall = 0.8 + (flare - 0.8) * (1 - t) ** 2.5
    wide = 1.0 + 0.25 * t
    lump = 1 + 0.07 * np.sin(ang[None, :, None] * 3 + t * 9 + seed)
    r = R[:, None, None] * lump
    # The lower half reaches further down so the root stays seated in soil.
    low = np.where(s < 0, 1.5, 1.0)
    V = P[:, None] + side[:, None] * c * r * wide + up[:, None] * s * r * tall * low
    N = side[:, None] * c + up[:, None] * s
    C = np.ones(V.shape) * (0.95 - 0.15 * t)
    if ground is not None:
        dz = V[..., 2] - ground(V[..., 0], V[..., 1])
        C = C * (0.6 + 0.4 * np.clip(dz / 0.25, 0, 1))[..., None]
    k = 0
    while k < n - 1:
        e = min(n - 1, k + 3)
        u, v = np.meshgrid(np.linspace(0, 1, sides + 1), np.linspace(0, 1, e - k + 1))
        m.grid(V[k:e + 1], fb.cell_uv("bark", u, v, 0.04), N[k:e + 1], C[k:e + 1])
        k = e

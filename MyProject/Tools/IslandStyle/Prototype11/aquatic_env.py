"""Bake any body of water into the grid read by UAquaticEnvironment.

Works in Unreal axes (X, Y) but in metres; output is in centimetres.
"""
import math

import numpy as np


def _blur(A, r):
    for _ in range(2):
        for ax in (0, 1):
            P = np.pad(A, [(r + 1, r) if a == ax else (0, 0) for a in (0, 1)], mode="edge")
            c = np.cumsum(P, axis=ax, dtype=np.float64)
            n = 2 * r + 1
            A = (np.take(c, range(n, c.shape[ax]), ax) - np.take(c, range(0, c.shape[ax] - n), ax)) / n
    return A


class EnvBaker:
    def __init__(self, x0, y0, x1, y1, cell=0.5, water=0.0):
        self.x0, self.y0, self.cell, self.water = x0, y0, cell, water
        self.nx, self.ny = int(round((x1 - x0) / cell)) + 1, int(round((y1 - y0) / cell)) + 1
        self.X, self.Y = np.meshgrid(x0 + np.arange(self.nx) * cell, y0 + np.arange(self.ny) * cell)
        self.floor = np.full(self.X.shape, -10.0)
        self.cover = self.floor.copy()
        self.layers = {k: np.zeros(self.X.shape) for k in ("coral", "weed", "rock")}
        self.items = []

    def set_ground(self, ground, rock):
        """`ground` and `rock` map arrays of X, Y to heights. Each cell keeps
        the highest of several samples."""
        o = self.cell / 3
        G = np.max([ground(self.X + a, self.Y + b) for a in (-o, 0, o) for b in (-o, 0, o)], 0)
        R = np.max([rock(self.X + a, self.Y + b) for a in (-o, 0, o) for b in (-o, 0, o)], 0)
        self.floor = np.maximum(G, R)
        self.cover = self.floor.copy()
        self.layers["rock"] = (R > G + 0.2).astype(float)

    def _disc(self, x, y, r):
        i0, i1 = max(0, int((x - r - self.x0) / self.cell)), min(self.nx, int((x + r - self.x0) / self.cell) + 2)
        j0, j1 = max(0, int((y - r - self.y0) / self.cell)), min(self.ny, int((y + r - self.y0) / self.cell) + 2)
        sl = (slice(j0, max(j0, j1)), slice(i0, max(i0, i1)))
        return sl, np.hypot(self.X[sl] - x, self.Y[sl] - y)

    def add(self, kind, x, y, base, height, radius, hard=None):
        """One plant, coral or rock. Hard items block swimming."""
        hard = kind != "weed" if hard is None else hard
        sl, d = self._disc(x, y, radius + self.cell)
        inside = d <= max(radius * 0.8, self.cell * 0.75)
        if hard:
            self.cover[sl] = np.where(inside, np.maximum(self.cover[sl], base + height), self.cover[sl])
        self.layers[kind][sl] = np.where(inside, 1.0, self.layers[kind][sl])
        if height > 0.35 and self.x0 < x < self.X[0, -1] and self.y0 < y < self.Y[-1, 0]:
            self.items.append((kind, x, y, base + height, radius, height))

    def add_points(self, kind, P):
        """Hard cover given as surface points (n, 3)."""
        i = np.round((P[:, 0] - self.x0) / self.cell).astype(int)
        j = np.round((P[:, 1] - self.y0) / self.cell).astype(int)
        ok = (i >= 0) & (j >= 0) & (i < self.nx) & (j < self.ny)
        np.maximum.at(self.cover, (j[ok], i[ok]), P[ok, 2])
        self.layers[kind][j[ok], i[ok]] = 1.0

    def add_rock_feature(self, x, y, top, radius):
        self.items.append(("rock", x, y, top, radius, 10.0))

    def features(self, spacing=2.5):
        """The most prominent item of each kind per neighbourhood."""
        out = []
        for kind, x, y, top, r, h in sorted(self.items, key=lambda i: -i[5] * (0.5 + i[4])):
            if all(k != kind or math.hypot(x - a, y - b) > spacing for k, a, b, *_ in out):
                out.append((kind, x, y, top, r))
        return out

    def density(self):
        r = max(1, int(1.5 / self.cell))
        return {k: np.clip(_blur(v, r) * 2.2, 0, 1) for k, v in self.layers.items()}

    def export(self):
        cm = lambda A: np.round(np.minimum(A, self.water + 2) * 100).astype(int).ravel().tolist()
        d = self.density()
        return dict(origin=[self.x0 * 100, self.y0 * 100], cell=self.cell * 100, nx=self.nx, ny=self.ny, water=self.water * 100,
                    floor=cm(self.floor), cover=cm(self.cover),
                    **{k: (v * 255).astype(int).ravel().tolist() for k, v in d.items()},
                    features=[dict(type=k, p=[round(x * 100), round(y * 100), round(t * 100)], r=round(r * 100)) for k, x, y, t, r in self.features()])

"""Environment-agnostic helpers for authoring ground cover on a heightfield.

A Field is a square grid of float layers in layout space (metres, row = +y).
A composition script fills layers such as density, moisture and blocked, then
uses scatter() and cluster() to emit instances. Output is in Unreal space.
"""
import json
import math

import numpy as np
from PIL import Image


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def vnoise(x, y, seed):
    g = np.random.default_rng(seed).uniform(-1, 1, (128, 128))
    fx, fy = np.floor(x), np.floor(y)
    tx, ty = x - fx, y - fy
    tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
    i, j = fx.astype(int) % 128, fy.astype(int) % 128
    i1, j1 = (i + 1) % 128, (j + 1) % 128
    return (g[j, i] * (1 - tx) + g[j, i1] * tx) * (1 - ty) + (g[j1, i] * (1 - tx) + g[j1, i1] * tx) * ty


def fbm(x, y, size, seed, octaves=3):
    """Fractal noise in roughly -1..1; `size` is the feature size in metres."""
    tot, amp, nrm = 0.0, 1.0, 0.0
    for o in range(octaves):
        f = 2.07 ** o / size
        tot = tot + amp * vnoise(x * f + 17.3 * o, y * f, seed + o)
        nrm += amp
        amp *= 0.5
    return tot / nrm


class Field:
    def __init__(self, half, res, height_fn, seed=0):
        self.half, self.res, self.cell = half, res, 2 * half / res
        a = -half + (np.arange(res) + 0.5) * self.cell
        self.X, self.Y = np.meshgrid(a, a)
        self.height = height_fn
        self.H = height_fn(self.X, self.Y)
        self.rng = np.random.default_rng(seed)
        self.layers = {}
        self.out = {}

    def __getitem__(self, k):
        return self.layers[k]

    def __setitem__(self, k, v):
        self.layers[k] = v

    def zeros(self):
        return np.zeros(self.H.shape)

    def noise(self, size, seed):
        return fbm(self.X, self.Y, size, seed)

    def idx(self, x, y):
        return (np.clip(((np.asarray(x) + self.half) / self.cell).astype(int), 0, self.res - 1),
                np.clip(((np.asarray(y) + self.half) / self.cell).astype(int), 0, self.res - 1))

    def at(self, k, x, y):
        A = self.layers[k] if isinstance(k, str) else k
        i, j = self.idx(x, y)
        return A[j, i]

    def window(self, x, y, r):
        i0, j0 = self.idx(x - r, y - r)
        i1, j1 = self.idx(x + r, y + r)
        w = (slice(j0, j1 + 1), slice(i0, i1 + 1))
        return w, np.hypot(self.X[w] - x, self.Y[w] - y)

    def stamp(self, k, x, y, r0, r1, amount=1.0):
        """Max-blend a soft disc into a layer."""
        w, d = self.window(x, y, r1)
        self.layers[k][w] = np.maximum(self.layers[k][w], (1 - ss(r0, r1, d)) * amount)

    def points(self, k, P):
        i, j = self.idx(P[:, 0], P[:, 1])
        self.layers[k][j, i] = 1.0

    def blur(self, A, r):
        s = r / self.cell
        f = np.fft.fftfreq(self.res)
        g = np.exp(-2 * (math.pi * s) ** 2 * (f[:, None] ** 2 + f[None] ** 2))
        return np.clip(np.real(np.fft.ifft2(np.fft.fft2(A) * g)), 0, None)

    def distance(self, A, limit):
        """Approximate distance in metres from occupied cells (chamfer)."""
        D = np.where(A > 0.5, 0.0, limit)
        c, d = self.cell, self.cell * 1.414
        for _ in range(int(limit / c) + 1):
            P = np.pad(D, 1, constant_values=limit)
            for dy, dx, w in ((0, 1, c), (0, -1, c), (1, 0, c), (-1, 0, c), (1, 1, d), (1, -1, d), (-1, 1, d), (-1, -1, d)):
                D = np.minimum(D, P[1 + dy:self.res + 1 + dy, 1 + dx:self.res + 1 + dx] + w)
        return D

    def normal(self, x, y, e=0.5):
        gx = (self.height(x + e, y) - self.height(x - e, y)) / (2 * e)
        gy = (self.height(x, y + e) - self.height(x, y - e)) / (2 * e)
        n = np.array([-gx, -gy, 1.0])
        return n / np.linalg.norm(n)

    # ------------------------------------------------------------ emission
    def free(self, x, y, pad=0.0):
        if pad <= 0:
            return self.at("blocked", x, y) < 0.5
        return self.at("clearance", x, y) >= pad

    def emit(self, mesh, x, y, s=1.0, yaw=None, align=0.5, sink=0.0, sz=None):
        yaw = self.rng.uniform(0, math.tau) if yaw is None else yaw
        n = self.normal(x, y) * [align, align, 1]
        n /= np.linalg.norm(n)
        f = np.array([math.cos(yaw), math.sin(yaw), 0])
        f -= n * f.dot(n)
        f /= np.linalg.norm(f)
        z = float(self.height(x, y)) - sink
        sz = s if sz is None else sz
        # Unreal: mirror Y, centimetres.
        self.out.setdefault(mesh, []).append([round(v, 4) for v in (
            x * 100, -y * 100, z * 100, f[0], -f[1], f[2], n[0], -n[1], n[2], s, sz)])

    def candidates(self, spacing, bounds=None):
        x0, y0, x1, y1 = bounds or (-self.half, -self.half, self.half, self.half)
        gx, gy = np.meshgrid(np.arange(x0, x1, spacing), np.arange(y0, y1, spacing))
        return gx.ravel() + self.rng.random(gx.size) * spacing, gy.ravel() + self.rng.random(gx.size) * spacing

    def cluster(self, meshes, x, y, n, r, srange, pad=0.3, align=0.6, sink=0.0, accept=None, stretch=1.6):
        """An elongated, uneven group around (x, y); members shrink outward."""
        a = self.rng.uniform(0, math.pi)
        made = 0
        for _ in range(n * 3):
            if made >= n:
                break
            u, v = self.rng.normal(0, r * 0.55) * stretch, self.rng.normal(0, r * 0.55) / stretch
            px, py = x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a)
            if not self.free(px, py, pad) or (accept and not accept(px, py)):
                continue
            q = min(1.0, math.hypot(u, v) / (r * 1.5))
            s = (srange[1] + (srange[0] - srange[1]) * q) * self.rng.uniform(0.85, 1.15)
            self.emit(meshes[self.rng.integers(len(meshes))], px, py, s, align=align, sink=sink)
            made += 1
        return made

    def save_mask(self, path, *layers):
        A = np.stack([np.clip(self.layers[k] if isinstance(k, str) else k, 0, 1) for k in layers], -1)[::-1]
        Image.fromarray((A * 255 + 0.5).astype(np.uint8)).save(path)

    def save(self, path, **meta):
        path.write_text(json.dumps(dict(mask_half=self.half, instances=self.out, **meta), separators=(",", ":")))

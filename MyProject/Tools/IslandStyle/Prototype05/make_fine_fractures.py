"""Sparse hairline cracks and small chips for the material.

Output T_FineFracture05_Masks: R/G normal xy, B crack coverage. Features are
grouped in a few loose clusters and most of the tile is empty.
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "Prototype04"))
import make_rock_textures as tx  # noqa: E402

OUT = tx.OUT.parent.parent / "Prototype05" / "source"
S = 2048
rng = np.random.default_rng(505)
crack = Image.new("L", (S, S), 0)
chip = Image.new("F", (S, S), 0.0)
dc = ImageDraw.Draw(crack)
H = np.zeros((S, S), np.float32)


def seg(p, q, w, val):
    for ox in (-S, 0, S):
        for oy in (-S, 0, S):
            dc.line([(p[0] + ox, p[1] + oy), (q[0] + ox, q[1] + oy)], fill=int(val), width=max(1, int(round(w))))


def hairline(x, y, a0, L, w, depth=0):
    n = int(rng.integers(6, 14))
    a = a0
    for i in range(n):
        e = i / n
        env = (1 - e) if depth else math.sin(math.pi * (0.08 + 0.9 * e))
        a = a0 + 0.5 * (a - a0) + rng.normal(0, 0.3)
        st = L / n * rng.uniform(0.5, 1.5)
        nx, ny = x + math.cos(a) * st, y + math.sin(a) * st
        if rng.random() > 0.08:  # occasional gaps
            seg((x, y), (nx, ny), 1 + w * env * rng.uniform(0.6, 1.3), 255 * (0.35 + 0.65 * env))
        if depth == 0 and rng.random() < 0.1:
            hairline(nx, ny, a + rng.choice([-1, 1]) * rng.uniform(0.5, 1.0), L * 0.4, w * 0.7, 1)
        x, y = nx, ny


def flake(x, y, r):
    """A small angular spall: a tilted polygon floor."""
    k = int(rng.integers(4, 7))
    ang = np.sort(rng.uniform(0, math.tau, k))
    rad = r * rng.uniform(0.5, 1.2, k)
    R = int(r * 1.3) + 2
    im = Image.new("L", (2 * R, 2 * R), 0)
    ImageDraw.Draw(im).polygon([(R + math.cos(a) * q, R + math.sin(a) * q * 0.7) for a, q in zip(ang, rad)], fill=255)
    yy, xx = np.mgrid[-R:R, -R:R] / r
    g = rng.uniform(0, math.tau)
    val = (np.asarray(im) / 255) * np.clip(0.5 + 0.5 * (xx * math.cos(g) + yy * math.sin(g)), 0.1, 1)
    iy = (np.arange(-R, R) + int(y)) % S
    ix = (np.arange(-R, R) + int(x)) % S
    H[np.ix_(iy, ix)] = np.minimum(H[np.ix_(iy, ix)], -val)


for cx, cy in ((400, 500), (1400, 1300), (700, 1650), (1600, 350)):
    a0 = math.pi / 2 + rng.normal(0, 0.5)
    for _ in range(int(rng.integers(2, 5))):
        hairline(cx + rng.normal(0, 140), cy + rng.normal(0, 140), a0 + rng.normal(0, 0.4), rng.uniform(120, 380), rng.uniform(2.5, 5))
    for _ in range(int(rng.integers(4, 9))):
        flake(cx + rng.normal(0, 180), cy + rng.normal(0, 180), rng.uniform(8, 26))
for _ in range(4):
    hairline(*rng.uniform(0, S, 2), rng.uniform(0, math.tau), rng.uniform(100, 250), 3)

C = tx.blur(np.asarray(crack, np.float32) / 255, 1.2)
h = tx.blur(H, 1.5) * 0.5 - C
nm = tx.normal_map(h, 5)
out = np.dstack([nm[..., 0], nm[..., 1], np.clip(C * 1.3, 0, 1)])
Image.fromarray((out * 255 + 0.5).astype(np.uint8)).save(OUT / "T_FineFracture05_Masks.png")
print("coverage", (C > 0.2).mean())

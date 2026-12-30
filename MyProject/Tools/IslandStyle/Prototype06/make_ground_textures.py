"""Tileable forest-floor layers for Prototype 06. System Python (numpy, PIL).

Each layer writes T_<Layer>_Albedo (sRGB, alpha = height for height blending)
and T_<Layer>_Normal (DirectX, linear). One tile covers about 3 metres.
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "Prototype03"))
from make_textures import cells, fbm, leaf_poly, mix, normal_map, ss  # noqa: E402

OUT = HERE.parents[2] / "Saved" / "IslandStyle" / "Prototype06" / "source"
S = 1024
K = 2  # supersampling


def blur(a, r):
    """Wrapped gaussian blur."""
    f = np.fft.fftfreq(a.shape[0])
    g = np.exp(-2 * (math.pi * r) ** 2 * (f[:, None] ** 2 + f[None] ** 2))
    return np.real(np.fft.ifft2(np.fft.fft2(a) * g))


class Canvas:
    def __init__(self, col, h, seed):
        self.rng = np.random.default_rng(seed)
        self.c = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).resize((S * K, S * K), Image.BICUBIC)
        self.h = Image.fromarray((np.clip(h, 0, 1) * 255).astype(np.uint8)).resize((S * K, S * K), Image.BICUBIC)
        self.dc, self.dh = ImageDraw.Draw(self.c), ImageDraw.Draw(self.h)

    def offsets(self, x, y, r):
        for ox in (-S, 0, S):
            for oy in (-S, 0, S):
                if -r < x + ox < S + r and -r < y + oy < S + r:
                    yield ox, oy

    def poly(self, pts, col, h, x, y, r):
        c = tuple(int(np.clip(v, 0, 1) * 255) for v in col)
        for ox, oy in self.offsets(x, y, r):
            q = [((px + ox) * K, (py + oy) * K) for px, py in pts]
            self.dc.polygon(q, fill=c)
            self.dh.polygon(q, fill=int(np.clip(h, 0, 1) * 255))

    def leaf(self, x, y, a, L, W, col, h, bend=0.0, shape=0.8):
        col = np.asarray(col)
        l, r, m = leaf_poly(x, y, a, L, W, 6, bend, shape)
        self.poly([(px + 2, py + 3) for px, py in l + r[::-1]], col * 0.8, h - 0.08, x, y, L + 10)
        self.poly(m + l[::-1], col * 1.08, h, x, y, L + 10)
        self.poly(m + r[::-1], col * 0.88, h - 0.03, x, y, L + 10)

    def pebble(self, x, y, R, col, h):
        n = self.rng.integers(6, 10)
        a = np.sort(self.rng.uniform(0, math.tau, n))
        rr = R * self.rng.uniform(0.75, 1.15, n)
        e = self.rng.uniform(0.6, 1.0)
        P = np.stack([np.cos(a) * rr, np.sin(a) * rr * e], 1)
        col = np.asarray(col)
        self.poly(P + [x + R * 0.2, y + R * 0.25], col * 0.4, h - 0.1, x, y, R * 2)
        self.poly(P + [x, y], col * 0.85, h, x, y, R * 2)
        self.poly(P * 0.65 + [x - R * 0.15, y - R * 0.15], col * 1.1, h + 0.08, x, y, R * 2)

    def rootlet(self, x, y, a, L, W, col, h):
        col = np.asarray(col)
        for i in range(int(L / 4)):
            t = i * 4 / L
            a += self.rng.normal(0, 0.18)
            nx, ny = x + math.cos(a) * 4, y + math.sin(a) * 4
            w = max(0.8, W * (1 - 0.8 * t))
            px, py = -math.sin(a) * w, math.cos(a) * w
            q = [(x + px, y + py), (nx + px + math.cos(a), ny + py + math.sin(a)), (nx - px + math.cos(a), ny - py + math.sin(a)), (x - px, y - py)]
            self.poly(q, col * (0.9 + 0.2 * math.sin(i)), h, x, y, 12)
            x, y = nx % S, ny % S

    def done(self):
        c = np.asarray(self.c.resize((S, S), Image.LANCZOS)) / 255.0
        h = np.asarray(self.h.resize((S, S), Image.LANCZOS)) / 255.0
        return c, h


def finish(name, col, h, strength=5.0):
    h = blur(h, 1.0)
    cav = np.clip((h - blur(h, 10)) * 2.2, -0.3, 0.2)
    col = col * (1 + cav)[..., None]
    hn = (h - np.percentile(h, 2)) / (np.percentile(h, 98) - np.percentile(h, 2))
    rgba = np.dstack([col, hn])
    Image.fromarray((np.clip(rgba, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(OUT / f"T_{name}_Albedo.png")
    Image.fromarray((normal_map(h, strength) * 255 + 0.5).astype(np.uint8)).save(OUT / f"T_{name}_Normal.png")
    print(name, col.reshape(-1, 3).mean(0).round(3))
    return col


def earth(seed, lo, hi):
    b = fbm(S, seed, 5, 6)
    e, idv, d = cells(S, 48, seed + 1, 1.2)
    grain = fbm(S, seed + 2, 128, 3)
    mid = fbm(S, seed + 3, 24, 4)
    clod = (1 - ss(0.1, 0.7, d)) * idv * ss(0.4, 0.6, mid)
    t = np.clip((b - 0.3) * 2.0 + (mid - 0.5) * 1.3 + (clod - 0.1) * 0.3 + (grain - 0.5) * 0.9 + 0.1, 0, 1)
    return mix(lo, hi, t), 0.25 * b + 0.25 * mid + 0.1 * clod + 0.12 * grain


def turf():
    col, h = earth(600, (0.21, 0.32, 0.11), (0.31, 0.43, 0.14))
    cv = Canvas(col, h * 0.6, 1)
    r = cv.rng
    pal = np.array([(0.26, 0.40, 0.13), (0.31, 0.45, 0.14), (0.24, 0.38, 0.14), (0.35, 0.48, 0.16), (0.36, 0.42, 0.19)])
    gate = fbm(S, 610, 6, 3)
    n = 11000
    for i in range(n):
        x, y = r.uniform(0, S, 2)
        if gate[int(y), int(x)] < 0.38 and r.random() < 0.6:
            continue
        c = pal[r.choice(5, p=[0.3, 0.3, 0.2, 0.15, 0.05])] * r.uniform(0.85, 1.12) * (0.8 + 0.3 * i / n)
        cv.leaf(x, y, r.uniform(0, 6.3), r.uniform(18, 40), r.uniform(2, 3.5), c, 0.35 + 0.4 * i / n, r.normal(0, 0.15), 0.7)
    c, hh = cv.done()
    c = np.dstack([blur(c[..., i], 1.6) for i in range(3)])
    return finish("Turf", col * 0.55 + c * 0.45, blur(hh, 2.0), 3)


def soil():
    col, h = earth(620, (0.31, 0.22, 0.15), (0.45, 0.33, 0.23))
    cv = Canvas(col, h, 2)
    r = cv.rng
    for i in range(8):
        cv.rootlet(*r.uniform(0, S, 2), r.uniform(0, 6.3), r.uniform(80, 220), r.uniform(2, 4.5), (0.33, 0.24, 0.17), 0.55)
    for i in range(18):
        cx, cy = r.uniform(0, S, 2)
        for j in range(r.integers(3, 10)):
            x, y = (cx + r.normal(0, 30)) % S, (cy + r.normal(0, 30)) % S
            g = r.uniform(0.28, 0.42)
            cv.pebble(x, y, r.uniform(3, 11), (g * 1.05, g, g * 0.95), 0.7)
    for i in range(160):
        cv.pebble(*r.uniform(0, S, 2), r.uniform(1.5, 4), (0.42, 0.31, 0.21), 0.55)
    return finish("Earth", *cv.done(), 6)


def litter():
    col, h = earth(640, (0.20, 0.13, 0.08), (0.34, 0.23, 0.15))
    cv = Canvas(col, h * 0.7, 3)
    r = cv.rng
    for i in range(10):
        cv.rootlet(*r.uniform(0, S, 2), r.uniform(0, 6.3), r.uniform(100, 260), r.uniform(3, 6), (0.32, 0.22, 0.14), 0.5)
    pal = np.array([(0.40, 0.28, 0.16), (0.46, 0.35, 0.19), (0.33, 0.23, 0.14), (0.40, 0.37, 0.19), (0.44, 0.27, 0.16)])
    gate = fbm(S, 650, 5, 3)
    for i in range(900):
        x, y = r.uniform(0, S, 2)
        if r.random() > ss(0.38, 0.6, gate[int(y), int(x)]) + 0.1:
            continue
        L = r.uniform(30, 75)
        c = pal[r.integers(5)] * r.uniform(0.7, 1.1) * (0.7 + 0.4 * i / 900)
        cv.leaf(x, y, r.uniform(0, 6.3), L, L * r.uniform(0.18, 0.28), c, 0.4 + 0.4 * i / 900, r.normal(0, 0.1))
    return finish("Litter", *cv.done(), 5)


if __name__ == "__main__":
    sheet = np.hstack([turf(), soil(), litter()])
    Image.fromarray((np.clip(sheet, 0, 1) * 255).astype(np.uint8)).resize((1536, 512), Image.LANCZOS).save(OUT.parent / "previews" / "textures.png")

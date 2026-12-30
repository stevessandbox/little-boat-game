"""Author the isolated Prototype 03 texture set. No Unreal imports.

Surface textures tile. The foliage atlas is a 4x4 grid; cell layout is shared
with foliage_build.py through ATLAS.
"""
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = Path(r"d:\GitHubRepos\little-boat-game\MyProject\Saved\IslandStyle\Prototype03\source")
OUT.mkdir(parents=True, exist_ok=True)
S = 1024

# (column, row) with row 0 at the top of the image.
ATLAS = {
    "canopy": (0, 0), "canopy2": (1, 0), "canopy3": (2, 0), "blossom": (3, 0),
    "palm": (0, 1), "fern": (1, 1), "broad": (2, 1), "banana": (3, 1),
    "petal": (0, 2), "grass": (1, 2), "bark": (2, 2), "core": (3, 2),
    "vine": (0, 3), "cover": (1, 3), "palmbark": (2, 3), "solid": (3, 3),
}


def pnoise(size, cells, seed, cells_y=None):
    """Tileable value noise."""
    cy = cells_y or cells
    g = np.random.default_rng(seed).random((cy, cells))
    def axis(n):
        t = np.arange(size) / size * n
        i = np.floor(t).astype(int)
        f = t - i
        return i % n, (i + 1) % n, f * f * (3 - 2 * f)
    x0, x1, fx = axis(cells)
    y0, y1, fy = axis(cy)
    a = g[y0][:, x0] * (1 - fx) + g[y0][:, x1] * fx
    b = g[y1][:, x0] * (1 - fx) + g[y1][:, x1] * fx
    return a * (1 - fy[:, None]) + b * fy[:, None]


def fbm(size, seed, start=4, octaves=5, stretch=1):
    tot, amp, nrm = 0, 1.0, 0
    for i in range(octaves):
        c = start * 2 ** i
        tot = tot + amp * pnoise(size, c * stretch, seed + i * 31, c)
        nrm += amp
        amp *= 0.5
    return tot / nrm


def cells(size, n, seed, warp=0.0, ny=None):
    """Tileable Worley cells: (edge distance, cell id value, centre distance)."""
    ny = ny or n
    rng = np.random.default_rng(seed)
    pts = rng.uniform(0.1, 0.9, (ny, n, 2))
    ids = rng.random((ny, n))
    v, u = np.mgrid[0:size, 0:size] / size
    u = u * n + warp * (fbm(size, seed + 5, 6, 3) - 0.5)
    v = v * ny + warp * (fbm(size, seed + 6, 6, 3) - 0.5)
    iu, iv = np.floor(u).astype(int), np.floor(v).astype(int)
    d1 = np.full(u.shape, 9.0)
    d2 = d1.copy()
    val = np.zeros(u.shape)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            cu, cv = iu + a, iv + b
            p = pts[cv % ny, cu % n]
            d = np.hypot(cu + p[..., 0] - u, cv + p[..., 1] - v)
            c = d < d1
            d2 = np.where(c, d1, np.minimum(d2, d))
            val = np.where(c, ids[cv % ny, cu % n], val)
            d1 = np.where(c, d, d1)
    return d2 - d1, val, d1


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def save(name, arr):
    arr = np.clip(arr * 255 + 0.5, 0, 255).astype(np.uint8)
    Image.fromarray(arr).save(OUT / (name + ".png"))


def normal_map(h, strength):
    """DirectX tangent normal (green points down the image)."""
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength
    n = np.stack([-dx, -dy, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n * 0.5 + 0.5


def mix(a, b, t):
    return np.asarray(a) + (np.asarray(b) - np.asarray(a)) * t[..., None]


def basalt():
    base = fbm(S, 11, 4, 6)
    fine = fbm(S, 29, 32, 3)
    e1, id1, _ = cells(S, 6, 3, 0.35, 3)
    e2, id2, _ = cells(S, 14, 8, 0.4, 8)
    gate = ss(0.48, 0.62, fbm(S, 40, 5, 3))
    crack = (1 - ss(0.0, 0.035, e1)) * gate
    crack2 = (1 - ss(0.0, 0.04, e2)) * ss(0.58, 0.7, fbm(S, 41, 8, 3))
    streak = fbm(S, 44, 4, 5, 4)
    v = np.mgrid[0:S, 0:S][0] / S
    strata = np.sin((v * 6 + 0.6 * base) * math.tau) * 0.5 + 0.5
    strata = ss(0.55, 0.9, strata)
    rim = ss(0.02, 0.05, e1) * (1 - ss(0.05, 0.12, e1))
    h = 0.35 * base + 0.3 * streak + 0.12 * id1 * ss(0, 0.3, e1) + 0.05 * id2 * ss(0, 0.3, e2) + 0.08 * fine + 0.08 * strata - 0.25 * crack - 0.1 * crack2
    tone = np.clip(0.5 + 0.9 * (base - 0.5) + 0.8 * (streak - 0.5) + 0.15 * (id1 - 0.5) + 0.06 * (id2 - 0.5) + 0.08 * strata, 0, 1)
    col = mix((0.19, 0.18, 0.205), (0.34, 0.315, 0.32), tone)
    col = col + (np.array((0.40, 0.30, 0.24)) - col) * (0.25 * strata * gate)[..., None]
    col *= (1 + 0.12 * rim * gate)[..., None]
    col *= (1 - 0.4 * crack - 0.2 * crack2)[..., None]
    col *= (0.94 + 0.12 * fine)[..., None]
    save("T_Basalt_Albedo", col)
    save("T_Basalt_Normal", normal_map(h, 9))
    rough = np.clip(0.78 + 0.12 * (fine - 0.5) + 0.1 * crack - 0.1 * (id1 - 0.5), 0, 1)
    save("T_Basalt_Masks", np.stack([rough, np.clip(h + 0.3, 0, 1), crack], -1))


def strokes(size, count, seed, length, width, angle=None):
    rng = np.random.default_rng(seed)
    im = Image.new("L", (size, size), 128)
    d = ImageDraw.Draw(im)
    for _ in range(count):
        x, y = rng.uniform(0, size, 2)
        a = rng.uniform(0, math.tau) if angle is None else angle + rng.uniform(-0.5, 0.5)
        L = length * rng.uniform(0.6, 1.3)
        c = int(rng.uniform(60, 200))
        for ox in (-size, 0, size):
            for oy in (-size, 0, size):
                X, Y = x + ox, y + oy
                if -L < X < size + L and -L < Y < size + L:
                    d.line([(X, Y), (X + math.cos(a) * L, Y + math.sin(a) * L)], fill=c, width=width)
    return np.asarray(im.filter(ImageFilter.GaussianBlur(1.2))) / 255.0


def ground():
    base = fbm(S, 61, 4, 5)
    grain = fbm(S, 73, 64, 3)
    u, v = np.meshgrid(np.arange(S) / S, np.arange(S) / S)
    rip = np.sin((v * 10 + u * 2 + 1.2 * base) * math.tau) * 0.5 + 0.5
    rip = rip * ss(0.35, 0.6, fbm(S, 70, 3, 3))
    col = mix((0.80, 0.62, 0.38), (0.90, 0.74, 0.48), np.clip((base - 0.3) * 2.2, 0, 1))
    col *= (0.95 + 0.08 * grain + 0.03 * rip)[..., None]
    save("T_Sand_Albedo", col)
    save("T_Sand_Normal", normal_map(0.5 * base + 0.25 * rip + 0.06 * grain, 5))

    st = strokes(S, 9000, 5, 16, 3, -1.4)
    clump = fbm(S, 90, 6, 4)
    col = mix((0.24, 0.40, 0.10), (0.42, 0.56, 0.14), np.clip((clump - 0.35) * 3, 0, 1))
    col *= (0.78 + 0.45 * st)[..., None]
    save("T_Grass_Albedo", col)
    save("T_Grass_Normal", normal_map(0.4 * clump + 0.5 * st, 4))

    e, idv, d = cells(S, 24, 21, 0.6)
    b = fbm(S, 83, 6, 5)
    peb = (1 - ss(0.2, 0.35, d)) * (idv > 0.7)
    col = mix((0.30, 0.20, 0.12), (0.46, 0.33, 0.20), np.clip((b - 0.3) * 2.5, 0, 1))
    col = col + (np.array((0.42, 0.38, 0.34)) - col) * (0.7 * peb)[..., None]
    save("T_Soil_Albedo", col)
    save("T_Soil_Normal", normal_map(0.5 * b + 0.3 * peb, 5))
    save("T_Noise", np.stack([fbm(512, 101, 4, 5), fbm(512, 202, 8, 4), fbm(512, 303, 16, 3)], -1))


# ---------------------------------------------------------------- foliage atlas
C = 1024  # supersampled cell


def rgb(c, k=1.0):
    return tuple(int(max(0, min(255, x * k * 255))) for x in c) + (255,)


def leaf_poly(x, y, a, L, W, n=10, bend=0.0, shape=0.8):
    ca, sa = math.cos(a), math.sin(a)
    left, right, mid = [], [], []
    for i in range(n + 1):
        t = i / n
        w = W * (math.sin(math.pi * min(t, 0.999) ** shape) ** 0.8)
        off = bend * L * t * t
        px, py = x + ca * L * t - sa * off, y + sa * L * t + ca * off
        mid.append((px, py))
        left.append((px - sa * w, py + ca * w))
        right.append((px + sa * w, py - ca * w))
    return left, right, mid


def draw_leaf(d, x, y, a, L, W, col, bend=0.0, shape=0.8, vein=True):
    l, r, m = leaf_poly(x, y, a, L, W, bend=bend, shape=shape)
    d.polygon(l + r[::-1], fill=rgb(col, 0.72))
    l2, r2, m2 = leaf_poly(x + math.cos(a) * L * 0.04, y + math.sin(a) * L * 0.04, a, L * 0.92, W * 0.86, bend=bend, shape=shape)
    d.polygon(m2 + l2[::-1], fill=rgb(col, 1.08))
    d.polygon(m2 + r2[::-1], fill=rgb(col, 0.9))
    if vein:
        d.line(m2[:-1], fill=rgb(col, 1.25), width=max(2, int(W * 0.12)))


def cluster(seed, col, L=150, W=48, count=150, shape=0.8):
    rng = np.random.default_rng(seed)
    im = Image.new("RGBA", (C, C), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    lobes = [(C / 2 + math.cos(i * 2.4) * 150 * (i > 0), C / 2 + math.sin(i * 2.4) * 150 * (i > 0)) for i in range(6)]
    for i in range(count):
        k = 0.62 + 0.5 * i / count
        lx, ly = lobes[i % 6]
        a = rng.uniform(0, math.tau)
        r = rng.uniform(0, 190) * (1.1 - 0.4 * i / count)
        x, y = lx + math.cos(a) * r, ly + math.sin(a) * r
        dist = math.hypot(x - C / 2, y - C / 2)
        if dist > 330:
            x, y = C / 2 + (x - C / 2) * 330 / dist, C / 2 + (y - C / 2) * 330 / dist
        tint = (col[0] * rng.uniform(0.85, 1.2), col[1], col[2] * rng.uniform(0.8, 1.2))
        draw_leaf(d, x, y, a + rng.uniform(-0.6, 0.6), L * rng.uniform(0.8, 1.15), W * rng.uniform(0.85, 1.15),
                  [c * k * rng.uniform(0.92, 1.08) for c in tint], shape=shape)
    return im


def blossom(d, x, y, R, col, rng, petals=5):
    ph = rng.uniform(0, 6)
    for p in range(petals):
        a = ph + p * math.tau / petals
        l, r, m = leaf_poly(x, y, a, R, R * 0.55, shape=1.3)
        d.polygon(l + r[::-1], fill=rgb(col, 0.85))
        l, r, m = leaf_poly(x, y, a, R * 0.85, R * 0.42, shape=1.3)
        d.polygon(l + r[::-1], fill=rgb(col, 1.05))
    d.ellipse([x - R * 0.25, y - R * 0.25, x + R * 0.25, y + R * 0.25], fill=rgb((0.98, 0.8, 0.25)))


def blossom_cluster():
    im = cluster(9, (0.30, 0.52, 0.14))
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(4)
    for i in range(16):
        a, r = rng.uniform(0, 6.3), 330 * math.sqrt(rng.random())
        blossom(d, C / 2 + math.cos(a) * r, C / 2 + math.sin(a) * r, rng.uniform(55, 80),
                (0.98, 0.45 + 0.2 * rng.random(), 0.45), rng)
    return im


def frond(seed, col, n, W, spread, length, shape=0.7):
    """Base at the bottom of the cell, tip at the top."""
    rng = np.random.default_rng(seed)
    im = Image.new("RGBA", (C, C), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i in range(n):
        t = i / (n - 1)
        y = C - 60 - t * (C - 200)
        env = math.sin(math.pi * (0.12 + 0.86 * t)) ** 0.7
        for s in (-1, 1):
            a = -math.pi / 2 + s * (spread + rng.uniform(-0.06, 0.06)) * (1 - 0.3 * t)
            L = length * env * rng.uniform(0.9, 1.05)
            k = 0.8 + 0.3 * t
            draw_leaf(d, C / 2, y, a, L, W * (0.6 + 0.4 * env), [c * k for c in col], bend=s * 0.08, shape=shape, vein=W > 20)
    draw_leaf(d, C / 2, 160, -math.pi / 2, 130, W, col)
    d.line([(C / 2, C - 10), (C / 2, 120)], fill=rgb((0.55, 0.6, 0.25)), width=14)
    return im


def big_leaf(col, W, shape, slits=0):
    im = Image.new("RGBA", (C, C), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    l, r, m = leaf_poly(C / 2, C - 20, -math.pi / 2, C - 40, W, n=40, shape=shape)
    d.polygon(m + l[::-1], fill=rgb(col, 1.08))
    d.polygon(m + r[::-1], fill=rgb(col, 0.9))
    for i in range(3, 37, 2 if slits else 4):
        for side in (l, r):
            j = min(40, i + 5)
            ex, ey = side[j]
            mx, my = m[i]
            d.line([(mx, my), (mx + (ex - mx) * 0.92, my + (ey - my) * 0.92)], fill=rgb(col, 1.22), width=6)
    d.line(m[:-2], fill=rgb((0.62, 0.72, 0.32)), width=16)
    rng = np.random.default_rng(3)
    for _ in range(slits):
        i = int(rng.integers(6, 34))
        side = l if rng.random() < 0.5 else r
        ex, ey = side[i + 4]
        mx, my = m[i]
        f = rng.uniform(0.3, 0.7)
        d.line([(mx + (ex - mx) * f, my + (ey - my) * f), (mx + (ex - mx) * 1.1, my + (ey - my) * 1.1)], fill=(0, 0, 0, 0), width=12)
    return im


def petal():
    v, u = np.mgrid[0:C, 0:C] / C
    t = 1 - v
    x = (u - 0.5) * 2
    w = np.sin(np.pi * np.clip(t, 0, 1) ** 1.5) ** 0.6 * 0.92
    w = w * (1 + 0.04 * np.sin(t * 40))
    a = (np.abs(x) < w) & (t > 0.02) & (t < 0.98)
    ang = np.arctan2(x, t + 0.1)
    shade = 0.55 + 0.45 * ss(0.0, 0.6, t) - 0.08 * (np.sin(ang * 30) > 0.6)
    arr = np.dstack([shade, shade, shade, a.astype(float)])
    return Image.fromarray((arr * 255).astype(np.uint8))


def grass():
    rng = np.random.default_rng(7)
    im = Image.new("RGBA", (C, C), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i in range(34):
        x = rng.normal(C / 2, 130)
        x = min(max(x, 250), C - 250)
        L = rng.uniform(400, 950) * (1 - abs(x - C / 2) / 700)
        lean = (x - C / 2) / 700 + rng.uniform(-0.2, 0.2)
        k = 0.7 + 0.4 * i / 34
        col = (0.36 * k * rng.uniform(0.9, 1.2), 0.56 * k, 0.14 * k)
        l, r, m = leaf_poly(x, C + 40, -math.pi / 2 + lean * 0.6, L, 22, n=12, bend=lean * 0.3, shape=0.5)
        d.polygon(l + r[::-1], fill=rgb(col))
        d.polygon(m + l[::-1], fill=rgb(col, 1.15))
    return im


def opaque(arr):
    return Image.fromarray((np.dstack([np.clip(arr, 0, 1), np.ones(arr.shape[:2])]) * 255).astype(np.uint8))


def bark():
    e, idv, _ = cells(C, 14, 5, 1.0, 4)
    b = fbm(C, 8, 6, 4, 3)
    col = mix((0.36, 0.24, 0.15), (0.56, 0.40, 0.26), np.clip(0.5 * idv + b - 0.25, 0, 1))
    col *= (0.6 + 0.4 * ss(0, 0.15, e))[..., None]
    return opaque(col)


def palmbark():
    v = np.mgrid[0:C, 0:C][0] / C
    b = fbm(C, 12, 8, 4)
    ring = (v * 12 + 0.3 * b) % 1.0
    col = mix((0.42, 0.32, 0.22), (0.64, 0.52, 0.38), ss(0.0, 0.8, ring) * 0.7 + 0.3 * b)
    return opaque(col)


def core():
    im = Image.new("RGBA", (C, C), rgb((0.14, 0.28, 0.08)))
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(2)
    for _ in range(500):
        draw_leaf(d, rng.uniform(-50, C), rng.uniform(-50, C), rng.uniform(0, 6.3), 110, 36,
                  (0.18, 0.36 * rng.uniform(0.8, 1.2), 0.10), vein=False)
    return im


def vine():
    rng = np.random.default_rng(5)
    im = Image.new("RGBA", (C, C), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for s in range(3):
        x0 = 220 + s * 290 + rng.uniform(-40, 40)
        L = (940, 620, 780)[s]
        pts = [(x0 + 25 * math.sin(t / 90 + s), t) for t in range(0, int(L), 20)]
        d.line(pts, fill=rgb((0.25, 0.35, 0.12)), width=8)
        for i, (x, y) in enumerate(pts[::2]):
            side = 1 if i % 2 else -1
            k = 0.8 + 0.4 * y / L
            draw_leaf(d, x, y, math.pi / 2 - side * 0.9, 85, 30, (0.3 * k, 0.52 * k, 0.13 * k), vein=False)
    return im


def finish_cell(im, fill):
    arr = np.asarray(im.resize((512, 512), Image.LANCZOS)).astype(float) / 255
    a = arr[..., 3:]
    # Bleed colour into transparent texels to avoid dark mip fringes.
    blur = np.asarray(im.resize((512, 512)).filter(ImageFilter.GaussianBlur(12))).astype(float) / 255
    bg = np.where(blur[..., 3:] > 0.02, blur[..., :3], np.array(fill))
    out = np.where(a > 0.5, arr[..., :3], bg)
    return np.dstack([out, a])


def atlas():
    g = (0.30, 0.52, 0.13)
    tiles = {
        "canopy": (cluster(1, g), g),
        "canopy2": (cluster(2, (0.40, 0.58, 0.14), 130, 40, 170), (0.40, 0.58, 0.14)),
        "canopy3": (cluster(3, (0.22, 0.46, 0.16), 170, 62, 120, 1.0), (0.22, 0.46, 0.16)),
        "blossom": (blossom_cluster(), g),
        "palm": (frond(1, (0.36, 0.58, 0.14), 26, 22, 1.05, 470), (0.36, 0.58, 0.14)),
        "fern": (frond(2, (0.30, 0.55, 0.14), 18, 30, 1.25, 380, 1.0), (0.30, 0.55, 0.14)),
        "broad": (big_leaf((0.26, 0.52, 0.14), 400, 0.7), g),
        "banana": (big_leaf((0.40, 0.60, 0.15), 300, 0.9, 9), (0.40, 0.60, 0.15)),
        "petal": (petal(), (0.9, 0.9, 0.9)),
        "grass": (grass(), (0.36, 0.56, 0.14)),
        "bark": (bark(), g),
        "core": (core(), g),
        "vine": (vine(), g),
        "cover": (cluster(6, (0.32, 0.55, 0.15), 120, 60, 160, 1.2), g),
        "palmbark": (palmbark(), g),
        "solid": (opaque(np.ones((C, C, 3)) * 0.95), g),
    }
    out = np.zeros((2048, 2048, 4))
    for k, (im, fill) in tiles.items():
        cx, cy = ATLAS[k]
        out[cy * 512:(cy + 1) * 512, cx * 512:(cx + 1) * 512] = finish_cell(im, fill)
    save("T_Foliage_Atlas", out)


if __name__ == "__main__":
    basalt()
    ground()
    atlas()
    print("textures written to", OUT)

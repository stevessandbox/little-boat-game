"""Author the polished basalt and moss textures for Prototype 04.

The surface is built from tilted planar facets and a sparse set of individually
drawn fissures, so detail comes from readable shapes. High-frequency grain is
kept very low. All textures tile.
"""
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

OLD = Path(r"d:\GitHubRepos\little-boat-game\MyProject\Saved\IslandStyle\Prototype03\source")
OUT = OLD.parent.parent / "Prototype04" / "source"
OUT.mkdir(parents=True, exist_ok=True)
S = 2048


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def pnoise(size, cx, seed, cy=None, linear=False):
    cy = cy or cx
    g = np.random.default_rng(seed).random((cy, cx)).astype(np.float32)

    def axis(n):
        t = np.arange(size, dtype=np.float32) / size * n
        i = np.floor(t).astype(int)
        f = t - i
        return i % n, (i + 1) % n, f if linear else f * f * (3 - 2 * f)
    x0, x1, fx = axis(cx)
    y0, y1, fy = axis(cy)
    a = g[y0][:, x0] * (1 - fx) + g[y0][:, x1] * fx
    b = g[y1][:, x0] * (1 - fx) + g[y1][:, x1] * fx
    return a * (1 - fy[:, None]) + b * fy[:, None]


def fbm(size, seed, start=4, octaves=4, sx=1, sy=1, linear=False):
    tot, amp, nrm = 0, 1.0, 0
    for i in range(octaves):
        c = start * 2 ** i
        tot = tot + amp * pnoise(size, c * sx, seed + i * 31, c * sy, linear)
        nrm += amp
        amp *= 0.5
    return tot / nrm


def blur(a, r):
    """Tileable gaussian blur through the FFT."""
    n = a.shape[0]
    f = np.fft.fftfreq(n)
    k = np.exp(-2 * (math.pi * r) ** 2 * (f[:, None] ** 2 + f[None, :] ** 2))
    return np.real(np.fft.ifft2(np.fft.fft2(a) * k)).astype(np.float32)


def facets(size, nx, ny, seed, warp=0.25):
    """Tileable cells, each a tilted plane. Returns height, edge distance, id."""
    rng = np.random.default_rng(seed)
    pts = rng.uniform(0.1, 0.9, (ny, nx, 2)).astype(np.float32)
    ids = rng.random((ny, nx)).astype(np.float32)
    tilt = rng.normal(0, 1, (ny, nx, 2)).astype(np.float32)
    v, u = np.mgrid[0:size, 0:size].astype(np.float32) / size
    u = u * nx + warp * (fbm(size, seed + 5, 8, 3, linear=True) - 0.5) * 2
    v = v * ny + warp * (fbm(size, seed + 6, 8, 3, linear=True) - 0.5) * 2
    iu, iv = np.floor(u).astype(int), np.floor(v).astype(int)
    d1 = np.full(u.shape, 9.0, np.float32)
    d2 = d1.copy()
    val = np.zeros_like(u)
    h = np.zeros_like(u)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            cu, cv = iu + a, iv + b
            I, J = cv % ny, cu % nx
            ox = u - (cu + pts[I, J, 0])
            oy = v - (cv + pts[I, J, 1])
            d = np.hypot(ox, oy)
            c = d < d1
            d2 = np.where(c, d1, np.minimum(d2, d))
            val = np.where(c, ids[I, J], val)
            h = np.where(c, tilt[I, J, 0] * ox + tilt[I, J, 1] * oy, h)
            d1 = np.where(c, d, d1)
    return h, d2 - d1, val, d1


def fissures(size, count, seed, length, width):
    """Individually drawn, tapered and kinked fissures. Returns a 0..1 depth field."""
    rng = np.random.default_rng(seed)
    im = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(im)

    def path(x, y, ang, L, W, depth):
        n = int(rng.integers(4, 8))
        pts = [(x, y)]
        a0 = ang
        for _ in range(n):
            a = a0 + rng.normal(0, 0.2)
            st = L / n * rng.uniform(0.6, 1.4)
            x, y = x + math.cos(a) * st, y + math.sin(a) * st
            pts.append((x, y))
        pts = np.array(pts)
        e = np.linspace(0, 1, n + 1)
        env = (1 - e) if depth else np.sin(np.pi * e ** rng.uniform(0.7, 1.4))
        env = np.clip(env, 0, 1) * rng.uniform(0.7, 1.2, n + 1)
        for k in range(n):
            p, q = pts[k], pts[k + 1]
            t = (q - p) / np.linalg.norm(q - p)
            nn = np.array([-t[1], t[0]])
            for lvl in (1.0, 0.7, 0.45, 0.22):
                w0, w1 = W * env[k] * lvl, W * env[k + 1] * lvl
                val = int(255 * (1.15 - lvl) * min(1, 0.4 + max(env[k], env[k + 1])))
                poly = [p + nn * w0, q + nn * w1, q - nn * w1, p - nn * w0]
                for ox in (-size, 0, size):
                    for oy in (-size, 0, size):
                        o = np.array([ox, oy])
                        d.polygon([tuple(pp + o) for pp in poly], fill=val)
                        c = q + o
                        d.ellipse([c[0] - w1, c[1] - w1, c[0] + w1, c[1] + w1], fill=val)
        if not depth and rng.random() < 0.3:
            k = int(rng.integers(1, n))
            path(*pts[k], a0 + rng.choice([-1, 1]) * rng.uniform(0.5, 1.0), L * 0.45, W * 0.7, 1)

    for i in range(count):
        x, y = rng.uniform(0, size, 2)
        ang = math.pi / 2 + rng.normal(0, 0.45) + (1.2 if rng.random() < 0.15 else 0)
        path(x, y, ang, length * rng.uniform(0.6, 1.4), width * rng.uniform(0.6, 1.3), 0)
    return np.asarray(im, np.float32) / 255


def normal_map(h, strength):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength
    n = np.stack([-dx, -dy, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n * 0.5 + 0.5


def save(name, arr):
    Image.fromarray(np.clip(arr * 255 + 0.5, 0, 255).astype(np.uint8)).save(OUT / (name + ".png"))


def mix(a, b, t):
    return np.asarray(a, np.float32) + (np.asarray(b, np.float32) - np.asarray(a, np.float32)) * t[..., None]


def chips(size, nx, ny, seed, warp=0.2):
    """Overlapping tilted slabs. Height is the highest slab at each texel, which
    gives crisp creases where planes meet and no closed cell outlines."""
    rng = np.random.default_rng(seed)
    pts = rng.uniform(0.05, 0.95, (ny, nx, 2)).astype(np.float32)
    ang = rng.uniform(0, math.tau, (ny, nx))
    mag = rng.uniform(0.5, 1.0, (ny, nx))
    tx, ty = (np.cos(ang) * mag).astype(np.float32), (np.sin(ang) * mag).astype(np.float32)
    lift = rng.uniform(-0.15, 0.15, (ny, nx)).astype(np.float32)
    ids = rng.random((ny, nx)).astype(np.float32)
    v, u = np.mgrid[0:size, 0:size].astype(np.float32) / size
    u = u * nx + warp * (fbm(size, seed + 5, 6, 3, linear=True) - 0.5) * 2
    v = v * ny + warp * (fbm(size, seed + 6, 6, 3, linear=True) - 0.5) * 2
    iu, iv = np.floor(u).astype(int), np.floor(v).astype(int)
    best = np.full(u.shape, -9.0, np.float32)
    val = np.zeros_like(u)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            cu, cv = iu + a, iv + b
            I, J = cv % ny, cu % nx
            ox = u - (cu + pts[I, J, 0])
            oy = v - (cv + pts[I, J, 1])
            # plane tilted one way and dropping off steeply behind
            t = tx[I, J] * ox + ty[I, J] * oy
            side = np.abs(-ty[I, J] * ox + tx[I, J] * oy)
            hgt = lift[I, J] - np.where(t > 0, t * 0.8, -t * 2.2) - side * 0.9
            # Truncate each peak into a broad, gently tilted face.
            hgt = np.minimum(hgt, lift[I, J] - 0.3 - 0.25 * t)
            hgt = np.minimum(hgt, 1.2 - 1.6 * np.maximum(np.abs(ox), np.abs(oy)))
            c = hgt > best
            best = np.where(c, hgt, best)
            val = np.where(c, ids[I, J], val)
    return best - best.mean(), val


def up(a, size):
    return np.asarray(Image.fromarray(a.astype(np.float32)).resize((size, size), Image.BICUBIC))


def basalt():
    base = fbm(S, 11, 3, 4)
    c1, id1 = chips(S // 2, 7, 5, 3)
    c1, id1 = up(blur(c1, 1.5), S), up(blur(id1, 1.5), S)
    c2, _ = chips(S, 20, 14, 40, 0.3)
    c3, _ = chips(S, 64, 48, 80, 0.4)
    g2 = 0.2 + 0.8 * ss(0.45, 0.62, fbm(S, 50, 4, 3))
    g3 = ss(0.45, 0.65, fbm(S, 51, 5, 3))
    f1 = fissures(S, 3, 5, 700, 30)
    f2 = fissures(S, 4, 6, 380, 20)
    fis = np.maximum(f1, f2 * 0.7)
    fis_s = blur(fis, 9.0)
    halo = blur(fis, 28)
    _, _, idp, dp = facets(S // 2, 36, 36, 77, 0.5)
    pits = (1 - ss(0.05, 0.25, dp)) * (idp > 0.95)
    pits = np.asarray(Image.fromarray(pits.astype(np.float32)).resize((S, S), Image.BILINEAR)) * g3
    grain = fbm(S, 29, 96, 2)

    h = (1.0 * c1 + 0.22 * g2 * blur(c2, 1.5) + 0.035 * g3 * blur(c3, 1.2)
         + 0.6 * base + 0.01 * grain - 0.3 * fis_s - 0.4 * halo - 0.06 * blur(pits, 2.0))
    cav = np.clip((blur(h, 10) - h) * 2.5, 0, 1)
    ridge = np.clip((h - blur(h, 12)) * 3.0, 0, 1)

    tone = 0.5 + 0.8 * (base - 0.5) + 0.12 * (id1 - 0.5) + 0.35 * (h - h.mean())
    tone = np.clip(tone, 0, 1)
    col = mix((0.205, 0.195, 0.215), (0.33, 0.305, 0.305), tone)
    warm = ss(0.55, 0.7, fbm(S, 90, 3, 3))
    col = col + (np.array((0.36, 0.27, 0.22), np.float32) - col) * (0.22 * warm)[..., None]
    col *= (1 + 0.18 * ridge)[..., None]
    col *= (1 - 0.18 * cav - 0.06 * pits)[..., None]
    col *= (0.98 + 0.04 * grain)[..., None]
    # Match the mean brightness of the Prototype 03 albedo.
    old = np.asarray(Image.open(OLD / "T_Basalt_Albedo.png").convert("RGB"), np.float32) / 255
    col *= old.reshape(-1, 3).mean(0) / col.reshape(-1, 3).mean(0)
    save("T_Basalt04_Albedo", col)
    nm = normal_map(h, 45)
    save("T_Basalt04_Normal", nm)
    rough = np.clip(0.8 + 0.06 * (id1 - 0.5) + 0.05 * (base - 0.5) + 0.08 * cav - 0.05 * ridge, 0.7, 0.92)
    hn = (h - np.percentile(h, 1)) / (np.percentile(h, 99) - np.percentile(h, 1))
    save("T_Basalt04_Masks", np.stack([rough, np.clip(hn, 0, 1), np.clip(np.maximum(cav, fis_s), 0, 1)], -1))
    # lit preview for review
    n = nm * 2 - 1
    L = np.array([-0.6, -0.5, 0.6]); L /= np.linalg.norm(L)
    lit = np.clip((n * L).sum(-1), 0, 1)
    prev = np.clip(col * (0.5 + 1.6 * lit[..., None]) * 1.6, 0, 1)
    Image.fromarray((prev * 255).astype(np.uint8)).resize((1024, 1024), Image.LANCZOS).save(OUT.parent / "diagnostics" / "after_texture.jpg")
    print("normal xy std", n[..., :2].std(), "old", (np.asarray(Image.open(OLD / "T_Basalt_Normal.png").convert("RGB"), np.float32)[..., :2] / 127.5 - 1).std())


def moss():
    M = 1024
    # Soft, irregular clumps.
    broad = fbm(M, 130, 3, 4)
    cushion = ss(0.35, 0.65, fbm(M, 120, 10, 3))
    small = fbm(M, 121, 40, 2)
    h = blur(0.45 * cushion + 0.3 * small + 0.4 * broad, 2.0)
    t = np.clip(0.5 + 1.3 * (h - h.mean()), 0, 1)
    col = mix((0.22, 0.34, 0.11), (0.38, 0.50, 0.15), t)
    col = col * mix((0.9, 1.0, 1.05), (1.12, 1.02, 0.85), ss(0.35, 0.65, broad))
    save("T_Moss04_Albedo", col)
    # R/G normal, B irregular breakup mask for moss edges.
    nm = normal_map(h, 5)
    edge = fbm(M, 140, 4, 4) * 0.75 + 0.25 * blur(cushion, 4)
    edge = np.clip((edge - edge.mean()) / edge.std() * 0.18 + 0.5, 0, 1)
    save("T_Moss04_Masks", np.dstack([nm[..., 0], nm[..., 1], edge]))
    # Irregular strata profile: R per-layer value, G warm layer, B layer boundary.
    rng = np.random.default_rng(7)
    N = 1024
    cuts = np.sort(np.concatenate([[0], rng.uniform(0, N, 26)]))
    lay = np.searchsorted(cuts, np.arange(N), side="right") - 1
    val = rng.random(len(cuts))[lay]
    warm = (rng.random(len(cuts)) > 0.75)[lay] * 1.0
    nxt = np.concatenate([cuts[1:], [N]])
    fr = (np.arange(N) - cuts[lay]) / (nxt[lay] - cuts[lay])
    edge_l = 1 - ss(0, 0.12, fr)
    k = np.ones(7) / 7
    sm = lambda a: np.convolve(np.concatenate([a[-3:], a, a[:3]]), k, "valid")
    prof = np.stack([sm(val), sm(warm), sm(edge_l)], -1)
    save("T_Strata04_Masks", np.repeat(prof[None], 8, 0))


if __name__ == "__main__":
    basalt()
    moss()
    print("textures written to", OUT)

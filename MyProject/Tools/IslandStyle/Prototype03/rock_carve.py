"""Volumetric carving of fractured volcanic rock for Prototype 03.

Each formation is a hand-placed set of plane-cut stone masses evaluated as a
signed distance field. Crevices, fractures and arch openings are carved in the
volume, so the extracted surface stays watertight and free of spikes.
Coordinates are Blender metres. z = 0 is the intended waterline or ground line.
"""
import math

import numpy as np

F = np.float32


def norm(v):
    v = np.asarray(v, dtype=np.float64)
    return v / np.linalg.norm(v)


def smin(a, b, k):
    if k <= 0:
        return np.minimum(a, b)
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b + (a - b) * h - k * h * (1.0 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


class Noise3:
    """Trilinear value noise on a fixed lattice."""

    def __init__(self, seed, n=32):
        self.n = n
        self.g = np.random.default_rng(seed).uniform(-1, 1, (n, n, n)).astype(F)

    def __call__(self, x, y, z):
        n = self.n
        fx, fy, fz = np.floor(x), np.floor(y), np.floor(z)
        tx, ty, tz = x - fx, y - fy, z - fz
        tx, ty, tz = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty), tz * tz * (3 - 2 * tz)
        ix, iy, iz = fx.astype(np.int32) % n, fy.astype(np.int32) % n, fz.astype(np.int32) % n
        jx, jy, jz = (ix + 1) % n, (iy + 1) % n, (iz + 1) % n
        g = self.g
        a = g[ix, iy, iz] + (g[jx, iy, iz] - g[ix, iy, iz]) * tx
        b = g[ix, jy, iz] + (g[jx, jy, iz] - g[ix, jy, iz]) * tx
        c = g[ix, iy, jz] + (g[jx, iy, jz] - g[ix, iy, jz]) * tx
        d = g[ix, jy, jz] + (g[jx, jy, jz] - g[ix, jy, jz]) * tx
        lo = a + (b - a) * ty
        hi = c + (d - c) * ty
        return lo + (hi - lo) * tz


def rot_matrix(yaw=0.0, tilt_x=0.0, tilt_y=0.0):
    cz, sz = math.cos(yaw), math.sin(yaw)
    cx, sx = math.cos(tilt_x), math.sin(tilt_x)
    cy, sy = math.cos(tilt_y), math.sin(tilt_y)
    rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    return rz @ ry @ rx


class Chunk:
    """One convex, plane-cut stone mass."""

    def __init__(self, rng, center, half, yaw=0.0, tilt=(0.0, 0.0), sides=6, taper=0.12,
                 bevel=0.07, crown=0.35, chips=4, soft=0.0, bottom=True, core=False):
        self.c = np.asarray(center, dtype=np.float64)
        self.h = np.asarray(half, dtype=np.float64)
        self.R = rot_matrix(yaw, tilt[0], tilt[1])
        hx, hy, hz = self.h
        planes = []

        def add(n, scale=1.0):
            n = norm(n)
            # Support distance of the inscribed ellipsoid, pushed out a little
            # so neighbouring faces meet in crisp corners.
            d = math.sqrt((n[0] * hx) ** 2 + (n[1] * hy) ** 2 + (n[2] * hz) ** 2)
            planes.append((n, d * scale))

        phase = rng.uniform(0, math.tau)
        for i in range(sides):
            a = phase + math.tau * (i + rng.uniform(-0.22, 0.22)) / sides
            add((math.cos(a), math.sin(a), taper + rng.uniform(-0.08, 0.10)), rng.uniform(0.93, 1.04))
        a = rng.uniform(0, math.tau)
        add((math.cos(a) * crown, math.sin(a) * crown, 1.0), rng.uniform(0.92, 1.0))
        for i in range(2 + int(rng.integers(0, 2))):
            a = rng.uniform(0, math.tau)
            add((math.cos(a) * 0.9, math.sin(a) * 0.9, rng.uniform(0.6, 1.1)), rng.uniform(1.02, 1.14))
        for i in range(chips):
            a = rng.uniform(0, math.tau)
            add((math.cos(a), math.sin(a), rng.uniform(-0.5, 0.5)), rng.uniform(1.0, 1.12))
        if bottom:
            add((0, 0, -1), 1.0)
        self.planes = [(self.R @ n, d) for n, d in planes]
        m = min(self.h)
        self.k = max(0.02, bevel * m)
        self.soft = soft
        self.core = core
        self.reach = float(np.linalg.norm(self.h)) * 1.05
        self.tone = rng.uniform(0, 1)

    def dist(self, x, y, z):
        px, py, pz = x - self.c[0], y - self.c[1], z - self.c[2]
        d = None
        for n, off in self.planes:
            s = (px * F(n[0]) + py * F(n[1]) + pz * F(n[2]) - F(off))
            d = s if d is None else smax(d, s, self.k)
        if self.soft > 0:
            inv = self.R.T
            lx = px * inv[0, 0] + py * inv[0, 1] + pz * inv[0, 2]
            ly = px * inv[1, 0] + py * inv[1, 1] + pz * inv[1, 2]
            lz = px * inv[2, 0] + py * inv[2, 1] + pz * inv[2, 2]
            hx, hy, hz = self.h * 1.08
            r = np.sqrt((lx / hx) ** 2 + (ly / hy) ** 2 + (lz / hz) ** 2)
            e = (r - 1.0) * min(self.h)
            d = smax(d, e - (1.0 - self.soft) * min(self.h), self.k * 2)
        return d.astype(F)


class Formation:
    def __init__(self, seed, voxel, detail=1.0, warp=0.5, groove=0.35, cell=3.0, floor=-4.0):
        self.rng = np.random.default_rng(seed)
        self.seed = seed
        self.voxel = voxel
        self.detail = detail
        self.warp = warp
        self.groove = groove
        self.cell = cell
        self.floor = floor
        self.chunks = []
        self.cuts = []
        self.blend = 0.12
        self.core_blend = 1.2 * detail
        self.lean = (0.0, 0.0)
        self.strata = 0.0
        self.noise = [Noise3(seed * 7 + i) for i in range(5)]

    def add(self, x, y, top, rx, ry, base=None, **kw):
        """Place a mass by its footprint centre, crown height and base."""
        base = self.floor - 1.0 if base is None else base
        hz = (top - base) * 0.5
        kw.setdefault("tilt", (self.lean[0] + self.rng.uniform(-0.06, 0.06),
                               self.lean[1] + self.rng.uniform(-0.06, 0.06)))
        kw.setdefault("yaw", self.rng.uniform(-0.5, 0.5))
        kw.setdefault("bevel", self.rng.uniform(0.04, 0.16))
        kw.setdefault("sides", int(self.rng.integers(5, 8)))
        ch = Chunk(self.rng, (x, y, base + hz), (rx, ry, hz), **kw)
        self.chunks.append(ch)
        return ch

    def block(self, c, half, **kw):
        kw.setdefault("sides", int(self.rng.integers(5, 8)))
        ch = Chunk(self.rng, c, half, **kw)
        self.chunks.append(ch)
        return ch

    def evaluate(self):
        v = self.voxel
        lo = np.min([c.c - c.reach for c in self.chunks], axis=0) - self.warp - 3 * v
        hi = np.max([c.c + c.reach for c in self.chunks], axis=0) + self.warp + 3 * v
        lo[2] = max(lo[2], self.floor - 3 * v)
        hi[2] = min(hi[2], max(c.c[2] + c.reach for c in self.chunks) + self.warp)
        shape = np.ceil((hi - lo) / v).astype(int) + 1
        self.lo = lo
        ax = [(lo[i] + np.arange(shape[i]) * v).astype(F) for i in range(3)]
        X, Y, Z = np.meshgrid(*ax, indexing="ij")
        # Low-frequency warp bends the straight cut planes into organic faces.
        f = F(0.45 / max(self.cell, 0.3))
        n0, n1, n2, n3, n4 = self.noise
        w = F(self.warp)
        WX = X + w * n0(X * f, Y * f, Z * f * 0.8)
        WY = Y + w * n1(X * f, Y * f, Z * f * 0.8)
        WZ = Z + w * 0.6 * n2(X * f, Y * f, Z * f)
        D = np.full(shape, 1e3, F)
        D2 = np.full(shape, 1e3, F)
        C = np.full(shape, 1e3, F)
        T = np.zeros(shape, F)
        pad = self.warp + 1.5 + 4 * v
        for ch in self.chunks:
            i0 = np.clip(((ch.c - ch.reach - pad - lo) / v).astype(int), 0, shape)
            i1 = np.clip(((ch.c + ch.reach + pad - lo) / v).astype(int) + 1, 0, shape)
            s = tuple(slice(a, b) for a, b in zip(i0, i1))
            d = ch.dist(WX[s], WY[s], WZ[s])
            if ch.core:
                C[s] = smin(C[s], d, self.core_blend)
                continue
            cur, sec = D[s], D2[s]
            closer = d < cur
            D2[s] = np.where(closer, cur, np.minimum(sec, d))
            T[s] = np.where(closer, ch.tone, T[s])
            D[s] = smin(cur, d, self.blend)
        # Carve a crevice wherever two masses meet.
        if self.groove > 0:
            gw = F(max(self.groove * 1.6, 3 * v))
            seam = np.exp(-((D2 - D) / gw) ** 2) * (D2 < 500)
            # Seams open and close along their length so masses stay connected.
            gate = smoothstep(-0.45, 0.3, n4(X * f * 1.5 + 3, Y * f * 1.5, Z * f))
            D = D + F(self.groove) * seam * (0.25 + 0.75 * gate)
        # A fused inner body ties the fractured outer masses into one formation.
        D = smin(D, C, self.core_blend * 0.5)
        for cut in self.cuts:
            D = cut(D, WX, WY, WZ)
        # Surface detail only near the skin.
        band = max(1.2 * self.detail, 6 * v)
        m = np.abs(D) < band
        x, y, z = WX[m], WY[m], WZ[m]
        disp = self._detail(x, y, z)
        D[m] = D[m] + disp
        D = np.maximum(D, F(self.floor) - Z)
        D[0], D[-1], D[:, 0], D[:, -1], D[:, :, 0], D[:, :, -1] = 1, 1, 1, 1, 1, 1
        self.D, self.T = D.astype(F), T
        return self

    def _detail(self, x, y, z):
        n0, n1, n2, n3, n4 = self.noise
        a = self.detail
        c = self.cell
        # Secondary fracture cells, stretched along the bedding direction.
        sx, sy, sz = x / c, y / c, z / (c * 1.9)
        sx = sx + 0.25 * n3(x / c * 1.7, y / c * 1.7, z / c * 1.7)
        d1, d2, val = voronoi(sx + 50, sy + 50, sz + 50, self.seed)
        edge = (d2 - d1) * c
        mask = smoothstep(-0.25, 0.35, n4(x / (c * 2.5), y / (c * 2.5), z / (c * 2.5)))
        width = max(0.10 * c, 2.2 * self.voxel)
        crack = (1 - smoothstep(0, width, edge)) ** 1.5
        step = smoothstep(0, width * 1.8, edge)
        out = a * (0.3 + 0.7 * mask) * (0.26 * crack + 0.22 * (val - 0.3) * step)
        out += a * 0.10 * n3(x / c * 2.3, y / c * 2.3, z / c * 1.6)
        out += a * 0.035 * n1(x / c * 6.0, y / c * 6.0, z / c * 5.0)
        if self.strata > 0:
            zz = (z + 0.18 * x + 0.5 * n2(x / 6, y / 6, z / 6)) / (c * 0.75)
            fr = zz - np.floor(zz)
            ledge = smoothstep(0.0, 0.18, fr) * (1 - fr)
            smask = smoothstep(-0.1, 0.5, n0(x / (c * 3) + 9, y / (c * 3), z / (c * 3)))
            out += self.strata * smask * ledge
        return out.astype(F)


def _hash(i, j, k, s):
    h = (i * 73856093) ^ (j * 19349663) ^ (k * 83492791) ^ (s * 2654435761 & 0x7fffffff)
    h = (h ^ (h >> 13)) * 1274126177
    h = h & 0x7fffffff
    h ^= h >> 16
    return (h & 0xffff).astype(F) / F(65535)


def voronoi(x, y, z, seed):
    ix, iy, iz = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64), np.floor(z).astype(np.int64)
    d1 = np.full(x.shape, 9, F)
    d2 = np.full(x.shape, 9, F)
    val = np.zeros(x.shape, F)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            for c in (-1, 0, 1):
                i, j, k = ix + a, iy + b, iz + c
                ox, oy, oz = _hash(i, j, k, seed), _hash(i, j, k, seed + 11), _hash(i, j, k, seed + 23)
                d = np.sqrt((i + 0.1 + 0.8 * ox - x) ** 2 + (j + 0.1 + 0.8 * oy - y) ** 2 + (k + 0.1 + 0.8 * oz - z) ** 2).astype(F)
                closer = d < d1
                d2 = np.where(closer, d1, np.minimum(d2, d))
                val = np.where(closer, (ox * 7.31 + oy * 3.17) % 1.0, val)
                d1 = np.where(closer, d, d1)
    return d1, d2, val


def surface_nets(D, lo, v):
    inside = D < 0
    nx, ny, nz = D.shape
    cs = (nx - 1, ny - 1, nz - 1)
    acc = np.zeros(cs + (3,), F)
    cnt = np.zeros(cs, F)
    corners = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]

    def at(A, o):
        return A[o[0]:o[0] + cs[0], o[1]:o[1] + cs[1], o[2]:o[2] + cs[2]]

    any_in = np.zeros(cs, bool)
    all_in = np.ones(cs, bool)
    for o in corners:
        q = at(inside, o)
        any_in |= q
        all_in &= q
    active = any_in & ~all_in
    idx = np.argwhere(active)
    vid = -np.ones(cs, np.int64)
    vid[active] = np.arange(len(idx))
    acc = np.zeros((len(idx), 3))
    cnt = np.zeros(len(idx))
    for o in corners:
        for axis in range(3):
            if o[axis]:
                continue
            p = list(o)
            p[axis] = 1
            A = D[idx[:, 0] + o[0], idx[:, 1] + o[1], idx[:, 2] + o[2]]
            B = D[idx[:, 0] + p[0], idx[:, 1] + p[1], idx[:, 2] + p[2]]
            e = (A < 0) != (B < 0)
            t = A[e] / (A[e] - B[e])
            pos = np.tile(np.array(o, float), (e.sum(), 1))
            pos[:, axis] = t
            acc[e] += pos
            cnt[e] += 1
    verts = lo + (idx + acc / cnt[:, None]) * v
    quads = []
    for axis in range(3):
        u, w = (axis + 1) % 3, (axis + 2) % 3
        sl0 = [slice(None)] * 3
        sl1 = [slice(None)] * 3
        sl0[axis] = slice(0, -1)
        sl1[axis] = slice(1, None)
        a0 = inside[tuple(sl0)]
        a1 = inside[tuple(sl1)]
        e = a0 != a1
        E = np.argwhere(e)
        keep = (E[:, u] > 0) & (E[:, w] > 0)
        E = E[keep]
        flip = a0[E[:, 0], E[:, 1], E[:, 2]]

        def cell(du, dw):
            C = E.copy()
            C[:, u] -= du
            C[:, w] -= dw
            return vid[C[:, 0], C[:, 1], C[:, 2]]

        q = np.stack([cell(1, 1), cell(0, 1), cell(0, 0), cell(1, 0)], 1)
        q[~flip] = q[~flip][:, ::-1]
        quads.append(q)
    return verts, np.concatenate(quads)


def sample(G, lo, v, P):
    g = (P - lo) / v
    g = np.clip(g, 0, np.array(G.shape) - 1.001)
    i = np.floor(g).astype(int)
    t = g - i
    x, y, z = i.T
    a, b, c = t.T
    r = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                wgt = (a if dx else 1 - a) * (b if dy else 1 - b) * (c if dz else 1 - c)
                r = r + wgt * G[x + dx, y + dy, z + dz]
    return r


def blur(G, r):
    out = G.astype(F)
    for axis in range(3):
        for _ in range(2):
            pad = [(0, 0)] * 3
            pad[axis] = (r + 1, r)
            c = np.cumsum(np.pad(out, pad, mode="edge"), axis=axis, dtype=np.float64)
            n = out.shape[axis]
            hi = np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=axis)
            lo = np.take(c, np.arange(0, n), axis=axis)
            out = ((hi - lo) / (2 * r + 1)).astype(F)
    return out


def bake_masks(form, P, N, scale):
    """Return (occlusion, edge wear, per-mass tone) sampled from the volume."""
    D, lo, v = form.D, form.lo, form.voxel
    occ = np.zeros(len(P))
    tot = 0
    for i, s in enumerate((0.25, 0.5, 1.0, 1.8, 3.0)):
        dist = s * scale
        wgt = 1.0 / (1 + i * 0.6)
        occ += wgt * np.clip(sample(D, lo, v, P + N * dist) / dist, 0, 1)
        tot += wgt
    occ /= tot
    r = max(1, int(round(0.35 * scale / v)))
    B = blur((D < 0).astype(F), r)
    fill = sample(B, lo, v, P)
    wear = np.clip((0.5 - fill) * 4.0, 0, 1)
    tone = sample(form.T, lo, v, P - N * v * 1.5)
    return occ, wear, tone


def tunnel(cx, cz, rx, rz, flare=0.25, skew=0.0, k=0.6, depth=4.0, square=2.0, bottom=-20, rough=0.0, seed=1):
    """Carved arch opening running along Y. rough breaks the outline into facets."""
    rng = np.random.default_rng(seed)
    knots = np.linspace(-0.4, math.pi + 0.4, 9)
    offs = rng.uniform(-1, 1, 9) * rough
    offs[3:6] = np.abs(offs[3:6]) * 0.6

    def cut(D, X, Y, Z):
        zz = Z - cz
        xx = X - cx - skew * np.maximum(zz, 0)
        grow = 1 + flare * (Y / depth) ** 2
        if rough > 0:
            ang = np.arctan2(zz, xx)
            ang = np.where(ang < -1.5, ang + math.tau, ang)
            grow = grow * (1 + np.interp(ang, knots, offs).astype(F))
        ax = np.abs(xx) / (rx * grow)
        az = np.maximum(zz, 0) / (rz * grow)
        r = (ax ** square + az ** square) ** (1 / square)
        d = (r - 1) * min(rx, rz)
        d = np.maximum(d, bottom - Z)
        return smax(D, -d, k).astype(F)
    return cut

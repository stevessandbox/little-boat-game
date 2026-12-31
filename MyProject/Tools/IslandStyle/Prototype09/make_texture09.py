"""Generate T_Underwater09, a tileable detail texture.
R soft cells (pores), G broad mottling, B fine grain, A cell rims."""
from pathlib import Path

import numpy as np
from PIL import Image

N = 512
OUT = Path(__file__).resolve().parents[3] / "Saved" / "IslandStyle" / "Prototype09" / "source"
rng = np.random.default_rng(9)
y, x = np.mgrid[0:N, 0:N] / N


def noise(f):
    fy, fx = np.fft.fftfreq(N)[:, None] * N, np.fft.fftfreq(N)[None] * N
    spec = np.fft.fft2(rng.normal(size=(N, N))) * np.exp(-(fx ** 2 + fy ** 2) / (2 * f * f))
    a = np.real(np.fft.ifft2(spec))
    return np.clip(0.5 + a / a.std() * 0.2, 0, 1)


K = 12
pts = (np.stack(np.meshgrid(np.arange(K), np.arange(K)), -1).reshape(-1, 2) + rng.uniform(0.15, 0.85, (K * K, 2))) / K
wx, wy = x + (noise(4) - 0.5) * 0.05, y + (noise(4) - 0.5) * 0.05
d1, d2 = np.full((N, N), 9.0), np.full((N, N), 9.0)
for px, py in pts:
    dx, dy = np.abs(wx - px) % 1, np.abs(wy - py) % 1
    d = np.hypot(np.minimum(dx, 1 - dx), np.minimum(dy, 1 - dy)) * K
    d2 = np.minimum(d2, np.maximum(d1, d))
    d1 = np.minimum(d1, d)
pore = np.clip(1 - d1 / 0.55, 0, 1)
rim = np.clip(1 - (d2 - d1) / 0.5, 0, 1)
img = np.stack([pore * pore * (3 - 2 * pore), noise(3), noise(40), rim], -1)
Image.fromarray((img * 255 + 0.5).astype(np.uint8), "RGBA").save(OUT / "T_Underwater09.png")

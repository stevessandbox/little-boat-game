"""Read-only checks of 1600x900 Check frames. Requires desktop Python, NumPy and Pillow."""
from pathlib import Path

import numpy as np
from PIL import Image

SAVED = Path(__file__).resolve().parents[2] / "Saved"
SHAPES = ("Sinusoidal", "Sharpened", "Gerstner")


def appearance(path):
    gray = np.asarray(Image.open(path).convert("L"), dtype=float)
    if gray.shape != (900, 1600):
        raise ValueError(f"Expected 1600x900: {path}")
    glints = 100 * np.mean(gray[505:850, 470:920] > 240)
    sea = gray[20:300, 1100:1570]
    h, w = sea.shape
    fy, fx = np.meshgrid(np.fft.fftfreq(h), np.fft.fftfreq(w), indexing="ij")
    freq = np.hypot(fx, fy)
    window = np.outer(np.hanning(h), np.hanning(w))
    spectrum = np.fft.fft2((sea - sea.mean()) * window)
    power = abs(spectrum[(freq >= 1/34) & (freq <= 1/14)])**2
    rms = np.sqrt(power.sum() / (w*h * (window**2).sum()))
    peaks = 100 * np.sort(power)[-10:].sum() / power.sum()
    print(f"{path.stem}: glints {glints:.3f}% band RMS {rms:.3f} top-ten power {peaks:.2f}%")


def normals(path, shape):
    # Independent projection of the shipped profile. Use forward fixed-point
    # iteration here, not the runtime Newton solver, to recover the rest point.
    a, length, period, direction, phase = np.array([
        [.16, 14, 3, 12, 0], [.09, 9, 2.4, -32, 73],
        [.05, 5.6, 1.9, 68, 157], [.025, 3.7, 1.54, -58, 241],
    ]).T
    d = np.array([np.cos(np.radians(direction)), np.sin(np.radians(direction))])
    k = 2*np.pi*d/length
    phase = np.radians(phase) - 2*np.pi*1.97/period
    ratio = 1.65 if shape == "Gerstner" else 0
    harmonic = .18 if shape == "Sharpened" else 0
    y, x = np.mgrid[100:800:5, 1200:1500:5]
    rays = np.stack([799.5-x, 449.5-y], -1) * np.tan(np.radians(34))/800
    rest = rays*43 + [0, 4]
    for _ in range(16):
        theta = rest @ k + phase
        s, c = np.sin(theta), np.cos(theta)
        z = (s + harmonic*(2*s*s-1)) @ a
        rest = rays*(43-z[..., None]) + [0, 4] - (a*ratio*c) @ d.T
    tangents = []
    for axis in range(2):
        xy = np.eye(2)[axis] - (a*ratio*s*k[axis]) @ d.T
        dz = (a*c*(1+4*harmonic*s)) @ k[axis]
        tangents.append(np.concatenate([xy, dz[..., None]], -1))
    expected = np.cross(*tangents)
    expected /= np.linalg.norm(expected, axis=-1, keepdims=True)
    rgb = np.asarray(Image.open(path).convert("RGB"), dtype=float)[y, x] / 255
    measured = 2*rgb**2.2 - 1
    measured /= np.linalg.norm(measured, axis=-1, keepdims=True)
    angles = np.degrees(np.arccos(np.clip((expected*measured).sum(-1), -1, 1)))
    print(f"{shape}: WorldNormal approximate median/p95 degrees {np.percentile(angles,[50,95])}")
    if not np.isfinite(angles).all() or np.percentile(angles, 95) > 1.5:
        raise ValueError(f"Inspect the normal capture or profile: {path}")


if __name__ == "__main__":
    baseline = SAVED / "WaterLab_v03" / "25" / "Gameplay.png"
    if baseline.exists():
        appearance(baseline)
    for grid in ("25", "50"):
        folder = SAVED / "WaterLab_v031" / grid
        print(f"{grid} cm")
        for mode in SHAPES:
            appearance(folder / f"{mode}_Gameplay.png")
            normals(folder / f"{mode}_Normal.png", mode)

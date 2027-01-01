"""Measure grain, sharpness and ghost trails in Prototype 17 diagnostic captures."""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

SAVED = Path(__file__).resolve().parents[3] / "Saved" / "IslandStyle" / "Prototype17"
CAP = SAVED / "captures"
OUT = SAVED / "captures" / "analysis"
OUT.mkdir(parents=True, exist_ok=True)


def load(path):
    return np.asarray(Image.open(path).convert("RGB"), np.float32)


def crab_mask(im):
    r, g, b = im[..., 0], im[..., 1], im[..., 2]
    return (r > 85) & (r > g + 22) & (r > b + 18) & (g < 170)


def laplacian(gray):
    k = np.array([[0, 1, 0], [1, -4, 1], [0, 1, 0]], np.float32)
    p = np.pad(gray, 1, mode="edge")
    out = np.zeros_like(gray)
    for i in range(3):
        for j in range(3):
            out += k[i, j] * p[i : i + gray.shape[0], j : j + gray.shape[1]]
    return out


def highpass_std(gray, mask):
    blur = gray.copy()
    p = np.pad(gray, 1, mode="edge")
    acc = np.zeros_like(gray)
    for i in range(3):
        for j in range(3):
            acc += p[i : i + gray.shape[0], j : j + gray.shape[1]]
    blur = acc / 9.0
    hp = gray - blur
    if not mask.any():
        return 0.0
    return float(hp[mask].std())


def trail_score(frames):
    if len(frames) < 2:
        return 0.0
    scores = []
    for a, b in zip(frames, frames[1:]):
        ma, mb = crab_mask(a), crab_mask(b)
        union = ma | mb
        if not union.any():
            continue
        # Residual crab-coloured pixels that appear where the previous crab was
        # but the current crab is not: a trail / afterimage candidate.
        leftover = ma & ~mb
        if leftover.any():
            scores.append(float(leftover.sum()) / float(max(ma.sum(), 1)))
        else:
            scores.append(0.0)
        diff = np.abs(a - b).mean(axis=2)
        scores.append(float(diff[union].mean()) / 255.0)
    return float(np.mean(scores)) if scores else 0.0


def sheet(paths, dest, labels):
    images = [Image.open(p).convert("RGB") for p in paths]
    w, h = images[0].size
    canvas = Image.new("RGB", (w * len(images), h + 28), (18, 18, 18))
    draw = ImageDraw.Draw(canvas)
    for i, (im, label) in enumerate(zip(images, labels)):
        canvas.paste(im, (i * w, 28))
        draw.text((i * w + 8, 6), label, fill=(240, 240, 240))
    canvas.save(dest)


def analyze_clarity():
    rows = []
    folder = CAP / "diagnose" / "clarity"
    if not folder.exists():
        return rows
    for path in sorted(folder.glob("*.png")):
        im = load(path)
        mask = crab_mask(im)
        gray = im.mean(axis=2)
        lap = laplacian(gray)
        rows.append(
            dict(
                name=path.stem,
                crab_px=int(mask.sum()),
                crab_lap=round(float(np.abs(lap[mask]).mean()) if mask.any() else 0.0, 3),
                crab_hp=round(highpass_std(gray, mask), 3),
                crab_std=round(float(gray[mask].std()) if mask.any() else 0.0, 3),
            )
        )
    return rows


def analyze_ghost():
    rows = []
    folder = CAP / "diagnose" / "ghost"
    if not folder.exists():
        return rows
    groups = {}
    for path in sorted(folder.glob("*_f*.png")):
        key = path.stem.rsplit("_f", 1)[0]
        groups.setdefault(key, []).append(path)
    for key, paths in groups.items():
        frames = [load(p) for p in paths]
        masks = [crab_mask(im) for im in frames]
        gray = [im.mean(axis=2) for im in frames]
        hp = [highpass_std(g, m) for g, m in zip(gray, masks)]
        rows.append(
            dict(
                name=key,
                frames=len(frames),
                crab_px=int(np.mean([m.sum() for m in masks])),
                hp=round(float(np.mean(hp)), 3),
                trail=round(trail_score(frames), 4),
            )
        )
        sheet(paths, OUT / (key + ".png"), [p.stem[-3:] for p in paths])
    return rows


def main():
    report = dict(clarity=analyze_clarity(), ghost=analyze_ghost())
    (SAVED / "analyze_clarity.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()

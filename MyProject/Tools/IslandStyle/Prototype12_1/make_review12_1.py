"""Build Prototype 12.1 comparison sheets for visual review."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SAVED = Path(__file__).resolve().parents[3] / "Saved" / "IslandStyle" / "Prototype12_1"
OUT = SAVED / "comparisons"
OUT.mkdir(exist_ok=True)
font = ImageFont.truetype("arial.ttf", 26)
VIEWS = [v["name"] for v in json.loads((SAVED / "views.json").read_text())]
CAP = SAVED / "captures" / "capture"


def tile(path, label, w=800):
    im = Image.open(path).convert("RGB").resize((w, w * 9 // 16), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, d.textlength(label, font=font) + 16, 36), fill=(0, 0, 0))
    d.text((8, 4), label, fill="white", font=font)
    return im


def sheet(tiles, cols, path):
    w, h = tiles[0].size
    im = Image.new("RGB", (w * cols, h * ((len(tiles) + cols - 1) // cols)), (20, 20, 20))
    for i, t in enumerate(tiles):
        im.paste(t, ((i % cols) * w, (i // cols) * h))
    im.save(path, quality=88)
    return im


def row(names, view, labels=None):
    tiles = []
    for i, name in enumerate(names):
        p = CAP / f"{name}_{view}.png"
        if p.exists():
            label = labels[i] if labels else name
            tiles.append(tile(p, f"{label} - {view}", 960))
    return tiles


# Required comparison: Original, Readable, reduced distortion, promising alternative.
for view in VIEWS:
    tiles = row(
        ["Original", "Readable", "ClearRead", "Balanced"],
        view,
        ["P11/P12 Original", "P12 Readable", "P12.1 ClearRead", "P12.1 Balanced"],
    )
    if tiles:
        sheet(tiles, 2, OUT / f"best_{view}.jpg")

pair = []
for view in ("01_SailingReef", "02_SailingShallow", "03_SailingDeep", "05_NearSurface", "04_AboveReef", "07_Overhead"):
    pair.extend(row(
        ["Original", "Readable", "ClearRead", "Balanced"],
        view,
        ["Original", "Readable", "ClearRead", "Balanced"],
    ))
if pair:
    sheet(pair, 2, OUT / "_original_readable_clear_balanced.jpg")

# Distortion ladder.
for view in ("01_SailingReef", "02_SailingShallow", "03_SailingDeep", "05_NearSurface"):
    tiles = row(
        ["Readable", "Refract106", "Refract103", "ClearRead", "RefractOff", "WavesOff"],
        view,
        ["Readable 1.10", "Refract 1.06", "Refract 1.03", "ClearRead 1.02", "RefractOff 1.00", "WavesOff"],
    )
    if tiles:
        sheet(tiles, 2, OUT / f"refract_{view}.jpg")

# Cross-pattern isolation.
for view in ("01_SailingReef", "02_SailingShallow", "07_Overhead"):
    tiles = row(
        ["Readable", "NearOnly", "DistantOnly", "DistantAOnly", "DistantBOnly", "WavesOff", "NearSoft", "ReflectOff"],
        view,
        ["Readable", "NearOnly", "DistantOnly", "DistantAOnly", "DistantBOnly", "WavesOff", "NearSoft", "ReflectOff"],
    )
    if tiles:
        sheet(tiles, 2, OUT / f"pattern_{view}.jpg")

# Surface sheen.
for view in ("01_SailingReef", "02_SailingShallow"):
    tiles = row(
        ["Readable", "ClearRead", "Balanced", "ReflectSoft", "ReflectOff"],
        view,
        ["Readable", "ClearRead", "Balanced", "ReflectSoft", "ReflectOff"],
    )
    if tiles:
        sheet(tiles, 2, OUT / f"surface_{view}.jpg")

print("wrote", OUT)

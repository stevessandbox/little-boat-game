"""Build Prototype 12.2 comparison sheets for visual review."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SAVED = Path(__file__).resolve().parents[3] / "Saved" / "IslandStyle" / "Prototype12_2"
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
            tiles.append(tile(p, f"{(labels[i] if labels else name)} - {view}", 960))
    return tiles


for view in VIEWS:
    tiles = row(
        ["ClearRead", "NearBalanced", "NearSoft16", "NearTile", "LayerAlt"],
        view,
        ["ClearRead surface", "Near 0.14", "Near 0.16", "Near scale 768", "Distant layers"],
    )
    if tiles:
        sheet(tiles, 2, OUT / f"surface_{view}.jpg")

for view in VIEWS:
    tiles = row(
        ["ClearRead", "Refined", "BalancedRefined", "LayerRefined"],
        view,
        ["ClearRead original coral", "Refined coral", "Near 0.14 + refined", "Distant layers + refined"],
    )
    if tiles:
        sheet(tiles, 2, OUT / f"coral_{view}.jpg")

pair = []
for view in ("01_SailingReef", "02_SailingShallow", "04_AboveReef", "05_NearSurface"):
    pair.extend(row(["ClearRead", "Refined"], view, ["ClearRead original coral", "Refined coral"]))
if pair:
    sheet(pair, 2, OUT / "_coral_original_vs_refined.jpg")

print("wrote", OUT)

"""Build Prototype 12.3 comparison sheets for visual review."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SAVED = Path(__file__).resolve().parents[3] / "Saved" / "IslandStyle" / "Prototype12_3"
OUT = SAVED / "comparisons"
OUT.mkdir(exist_ok=True)
font = ImageFont.truetype("arial.ttf", 26)
VIEWS = [v["name"] for v in json.loads((SAVED / "views.json").read_text()) if v["name"] in (
    "01_SailingReef", "02_SailingShallow", "05_NearSurface", "07_Overhead"
)]
CAP = SAVED / "captures" / "capture"
LOOKS = ("ClearRead", "NearBalanced", "LayerAlt")
PALETTES = ("Original", "Refined", "Organic")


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


def row(names, labels, w=960):
    tiles = []
    for name, label in zip(names, labels):
        p = CAP / f"{name}.png"
        if p.exists():
            tiles.append(tile(p, label, w))
    return tiles


for view in VIEWS:
    tiles = row(
        [f"{look}_Original_{view}" for look in LOOKS],
        [f"{look} + Original" for look in LOOKS],
    )
    if tiles:
        sheet(tiles, 3, OUT / f"water_{view}.jpg")

    tiles = row(
        [f"ClearRead_{pal}_{view}" for pal in PALETTES],
        [f"ClearRead + {pal}" for pal in PALETTES],
    )
    if tiles:
        sheet(tiles, 3, OUT / f"coral_{view}.jpg")

    tiles = row(
        [f"NearBalanced_{pal}_{view}" for pal in PALETTES],
        [f"NearBalanced + {pal}" for pal in PALETTES],
    )
    if tiles:
        sheet(tiles, 3, OUT / f"combined_{view}.jpg")

pair = []
for view in VIEWS:
    pair.extend(row(
        [f"ClearRead_{pal}_{view}" for pal in PALETTES],
        [f"{pal} - {view}" for pal in PALETTES],
    ))
if pair:
    sheet(pair, 3, OUT / "_coral_original_refined_organic.jpg")

ui_shots = sorted((CAP).glob("ui_*.png"))
if ui_shots:
    tiles = [tile(p, p.stem, 960) for p in ui_shots]
    sheet(tiles, 1, OUT / "_viewer_ui.jpg")

print("wrote", OUT)

"""Build Prototype 13.2 comparison sheets for visual review."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SAVED = Path(__file__).resolve().parents[3] / "Saved" / "IslandStyle" / "Prototype13_2"
OUT = SAVED / "comparisons"
OUT.mkdir(exist_ok=True)
font = ImageFont.truetype("arial.ttf", 22)
VIEWS = [v["name"] for v in json.loads((SAVED / "views.json").read_text())]
COMBINED13 = SAVED / "captures" / "combined"
CAP = SAVED / "captures" / "capture"
ROCKS = SAVED / "captures" / "rocks"
NOBUBBLE = SAVED / "captures" / "nobubble"
ORIGINAL = SAVED / "captures" / "originalrocks"
GAME = SAVED / "captures" / "gameplay"
LOOKS = ["Combined", "Hybrid", "Forest", "Refined"]
ROCK_VIEWS = ["01_BeachApproach", "08_SailingReef", "05_ShallowSand"]


def tile(path, label, w=640):
    im = Image.open(path).convert("RGB").resize((w, w * 9 // 16), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, min(im.width, int(d.textlength(label, font=font) + 16)), 32), fill=(0, 0, 0))
    d.text((8, 4), label, fill="white", font=font)
    return im


def sheet(tiles, cols, path):
    if not tiles:
        return
    w, h = tiles[0].size
    im = Image.new("RGB", (w * cols, h * ((len(tiles) + cols - 1) // cols)), (20, 20, 20))
    for i, t in enumerate(tiles):
        im.paste(t, ((i % cols) * w, (i // cols) * h))
    im.save(path, quality=90)


def pair(view):
    tiles = []
    proto = COMBINED13 / ("Proto13Combined_" + view + ".png")
    if proto.exists():
        tiles.append(tile(proto, "Prototype 13 Combined"))
    for look in LOOKS:
        path = CAP / (look + "_" + view + ".png")
        if path.exists():
            tiles.append(tile(path, look))
    sheet(tiles, 3, OUT / (view + ".jpg"))
    hybrid = CAP / ("Hybrid_" + view + ".png")
    combined = CAP / ("Combined_" + view + ".png")
    if proto.exists() and hybrid.exists():
        sheet([tile(proto, "Prototype 13 Combined", 800), tile(hybrid, "Hybrid", 800)], 2, OUT / ("pair_" + view + ".jpg"))
    elif combined.exists() and hybrid.exists():
        sheet([tile(combined, "Combined", 800), tile(hybrid, "Hybrid", 800)], 2, OUT / ("pair_" + view + ".jpg"))


def rocks(view):
    original = ORIGINAL / ("OriginalRocks_" + view + ".png")
    restrained = ROCKS / ("RestrainedRocks_" + view + ".png")
    nobubble = NOBUBBLE / ("RestrainedNoBubble_" + view + ".png")
    tiles = []
    if original.exists():
        tiles.append(tile(original, "Original rocks", 640))
    if restrained.exists():
        tiles.append(tile(restrained, "Reduced rocks", 640))
    if nobubble.exists():
        tiles.append(tile(nobubble, "Reduced, no bubbles", 640))
    if len(tiles) >= 2:
        sheet(tiles, len(tiles), OUT / ("rocks_" + view + ".jpg"))


def gameplay(view):
    tiles = []
    for folder, prefix, label in (
        (GAME, "OriginalRocks_", "Gameplay original"),
        (GAME, "RestrainedRocks_", "Gameplay reduced"),
        (GAME, "RestrainedNoBubble_", "Gameplay no bubbles"),
    ):
        path = folder / (prefix + view + ".png")
        if path.exists():
            tiles.append(tile(path, label, 640))
    if len(tiles) >= 2:
        sheet(tiles, len(tiles), OUT / ("gameplay_" + view + ".jpg"))


def overview():
    tiles = []
    for view in VIEWS:
        proto = COMBINED13 / ("Proto13Combined_" + view + ".png")
        hybrid = CAP / ("Hybrid_" + view + ".png")
        if proto.exists():
            tiles.append(tile(proto, "Combined " + view, 480))
        if hybrid.exists():
            tiles.append(tile(hybrid, "Hybrid " + view, 480))
    sheet(tiles, 2, OUT / "_overview.jpg")


for view in VIEWS:
    pair(view)
for view in ROCK_VIEWS:
    rocks(view)
    gameplay(view)
overview()
print("wrote", OUT)

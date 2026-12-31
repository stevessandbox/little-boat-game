"""Build Prototype 13.1 comparison sheets for visual review."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SAVED = Path(__file__).resolve().parents[3] / "Saved" / "IslandStyle" / "Prototype13_1"
OUT = SAVED / "comparisons"
OUT.mkdir(exist_ok=True)
font = ImageFont.truetype("arial.ttf", 22)
VIEWS = [v["name"] for v in json.loads((SAVED / "views.json").read_text())]
COMBINED13 = SAVED / "captures" / "combined"
CAP = SAVED / "captures" / "capture"
ROCKS = SAVED / "captures" / "rocks"
LOOKS = ["Combined", "Detail", "Edge", "Refined"]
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
    refined = CAP / ("Refined_" + view + ".png")
    combined = CAP / ("Combined_" + view + ".png")
    if proto.exists() and refined.exists():
        sheet([tile(proto, "Prototype 13 Combined", 800), tile(refined, "Refined", 800)], 2, OUT / ("pair_" + view + ".jpg"))
    elif combined.exists() and refined.exists():
        sheet([tile(combined, "Combined", 800), tile(refined, "Refined", 800)], 2, OUT / ("pair_" + view + ".jpg"))


def rocks(view):
    original = CAP / ("Refined_" + view + ".png")
    restrained = ROCKS / ("RestrainedRocks_" + view + ".png")
    if original.exists() and restrained.exists():
        sheet(
            [tile(original, "Original rocks", 800), tile(restrained, "Restrained rocks", 800)],
            2,
            OUT / ("rocks_" + view + ".jpg"),
        )


def overview():
    tiles = []
    for view in VIEWS:
        proto = COMBINED13 / ("Proto13Combined_" + view + ".png")
        refined = CAP / ("Refined_" + view + ".png")
        if proto.exists():
            tiles.append(tile(proto, "Combined " + view, 480))
        if refined.exists():
            tiles.append(tile(refined, "Refined " + view, 480))
    sheet(tiles, 2, OUT / "_overview.jpg")


for view in VIEWS:
    pair(view)
for view in ROCK_VIEWS:
    rocks(view)
overview()
print("wrote", OUT)

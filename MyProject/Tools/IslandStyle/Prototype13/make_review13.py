"""Build Prototype 13 comparison sheets for visual review."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SAVED = Path(__file__).resolve().parents[3] / "Saved" / "IslandStyle" / "Prototype13"
OUT = SAVED / "comparisons"
OUT.mkdir(exist_ok=True)
font = ImageFont.truetype("arial.ttf", 22)
VIEWS = [v["name"] for v in json.loads((SAVED / "views.json").read_text())]
ORIG = SAVED / "captures" / "original"
CAP = SAVED / "captures" / "capture"
MULTI = SAVED / "captures" / "multi"
LOOKS = ["Control", "Scale", "Macro", "Warp", "Combined"]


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
    original = ORIG / ("Original_" + view + ".png")
    if original.exists():
        tiles.append(tile(original, "Original Ground07"))
    for look in LOOKS:
        path = CAP / (look + "_" + view + ".png")
        if path.exists():
            tiles.append(tile(path, look))
    multi = MULTI / ("Multi_" + view + ".png")
    if multi.exists():
        tiles.append(tile(multi, "Multi"))
    sheet(tiles, 3, OUT / (view + ".jpg"))
    control = CAP / ("Control_" + view + ".png")
    combined = CAP / ("Combined_" + view + ".png")
    if original.exists() and combined.exists():
        sheet([tile(original, "Original Ground07", 800), tile(combined, "Combined", 800)], 2, OUT / ("pair_" + view + ".jpg"))
    elif control.exists() and combined.exists():
        sheet([tile(control, "Control", 800), tile(combined, "Combined", 800)], 2, OUT / ("pair_" + view + ".jpg"))


def overview():
    tiles = []
    for view in VIEWS:
        original = ORIG / ("Original_" + view + ".png")
        combined = CAP / ("Combined_" + view + ".png")
        if original.exists():
            tiles.append(tile(original, "Original " + view, 480))
        if combined.exists():
            tiles.append(tile(combined, "Combined " + view, 480))
    sheet(tiles, 2, OUT / "_overview.jpg")


for view in VIEWS:
    pair(view)
overview()
print("wrote", OUT)

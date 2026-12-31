"""Join matching before/after captures."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SAVED = Path(__file__).resolve().parents[3] / "Saved" / "IslandStyle" / "Prototype10"
OUT = SAVED / "comparisons"
OUT.mkdir(exist_ok=True)
font = ImageFont.truetype("arial.ttf", 28)


def sheet(tiles, cols, path):
    w, h = tiles[0].size
    im = Image.new("RGB", (w * cols, h * ((len(tiles) + cols - 1) // cols)), (20, 20, 20))
    for i, t in enumerate(tiles):
        im.paste(t, ((i % cols) * w, (i // cols) * h))
    im.save(path, quality=88)


thumbs = []
for v in json.loads((SAVED / "views.json").read_text()):
    n = v["name"]
    im = Image.new("RGB", (2400, 725), (20, 20, 20))
    d = ImageDraw.Draw(im)
    for i, (tag, label) in enumerate((("before", "Before (Prototype 09)"), ("after", "After (Prototype 10)"))):
        im.paste(Image.open(SAVED / "captures" / tag / f"{n}.png").convert("RGB").resize((1200, 675), Image.LANCZOS), (i * 1200, 50))
        d.text((i * 1200 + 16, 10), f"{label} - {n}", fill="white", font=font)
    im.save(OUT / (n + ".jpg"), quality=90)
    thumbs.append(im.resize((800, 242), Image.LANCZOS))
sheet(thumbs, 2, OUT / "_overview.jpg")

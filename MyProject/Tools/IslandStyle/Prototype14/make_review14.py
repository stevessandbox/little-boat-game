"""Build Prototype 14 review sheets."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SAVED = Path(__file__).resolve().parents[3] / "Saved" / "IslandStyle" / "Prototype14"
OUT = SAVED / "comparisons"
OUT.mkdir(exist_ok=True)
font = ImageFont.truetype("arial.ttf", 22)
VIEWS = [v["name"] for v in json.loads((SAVED / "views.json").read_text())]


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


habitat = []
for name in VIEWS:
    path = SAVED / "captures" / "habitat" / (name + ".png")
    if path.exists():
        habitat.append(tile(path, name))
sheet(habitat, 2, OUT / "_habitats.jpg")

disturb = []
for name in ("01_Before", "02_Retreat", "03_Shelter", "04_After"):
    path = SAVED / "captures" / "disturb" / (name + ".png")
    if path.exists():
        disturb.append(tile(path, name, 800))
sheet(disturb, 2, OUT / "_disturb.jpg")
print("wrote", OUT)

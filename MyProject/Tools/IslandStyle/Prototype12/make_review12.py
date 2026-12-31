"""Build original-versus-look comparison sheets."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SAVED = Path(__file__).resolve().parents[3] / "Saved" / "IslandStyle" / "Prototype12"
OUT = SAVED / "comparisons"
OUT.mkdir(exist_ok=True)
font = ImageFont.truetype("arial.ttf", 26)
VIEWS = [v["name"] for v in json.loads((SAVED / "views.json").read_text())]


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


cap = SAVED / "captures" / "capture"
looks = sorted({p.name.split("_", 1)[0] for p in cap.glob("*.png") if not p.name.startswith("ReflectOff") and not p.name.startswith("ReadableUnder")})
for view in VIEWS:
    tiles = []
    for look in ["Original"] + [n for n in looks if n != "Original"]:
        p = cap / f"{look}_{view}.png"
        if p.exists():
            tiles.append(tile(p, f"{look} - {view}", 960))
    if tiles:
        sheet(tiles, 2, OUT / f"{view}.jpg")

best_rows = []
for view in VIEWS:
    pair = []
    for name, label in ((f"Original_{view}.png", "Original"), (f"Atmosphere_{view}.png", "Atmosphere"),
                        (f"Readable_{view}.png", "Readable"), (f"ClearShallow_{view}.png", "ClearShallow"),
                        (f"ReflectOff_{view}.png", "Original, reflections off")):
        p = cap / name
        if p.exists():
            pair.append(tile(p, f"{label} - {view}", 960))
    if pair:
        sheet(pair, 2, OUT / f"best_{view}.jpg")
        best_rows.append(Image.open(OUT / f"best_{view}.jpg").convert("RGB").resize((960, 540), Image.LANCZOS))

pair = []
for view in ("01_SailingReef", "02_SailingShallow", "03_SailingDeep", "05_NearSurface"):
    for name, label in ((f"Original_{view}.png", "Original"), (f"Readable_{view}.png", "Readable")):
        p = cap / name
        if p.exists():
            pair.append(tile(p, f"{label} - {view}", 960))
if pair:
    sheet(pair, 2, OUT / "_original_vs_readable.jpg")

if best_rows:
    sheet(best_rows, 1, OUT / "_overview.jpg")
print("wrote", OUT)

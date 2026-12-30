"""Join matching before/after captures side by side."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SAVED = Path(r"d:\GitHubRepos\little-boat-game\MyProject\Saved\IslandStyle\Prototype04")
OUT = SAVED / "comparisons"
OUT.mkdir(exist_ok=True)
font = ImageFont.truetype("arial.ttf", 28)


def pair(name, left, right, h=675):
    im = Image.new("RGB", (2400, h + 50), (20, 20, 20))
    d = ImageDraw.Draw(im)
    for i, (src, label) in enumerate(((left, "Before (Prototype 03)"), (right, "After (Prototype 04)"))):
        im.paste(Image.open(src).convert("RGB").resize((1200, h), Image.LANCZOS), (i * 1200, 50))
        d.text((i * 1200 + 16, 10), f"{label} - {name}", fill="white", font=font)
    im.save(OUT / (name + ".jpg"), quality=90)
    return im


thumbs = []
for v in json.loads((SAVED / "views.json").read_text()):
    n = v["name"]
    a, b = SAVED / "captures" / "before" / f"{n}.png", SAVED / "captures" / "after" / f"{n}.png"
    if a.exists() and b.exists():
        thumbs.append(pair(n, a, b).resize((800, 242), Image.LANCZOS))
for n in ("B_close", "B_full", "boulder_close", "boulder_full"):
    D = SAVED / "diagnostics"
    pair("Clay_" + n, D / f"before_{n}.png", D / f"after_{n}.png", 800)
sheet = Image.new("RGB", (1600, 242 * ((len(thumbs) + 1) // 2)))
for i, t in enumerate(thumbs):
    sheet.paste(t, ((i % 2) * 800, (i // 2) * 242))
sheet.save(OUT / "_overview.jpg", quality=88)

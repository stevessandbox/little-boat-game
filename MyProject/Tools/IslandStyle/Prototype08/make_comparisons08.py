"""Join matching before/after captures side by side."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SAVED = Path(r"d:\GitHubRepos\little-boat-game\MyProject\Saved\IslandStyle\Prototype08")
OUT = SAVED / "comparisons"
OUT.mkdir(exist_ok=True)
font = ImageFont.truetype("arial.ttf", 28)


def pair(name, left, right, h=675):
    im = Image.new("RGB", (2400, h + 50), (20, 20, 20))
    d = ImageDraw.Draw(im)
    for i, (src, label) in enumerate(((left, "Before (Prototype 07)"), (right, "After (Prototype 08)"))):
        im.paste(Image.open(src).convert("RGB").resize((1200, h), Image.LANCZOS), (i * 1200, 50))
        d.text((i * 1200 + 16, 10), f"{label} - {name}", fill="white", font=font)
    im.save(OUT / (name + ".jpg"), quality=90)
    return im


thumbs = []
for v in json.loads((SAVED / "views.json").read_text()):
    n = v["name"]
    a, b = SAVED / "captures" / "before" / f"{n}.png", SAVED / "captures" / "after" / f"{n}.png"
    if a.exists() and b.exists() and not n.startswith("T_"):
        thumbs.append(pair(n, a, b).resize((800, 242), Image.LANCZOS))
sheet = Image.new("RGB", (1600, 242 * ((len(thumbs) + 1) // 2)))
for i, t in enumerate(thumbs):
    sheet.paste(t, ((i % 2) * 800, (i // 2) * 242))
sheet.save(OUT / "_overview.jpg", quality=88)

# One sheet per tree: four sides, before above after.
(OUT / "trees").mkdir(exist_ok=True)
for t in json.loads((SAVED / "trees.json").read_text()):
    n = t["label"][4:]
    sheet = Image.new("RGB", (2400, 676))
    for i in range(4):
        for j, tag in enumerate(("before", "after")):
            f = SAVED / "captures" / tag / f"T_{n}_{i}.png"
            if f.exists():
                sheet.paste(Image.open(f).convert("RGB").resize((600, 338), Image.LANCZOS), (i * 600, j * 338))
    sheet.save(OUT / "trees" / f"{n}.jpg", quality=88)

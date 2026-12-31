"""Build comparisons, contact sheets, motion strips and the performance table."""
import json
import statistics
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SAVED = Path(__file__).resolve().parents[3] / "Saved" / "IslandStyle" / "Prototype11"
OUT = SAVED / "comparisons"
OUT.mkdir(exist_ok=True)
font = ImageFont.truetype("arial.ttf", 26)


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


thumbs = []
for v in json.loads((SAVED / "views.json").read_text()):
    n = v["name"]
    pair = [tile(SAVED / "captures" / t / f"{n}.png", f"{l} - {n}", 1200) for t, l in (("before", "Before (Prototype 10)"), ("after", "After (Prototype 11)"))]
    thumbs.append(sheet(pair, 2, OUT / f"{n}.jpg").resize((1200, 338), Image.LANCZOS))
sheet(thumbs, 1, OUT / "_overview.jpg")
staged = sorted(p for p in (SAVED / "captures" / "after").glob("*.png") if p.name >= "09")
sheet([tile(p, p.stem) for p in staged], 3, OUT / "_wildlife.jpg")

for d in sorted((SAVED / "motion").glob("*/")):
    f = sorted(d.glob("*.jpg"))
    if f:
        pick = [f[int(i * (len(f) - 1) / 7)] for i in range(8)]
        sheet([tile(p, f"{d.name} {int(p.stem) / 30:.1f}s", 640) for p in pick], 4, SAVED / "motion" / f"{d.name}_strip.jpg")

kit = sorted((SAVED / "previews").glob("*_side.png")) + sorted((SAVED / "previews").glob("*_top.png"))
sheet([Image.open(p).convert("RGB") for p in kit], 4, SAVED / "previews" / "fishkit.jpg")

if (SAVED / "perf.json").exists():
    rows = json.loads((SAVED / "perf.json").read_text())
    print("| Case | Fish | Schools' fish | Brains | Decisions/s | Sim ms | Upload ms | Frame ms | Game ms | Render ms | GPU ms |")
    print("| --- |" + " ---: |" * 10)
    for c in dict.fromkeys(r["case"] for r in rows):
        g = [r for r in rows if r["case"] == c]
        avg = lambda k: statistics.mean(r[k] for r in g)
        print(f"| {c} | {g[0]['individuals']} | {g[0]['school_fish']} | {g[0]['brains']} | {avg('decisions'):.0f} | {avg('sim'):.3f} | {avg('upload'):.3f} | "
              f"{avg('frame'):.2f} | {avg('game'):.2f} | {avg('render'):.2f} | {avg('gpu'):.2f} |")

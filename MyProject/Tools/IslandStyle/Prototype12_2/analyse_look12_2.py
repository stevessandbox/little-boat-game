"""Measure surface-pattern and coral differences for Prototype 12.2."""
import json
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFont, ImageStat

SAVED = Path(__file__).resolve().parents[3] / "Saved" / "IslandStyle" / "Prototype12_2"
CAP = SAVED / "captures" / "capture"
OUT = SAVED / "analysis"
OUT.mkdir(exist_ok=True)
font = ImageFont.truetype("arial.ttf", 22)

REGIONS = {
    "01_SailingReef": {"water": (20, 40, 280, 280), "coral": (430, 430, 720, 680)},
    "02_SailingShallow": {"water": (980, 80, 1480, 360), "coral": (180, 140, 620, 380)},
    "05_NearSurface": {"water": (900, 80, 1400, 360), "coral": (40, 180, 520, 620)},
}
SURFACE = ["ClearRead", "NearBalanced", "NearSoft16", "NearTile", "LayerAlt"]
CORAL = ["ClearRead", "Refined"]


def mean_abs(a, b):
    d = ImageChops.difference(a, b)
    s = ImageStat.Stat(d)
    return round(sum(s.mean) / 3.0, 3)


def crop_sheet(looks, view, box, name):
    tiles = []
    for look in looks:
        p = CAP / f"{look}_{view}.png"
        if not p.exists():
            continue
        im = Image.open(p).convert("RGB").crop(box).resize((480, 320), Image.LANCZOS)
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, d.textlength(look, font=font) + 12, 28), fill=(0, 0, 0))
        d.text((6, 3), look, fill="white", font=font)
        tiles.append(im)
    if not tiles:
        return
    w, h = tiles[0].size
    cols = min(3, len(tiles))
    sheet = Image.new("RGB", (w * cols, h * ((len(tiles) + cols - 1) // cols)), (20, 20, 20))
    for i, t in enumerate(tiles):
        sheet.paste(t, ((i % cols) * w, (i // cols) * h))
    sheet.save(OUT / name, quality=90)


out = {"surface_diff": {}, "coral_diff": {}}
base = {}
for view, boxes in REGIONS.items():
    p = CAP / f"ClearRead_{view}.png"
    if p.exists():
        base[view] = Image.open(p).convert("RGB")
    crop_sheet(SURFACE, view, boxes["water"], f"surface_{view}.jpg")
    crop_sheet(CORAL, view, boxes["coral"], f"coral_{view}.jpg")

for look in SURFACE:
    out["surface_diff"][look] = {}
    for view, boxes in REGIONS.items():
        p = CAP / f"{look}_{view}.png"
        if look not in base and view not in base:
            continue
        if not p.exists() or view not in base:
            continue
        im = Image.open(p).convert("RGB")
        out["surface_diff"][look][view] = mean_abs(base[view].crop(boxes["water"]), im.crop(boxes["water"]))

for look in CORAL:
    out["coral_diff"][look] = {}
    for view, boxes in REGIONS.items():
        p = CAP / f"{look}_{view}.png"
        if not p.exists() or view not in base:
            continue
        im = Image.open(p).convert("RGB")
        out["coral_diff"][look][view] = mean_abs(base[view].crop(boxes["coral"]), im.crop(boxes["coral"]))

# Amplified surface difference against ClearRead.
for look in SURFACE[1:]:
    for view, boxes in REGIONS.items():
        p = CAP / f"{look}_{view}.png"
        if not p.exists() or view not in base:
            continue
        a = base[view].crop(boxes["water"])
        b = Image.open(p).convert("RGB").crop(boxes["water"])
        diff = ImageEnhance.Brightness(ImageChops.difference(a, b)).enhance(8.0)
        diff.save(OUT / f"diff_{look}_{view}.jpg", quality=90)

(SAVED / "analysis.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))

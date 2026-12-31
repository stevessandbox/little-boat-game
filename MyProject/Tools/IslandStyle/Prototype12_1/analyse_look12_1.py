"""Measure underwater sharpness and surface-pattern differences."""
import json
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter, ImageStat

SAVED = Path(__file__).resolve().parents[3] / "Saved" / "IslandStyle" / "Prototype12_1"
CAP = SAVED / "captures" / "capture"
OUT = SAVED / "analysis"
OUT.mkdir(exist_ok=True)

REGIONS = {
    "01_SailingReef": {"coral": (430, 430, 720, 680), "water": (980, 280, 1380, 520), "fish": (140, 560, 280, 680)},
    "02_SailingShallow": {"coral": (180, 140, 620, 380), "water": (980, 80, 1480, 360)},
    "03_SailingDeep": {"coral": (80, 80, 520, 420), "water": (700, 420, 1200, 760)},
    "05_NearSurface": {"coral": (40, 180, 520, 620), "water": (900, 80, 1400, 360)},
    "07_Overhead": {"coral": (420, 520, 980, 860), "water": (980, 80, 1400, 360)},
}


def laplacian_var(im):
    g = im.convert("L").filter(ImageFilter.Kernel((3, 3), [0, 1, 0, 1, -4, 1, 0, 1, 0], scale=1, offset=128))
    return round(ImageStat.Stat(g).var[0], 2)


def mean_abs(a, b):
    d = ImageChops.difference(a, b)
    s = ImageStat.Stat(d)
    return round(sum(s.mean) / 3.0, 3)


looks = sorted({p.name.split("_", 1)[0] for p in CAP.glob("*_01_SailingReef.png")})
out = {"looks": looks, "sharpness": {}, "diff_vs_readable": {}, "pair_diff": {}}
readable = {}
for view in REGIONS:
    p = CAP / f"Readable_{view}.png"
    if p.exists():
        readable[view] = Image.open(p).convert("RGB")

for look in looks:
    out["sharpness"][look] = {}
    out["diff_vs_readable"][look] = {}
    for view, boxes in REGIONS.items():
        path = CAP / f"{look}_{view}.png"
        if not path.exists():
            continue
        im = Image.open(path).convert("RGB")
        out["sharpness"][look][view] = {name: laplacian_var(im.crop(box)) for name, box in boxes.items()}
        if view in readable:
            out["diff_vs_readable"][look][view] = {
                name: mean_abs(im.crop(box), readable[view].crop(box)) for name, box in boxes.items()
            }

for a, b in (("DistantAOnly", "DistantBOnly"), ("DistantOnly", "DistantAOnly"), ("Readable", "WavesOff"),
             ("Readable", "RefractOff"), ("Readable", "Refract103"), ("Readable", "NearSoft"),
             ("Readable", "DistantOnly"), ("Readable", "ReflectOff")):
    out["pair_diff"][f"{a}_vs_{b}"] = {}
    for view in REGIONS:
        pa, pb = CAP / f"{a}_{view}.png", CAP / f"{b}_{view}.png"
        if pa.exists() and pb.exists():
            ia, ib = Image.open(pa).convert("RGB"), Image.open(pb).convert("RGB")
            out["pair_diff"][f"{a}_vs_{b}"][view] = mean_abs(ia, ib)

# Crop sheets for visual review of coral and surface pattern.
for view, boxes in REGIONS.items():
    for region, box in boxes.items():
        tiles = []
        for look in ("Original", "Readable", "Refract103", "RefractOff", "NearSoft", "DistantOnly", "WavesOff", "ReflectOff", "ClearRead", "Balanced"):
            path = CAP / f"{look}_{view}.png"
            if path.exists():
                tiles.append((look, Image.open(path).convert("RGB").crop(box)))
        if not tiles:
            continue
        w, h = tiles[0][1].size
        sheet = Image.new("RGB", (w * min(4, len(tiles)), h * ((len(tiles) + 3) // 4)), (16, 16, 16))
        for i, (_, crop) in enumerate(tiles):
            sheet.paste(crop, ((i % 4) * w, (i // 4) * h))
        sheet.save(OUT / f"crop_{view}_{region}.jpg", quality=90)

(SAVED / "analysis.json").write_text(json.dumps(out, indent=1))
print(json.dumps({k: out[k] for k in ("pair_diff",)}, indent=1))
print("--- sailing coral sharpness ---")
for look in looks:
    row = out["sharpness"].get(look, {}).get("01_SailingReef", {})
    diff = out["diff_vs_readable"].get(look, {}).get("01_SailingReef", {})
    print(f"{look:16} coral={row.get('coral')} water={row.get('water')} diff={diff}")

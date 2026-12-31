"""Sample coral and water colour from Prototype 12 comparison stills."""
import json
from pathlib import Path

from PIL import Image

SAVED = Path(__file__).resolve().parents[3] / "Saved" / "IslandStyle" / "Prototype12"
CAP = SAVED / "captures" / "capture"
# Pixel boxes on 1600x900 stills: coral cluster, open water, deep seabed.
REGIONS = {
    "01_SailingReef": {"coral": (430, 430, 620, 620), "water": (980, 620, 1180, 780)},
    "02_SailingShallow": {"coral": (280, 180, 520, 360), "water": (700, 520, 980, 720)},
    "03_SailingDeep": {"coral": (520, 180, 820, 380), "water": (700, 520, 1000, 760)},
    "04_AboveReef": {"coral": (620, 520, 980, 820), "water": (200, 80, 420, 240)},
}
LOOKS = ["Original", "Atmosphere", "Readable", "ClearShallow", "AbsorbR40", "ReflectOff"]


def mean(im, box):
    crop = im.crop(box)
    px = list(crop.getdata())
    n = len(px)
    r = sum(p[0] for p in px) / n
    g = sum(p[1] for p in px) / n
    b = sum(p[2] for p in px) / n
    return [round(r, 1), round(g, 1), round(b, 1), round(r - b, 1)]


out = {}
for look in LOOKS:
    out[look] = {}
    for view, boxes in REGIONS.items():
        path = CAP / f"{look}_{view}.png"
        if not path.exists():
            continue
        im = Image.open(path).convert("RGB")
        out[look][view] = {name: mean(im, box) for name, box in boxes.items()}

(SAVED / "colour_samples.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))

"""Measure open-water differences against the NearBalanced control."""
import json
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

SAVED = Path(__file__).resolve().parents[3] / "Saved" / "IslandStyle" / "Prototype12_4"
CAP = SAVED / "captures" / "capture"
LOOKS = [
    "GraphControl", "A_Scale135", "A_Scale065", "A_EqualScale",
    "B_Rot15", "B_Rot30", "B_Rot45", "C_Distort", "D_Near10", "D_Near12", "D_Near16",
]
REGIONS = {
    "01_SailingReef": (20, 40, 280, 280),
    "05_NearSurface": (900, 80, 1400, 360),
    "07_Overhead": (40, 40, 420, 280),
    "08_CloseWater": (200, 80, 1400, 520),
}


def mean_abs(a, b):
    d = ImageChops.difference(a, b)
    s = ImageStat.Stat(d)
    return round(sum(s.mean) / 3.0, 3)


out = {}
for view, box in REGIONS.items():
    control = CAP / f"Control_{view}.png"
    if not control.exists():
        continue
    base = Image.open(control).convert("RGB").crop(box)
    out[view] = {}
    for look in LOOKS:
        p = CAP / f"{look}_{view}.png"
        if p.exists():
            out[view][look] = mean_abs(base, Image.open(p).convert("RGB").crop(box))
(SAVED / "analysis.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))

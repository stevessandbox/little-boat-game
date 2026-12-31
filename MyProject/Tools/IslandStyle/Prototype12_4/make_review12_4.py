"""Build Prototype 12.4 comparison sheets for visual review."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SAVED = Path(__file__).resolve().parents[3] / "Saved" / "IslandStyle" / "Prototype12_4"
OUT = SAVED / "comparisons"
OUT.mkdir(exist_ok=True)
font = ImageFont.truetype("arial.ttf", 24)
VIEWS = [v["name"] for v in json.loads((SAVED / "views.json").read_text())]
CAP = SAVED / "captures" / "capture"
LOOKS = [
    "Control", "GraphControl", "A_Scale135", "A_Scale065", "A_EqualScale",
    "B_Rot15", "B_Rot30", "B_Rot45", "C_Distort", "D_Near10", "D_Near12", "D_Near16",
]
GROUPS = {
    "control": ["Control", "GraphControl"],
    "scale": ["Control", "A_Scale135", "A_Scale065", "A_EqualScale"],
    "rotate": ["Control", "B_Rot15", "B_Rot30", "B_Rot45"],
    "distort": ["Control", "C_Distort"],
    "strength": ["Control", "D_Near10", "D_Near12", "D_Near16"],
}


def tile(path, label, w=800):
    im = Image.open(path).convert("RGB").resize((w, w * 9 // 16), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, min(im.width, int(d.textlength(label, font=font) + 16)), 34), fill=(0, 0, 0))
    d.text((8, 4), label, fill="white", font=font)
    return im


def sheet(tiles, cols, path):
    if not tiles:
        return
    w, h = tiles[0].size
    im = Image.new("RGB", (w * cols, h * ((len(tiles) + cols - 1) // cols)), (20, 20, 20))
    for i, t in enumerate(tiles):
        im.paste(t, ((i % cols) * w, (i // cols) * h))
    im.save(path, quality=88)


def row(names, view, folder=CAP, suffix=""):
    tiles = []
    for name in names:
        p = folder / f"{name}_{view}{suffix}.png"
        if p.exists():
            tiles.append(tile(p, f"{name} - {view}{suffix}"))
    return tiles


for view in VIEWS:
    for group, names in GROUPS.items():
        sheet(row(names, view), 2, OUT / f"{group}_{view}.jpg")
    sheet(row(LOOKS, view), 3, OUT / f"all_{view}.jpg")

aa = SAVED / "captures" / "aa"
for view in ("01_SailingReef", "08_CloseWater", "07_Overhead"):
    sheet(row(["TSR", "TAA", "FXAA", "Off"], view, aa), 2, OUT / f"aa_{view}.jpg")

light = SAVED / "captures" / "lighting"
for view in ("01_SailingReef", "08_CloseWater"):
    sheet(row(["Default", "ReflectOff", "ShadowOff"], view, light), 3, OUT / f"lighting_{view}.jpg")

motion = SAVED / "captures" / "motion"
for look in ("Control", "A_Scale135", "B_Rot30", "C_Distort", "D_Near10"):
    for view in ("01_SailingReef", "08_CloseWater"):
        tiles = []
        for i in range(6):
            p = motion / f"{look}_{view}_f{i:02d}.png"
            if p.exists():
                tiles.append(tile(p, f"{look} {view} f{i:02d}", 640))
        sheet(tiles, 3, OUT / f"motion_{look}_{view}.jpg")

print("wrote", OUT)

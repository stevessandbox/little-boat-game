"""Compare project-default native stills with the earlier VisualClarity captures."""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3] / "Saved" / "IslandStyle" / "VisualClarity"
OLD = ROOT / "captures" / "stills"
NEW = ROOT / "Native100" / "captures" / "stills"
OUT = ROOT / "Native100" / "comparisons"
OUT.mkdir(parents=True, exist_ok=True)
font = ImageFont.truetype("arial.ttf", 22)
VIEWS = [
    "Life_05_CloseCrab",
    "Life_01_BeachApproach",
    "Life_03_RockyShore",
    "Life_07_SailingBeach",
    "Look_08_SailingReef",
    "Look_10_GrassSand",
    "Life_04_UnderCoral",
    "Silhouette",
]
STATIC = [
    "Life_05_CloseCrab",
    "Life_01_BeachApproach",
    "Life_03_RockyShore",
    "Life_07_SailingBeach",
    "Look_10_GrassSand",
    "Silhouette",
]
CROPS = {
    "Life_05_CloseCrab": (520, 280, 1080, 700),
    "Life_01_BeachApproach": (420, 80, 1180, 420),
    "Look_10_GrassSand": (200, 200, 900, 620),
}


def laplacian_var(path, box=None):
    im = Image.open(path).convert("L")
    if box:
        im = im.crop(box)
    arr = np.asarray(im, dtype=np.float32)
    acc = arr[:-2, 1:-1] + arr[2:, 1:-1] + arr[1:-1, :-2] + arr[1:-1, 2:] - 4 * arr[1:-1, 1:-1]
    return float(acc.var())


def mad(a, b):
    aa = np.asarray(Image.open(a).convert("RGB"), dtype=np.float32)
    bb = np.asarray(Image.open(b).convert("RGB"), dtype=np.float32)
    return float(np.mean(np.abs(aa - bb)))


def tile(path, label, w=640):
    im = Image.open(path).convert("RGB").resize((w, w * 9 // 16), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, min(im.width, int(d.textlength(label, font=font) + 16)), 32), fill=(0, 0, 0))
    d.text((8, 4), label, fill="white", font=font)
    return im


def main():
    report = {}
    for view in VIEWS:
        project = NEW / f"Project_{view}.png"
        current = OLD / f"Current_{view}.png"
        native = OLD / f"Native100_{view}.png"
        row = dict(
            vs_current=round(mad(project, current), 3) if current.exists() else None,
            vs_native100=round(mad(project, native), 3) if native.exists() else None,
            laplacian=round(laplacian_var(project), 2),
        )
        if view in CROPS:
            row["crop_laplacian"] = round(laplacian_var(project, CROPS[view]), 2)
        report[view] = row
        tiles = []
        if current.exists():
            tiles.append(tile(current, "Previous Current"))
        tiles.append(tile(project, "Project default"))
        if native.exists():
            tiles.append(tile(native, "Previous Native100"))
        w, h = tiles[0].size
        sheet = Image.new("RGB", (w * len(tiles), h), (18, 18, 18))
        for i, t in enumerate(tiles):
            sheet.paste(t, (i * w, 0))
        sheet.save(OUT / f"{view}.jpg", quality=90)
    (ROOT / "Native100" / "compare.json").write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()

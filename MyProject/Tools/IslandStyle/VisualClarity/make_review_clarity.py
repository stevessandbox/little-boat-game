"""Build clarity comparison sheets and simple sharpness scores."""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

SAVED = Path(__file__).resolve().parents[3] / "Saved" / "IslandStyle" / "VisualClarity"
OUT = SAVED / "comparisons"
OUT.mkdir(exist_ok=True)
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
VARIANTS = ["Current", "Native100", "TAA100", "Aniso16", "Sharpen035"]
STILLS = SAVED / "captures" / "stills"
CROPS = {
    "Life_05_CloseCrab": (520, 280, 1080, 700),
    "Life_01_BeachApproach": (420, 80, 1180, 420),
    "Life_03_RockyShore": (40, 40, 700, 420),
    "Life_07_SailingBeach": (480, 40, 1200, 280),
    "Look_08_SailingReef": (80, 420, 760, 820),
    "Look_10_GrassSand": (200, 200, 900, 620),
    "Life_04_UnderCoral": (300, 200, 1100, 700),
    "Silhouette": (200, 180, 1400, 520),
}


def tile(path, label, w=640):
    im = Image.open(path).convert("RGB").resize((w, w * 9 // 16), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, min(im.width, int(d.textlength(label, font=font) + 16)), 32), fill=(0, 0, 0))
    d.text((8, 4), label, fill="white", font=font)
    return im


def sheet(tiles, cols, path):
    w, h = tiles[0].size
    im = Image.new("RGB", (w * cols, h * ((len(tiles) + cols - 1) // cols)), (18, 18, 18))
    for i, t in enumerate(tiles):
        im.paste(t, ((i % cols) * w, (i // cols) * h))
    im.save(path, quality=90)


def laplacian_var(path, box=None):
    im = Image.open(path).convert("L")
    if box:
        im = im.crop(box)
    arr = np.asarray(im, dtype=np.float32)
    k = np.array([[0, 1, 0], [1, -4, 1], [0, 1, 0]], dtype=np.float32)
    # Valid convolution via slicing.
    acc = (
        arr[:-2, 1:-1] + arr[2:, 1:-1] + arr[1:-1, :-2] + arr[1:-1, 2:] - 4 * arr[1:-1, 1:-1]
    )
    return float(acc.var())


def main():
    scores = {}
    for view in VIEWS:
        tiles = []
        crop_tiles = []
        scores[view] = {}
        box = CROPS[view]
        for variant in VARIANTS:
            path = STILLS / f"{variant}_{view}.png"
            if not path.exists():
                continue
            tiles.append(tile(path, variant))
            crop = Image.open(path).convert("RGB").crop(box)
            crop_path = OUT / f"_crop_{variant}_{view}.png"
            crop.save(crop_path)
            crop_tiles.append(tile(crop_path, variant + " crop", w=560))
            scores[view][variant] = dict(
                full=round(laplacian_var(path), 2),
                crop=round(laplacian_var(path, box), 2),
            )
        if tiles:
            sheet(tiles, 5, OUT / f"{view}.jpg")
        if crop_tiles:
            sheet(crop_tiles, 5, OUT / f"{view}_crops.jpg")
    motion = SAVED / "captures" / "motion"
    for variant in ("Current", "Native100", "TAA100"):
        for view in ("Life_05_CloseCrab", "Life_01_BeachApproach", "Look_08_SailingReef"):
            tiles = []
            for frame in range(3):
                path = motion / f"{variant}_{view}_f{frame}.png"
                if path.exists():
                    tiles.append(tile(path, f"{variant} f{frame}"))
            if tiles:
                sheet(tiles, 3, OUT / f"motion_{variant}_{view}.jpg")
    (SAVED / "sharpness.json").write_text(json.dumps(scores, indent=1))
    print("wrote", OUT)


if __name__ == "__main__":
    main()

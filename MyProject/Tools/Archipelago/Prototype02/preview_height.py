"""Offline height preview for Prototype 02. Does not launch Unreal."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from height_archipelago_02 import (
    LANDSCAPE_HALF_CM,
    LANDSCAPE_RES,
    LANDSCAPE_SCALE,
    height_cm,
)

OUT = Path(r"D:\GitHubRepos\little-boat-game\MyProject\Saved\Archipelago\Prototype02")
OUT.mkdir(parents=True, exist_ok=True)

POINTS = (
    ("main_peak_w", -46.0, 18.0),
    ("main_peak_e", -6.0, 26.0),
    ("harbour", 20.0, -22.0),
    ("dock", 22.0, -32.0),
    ("tower", -12.0, 36.0),
    ("stack", 46.0, 48.0),
    ("boat", 12.0, -62.0),
    ("player", 10.0, -66.0),
    ("grove_w", -50.0, 14.0),
    ("grove_e", -18.0, 20.0),
    ("clearing", -30.0, 4.0),
    ("isle_a", 118.0, 74.0),
    ("isle_b", 92.0, -102.0),
    ("passage", 40.0, -28.0),
    ("shelf", 10.0, -40.0),
    ("deep", -20.0, -310.0),
)


def main():
    land = shelf = deep = 0
    min_h = 1e9
    max_h = -1e9
    step = 8
    rows = []
    for j in range(0, LANDSCAPE_RES, step):
        y_m = -LANDSCAPE_HALF_CM / 100.0 + j * LANDSCAPE_SCALE / 100.0
        chars = []
        for i in range(0, LANDSCAPE_RES, step):
            x_m = -LANDSCAPE_HALF_CM / 100.0 + i * LANDSCAPE_SCALE / 100.0
            height = height_cm(x_m, y_m)
            min_h = min(min_h, height)
            max_h = max(max_h, height)
            if height > 800.0:
                chars.append("#")
                land += 1
            elif height > 180.0:
                chars.append("+")
                land += 1
            elif height > 0.0:
                chars.append(".")
                land += 1
            elif height > -500.0:
                chars.append("~")
                shelf += 1
            else:
                chars.append(" ")
                deep += 1
        rows.append("".join(chars))
    # Crop to the archipelago neighbourhood for a readable mask.
    cropped = []
    for row in rows:
        cropped.append(row[28:98])
    mask = "\n".join(cropped[18:78])
    lines = [
        "res={0} step={1}".format(LANDSCAPE_RES, step),
        "min_cm={0:.1f} max_cm={1:.1f}".format(min_h, max_h),
        "land={0} shelf={1} deep={2}".format(land, shelf, deep),
        "",
        mask,
        "",
    ]
    for name, x, y in POINTS:
        lines.append("{0} ({1:.1f},{2:.1f}) z={3:.2f}m".format(name, x, y, height_cm(x, y) / 100.0))
    text = "\n".join(lines) + "\n"
    (OUT / "height_preview.txt").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()

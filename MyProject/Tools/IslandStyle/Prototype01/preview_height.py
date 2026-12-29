"""Offline height preview for Island Style Prototype 01."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from height_island_style_01 import LANDSCAPE_HALF_CM, LANDSCAPE_RES, LANDSCAPE_SCALE, height_cm

OUT = Path(r"D:\GitHubRepos\little-boat-game\MyProject\Saved\IslandStyle\Prototype01")
OUT.mkdir(parents=True, exist_ok=True)

POINTS = (
    ("ridge", -16.0, 10.0),
    ("peak_e", 18.0, 16.0),
    ("clearing", 6.0, -10.0),
    ("north_cliff", 0.0, 58.0),
    ("south_cove", 4.0, -58.0),
    ("west", -70.0, 4.0),
    ("east", 72.0, -6.0),
    ("boat", 8.0, -78.0),
    ("water", 0.0, -90.0),
)


def main():
    land = water = 0
    min_h = 1e9
    max_h = -1e9
    step = 4
    rows = []
    for j in range(0, LANDSCAPE_RES, step):
        y_m = -LANDSCAPE_HALF_CM / 100.0 + j * LANDSCAPE_SCALE / 100.0
        chars = []
        for i in range(0, LANDSCAPE_RES, step):
            x_m = -LANDSCAPE_HALF_CM / 100.0 + i * LANDSCAPE_SCALE / 100.0
            height = height_cm(x_m, y_m)
            min_h = min(min_h, height)
            max_h = max(max_h, height)
            if height > 900.0:
                chars.append("#")
                land += 1
            elif height > 180.0:
                chars.append("+")
                land += 1
            elif height > 0.0:
                chars.append(".")
                land += 1
            elif height > -400.0:
                chars.append("~")
                water += 1
            else:
                chars.append(" ")
                water += 1
        rows.append("".join(chars))
    cropped = [row[28:98] for row in rows[28:98]]
    lines = [
        "res={0} min_cm={1:.1f} max_cm={2:.1f} land={3} water={4}".format(
            LANDSCAPE_RES, min_h, max_h, land, water),
        "",
        "\n".join(cropped),
        "",
    ]
    for name, x, y in POINTS:
        lines.append("{0} ({1:.1f},{2:.1f}) z={3:.2f}m".format(name, x, y, height_cm(x, y) / 100.0))
    text = "\n".join(lines) + "\n"
    (OUT / "height_preview.txt").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()

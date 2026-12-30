"""Offline height preview for Sheltered Isle Prototype 02."""
from math import atan2, cos, pi, sin
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from height_sheltered_isle import (
    LANDSCAPE_HALF_CM,
    LANDSCAPE_RES,
    LANDSCAPE_SCALE,
    TIDE_POOLS,
    beach_weight,
    height_cm,
    shore_point,
)

OUT = Path(r"D:\GitHubRepos\little-boat-game\MyProject\Saved\IslandStyle\Prototype02")
OUT.mkdir(parents=True, exist_ok=True)

POINTS = (
    ("interior", 0.0, 8.0),
    ("ridge", -20.0, 16.0),
    ("peak_e", 24.0, 20.0),
    ("clearing", 10.0, 6.0),
    ("beach_mid", 0.0, -78.0),
    ("beach_water", 0.0, -108.0),
    ("north_rim", 8.0, 96.0),
    ("west_rim", -108.0, 8.0),
    ("east_rim", 112.0, 6.0),
    ("boat", 4.0, -118.0),
    ("deep", 0.0, -170.0),
)


def main():
    land = water = 0
    min_h = 1e9
    max_h = -1e9
    step = 5
    rows = []
    for j in range(0, LANDSCAPE_RES, step):
        y_m = -LANDSCAPE_HALF_CM / 100.0 + j * LANDSCAPE_SCALE / 100.0
        chars = []
        for i in range(0, LANDSCAPE_RES, step):
            x_m = -LANDSCAPE_HALF_CM / 100.0 + i * LANDSCAPE_SCALE / 100.0
            height = height_cm(x_m, y_m)
            min_h = min(min_h, height)
            max_h = max(max_h, height)
            angle = atan2(y_m - 2.0, x_m)
            if height > 1400.0:
                chars.append("#")
                land += 1
            elif height > 280.0:
                chars.append("+")
                land += 1
            elif height > 0.0:
                chars.append("s" if beach_weight(angle) > 0.35 else ".")
                land += 1
            elif height > -120.0:
                chars.append("p" if any(
                    ((x_m - p["cx"]) / p["rx"]) ** 2 + ((y_m - p["cy"]) / p["ry"]) ** 2 < 1.0
                    for p in TIDE_POOLS
                ) else "~")
                water += 1
            else:
                chars.append(" ")
                water += 1
        rows.append("".join(chars))
    cropped = [row[36:92] for row in rows[36:92]]
    lines = [
        "res={0} min_cm={1:.1f} max_cm={2:.1f} land={3} water={4}".format(
            LANDSCAPE_RES, min_h, max_h, land, water),
        "",
        "\n".join(cropped),
        "",
    ]
    for name, x, y in POINTS:
        lines.append("{0} ({1:.1f},{2:.1f}) z={3:.2f}m".format(name, x, y, height_cm(x, y) / 100.0))
    for pool in TIDE_POOLS:
        lines.append("pool ({0:.1f},{1:.1f}) z={2:.2f}m".format(
            pool["cx"], pool["cy"], height_cm(pool["cx"], pool["cy"]) / 100.0))
    lines.append("")
    for i in range(16):
        angle = -pi + i * (2.0 * pi / 16.0)
        x, y, radius = shore_point(angle)
        lines.append("shore a={0:.2f} ({1:.1f},{2:.1f}) r={3:.1f} z={4:.2f}m beach={5:.2f}".format(
            angle, x, y, radius, height_cm(x, y) / 100.0, beach_weight(angle)))
    text = "\n".join(lines) + "\n"
    (OUT / "height_preview.txt").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()

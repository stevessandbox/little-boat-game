"""Measure NW05 horizon bands and near-field diffs. Does not open Unreal."""
from pathlib import Path

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[2] / "Saved" / "NativeWaterLab_NW05"
OUT = ROOT / "analysis"
OUT.mkdir(parents=True, exist_ok=True)
VIEWS = (
    "HorizonClose",
    "HorizonDown",
    "HorizonFlat",
    "HorizonElevated",
    "NearField",
    "HorizonReview",
    "Low",
    "Crest",
)
EXPERIMENTS = (
    "baseline",
    "far_extent_0",
    "far_mat_ocean",
    "far_mat_ocean_lod",
    "lod_scale_2",
    "tess_8",
    "tile_1200",
    "zone_102400",
    "zone_204800",
    "zone_409600",
    "zone_409600_lod2",
    "zone_409600_tess8",
    "zone_409600_far0",
    "zone_102400_rt2048",
    "zone_204800_rt4096",
    "zone_409600_rt4096",
    "zone_409600_rt8192",
    "local_tess",
    "local_tess_zone_409600",
    "zone_819200_rt8192",
    "zone_819200_rt16384",
    "saved",
)


def load(path):
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.int16)


def luma(img):
    return 0.2126 * img[:, :, 0] + 0.7152 * img[:, :, 1] + 0.0722 * img[:, :, 2]


def horizon_row(img):
    y = luma(img)
    # Sky is brighter and smoother than water. Pick the strongest downward luma drop.
    row_mean = y.mean(axis=1)
    drop = row_mean[:-1] - row_mean[1:]
    search = drop[80:520]
    return int(np.argmax(search) + 80)


def band_stats(img, row):
    y = luma(img)
    top = max(0, row - 2)
    bot = min(y.shape[0], row + 10)
    band = y[top:bot]
    water = y[min(y.shape[0] - 1, row + 24) : min(y.shape[0], row + 80)]
    return {
        "horizon_row": row,
        "band_mean": float(band.mean()),
        "band_min": float(band.min()),
        "band_p05": float(np.percentile(band, 5)),
        "water_mean": float(water.mean()) if water.size else 0.0,
        "band_vs_water": float(water.mean() - band.mean()) if water.size else 0.0,
        "band_row_std": float(band.mean(axis=1).std()),
    }


def diff_stats(a, b):
    d = np.abs(a.astype(np.int16) - b.astype(np.int16))
    return {
        "mean": float(d.mean()),
        "p95": float(np.percentile(d, 95)),
        "max": int(d.max()),
        "changed_pct": float((d.max(axis=2) > 8).mean() * 100.0),
    }


def crop_horizon(img, row, path):
    top = max(0, row - 40)
    bot = min(img.shape[0], row + 80)
    Image.fromarray(img[top:bot].astype(np.uint8)).save(path)


def main():
    lines = []
    baseline = {}
    for view in VIEWS:
        path = ROOT / "baseline" / "lit" / f"{view}_t0.00.png"
        if path.exists():
            baseline[view] = load(path)

    lines.append("experiment,view,horizon_row,band_mean,band_min,band_p05,water_mean,band_vs_water,band_row_std,near_mean,near_p95,near_changed_pct")
    for experiment in EXPERIMENTS:
        folder = ROOT / experiment / "lit"
        if not folder.exists():
            continue
        for view in VIEWS:
            path = folder / f"{view}_t0.00.png"
            if not path.exists():
                continue
            img = load(path)
            row = horizon_row(img) if view != "NearField" else 0
            stats = band_stats(img, row) if view != "NearField" else {
                "horizon_row": 0,
                "band_mean": 0,
                "band_min": 0,
                "band_p05": 0,
                "water_mean": 0,
                "band_vs_water": 0,
                "band_row_std": 0,
            }
            near = {"mean": 0.0, "p95": 0.0, "changed_pct": 0.0}
            if view in baseline and experiment != "baseline":
                near = diff_stats(baseline[view], img)
            if view in ("HorizonFlat", "HorizonElevated", "HorizonClose"):
                crop_horizon(img, stats["horizon_row"], OUT / f"{experiment}_{view}_horizon.png")
            lines.append(
                f"{experiment},{view},{stats['horizon_row']},{stats['band_mean']:.2f},{stats['band_min']:.2f},"
                f"{stats['band_p05']:.2f},{stats['water_mean']:.2f},{stats['band_vs_water']:.2f},{stats['band_row_std']:.2f},"
                f"{near['mean']:.3f},{near['p95']:.1f},{near['changed_pct']:.2f}"
            )

    report = OUT / "metrics.csv"
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(report)
    print("\n".join(lines))


if __name__ == "__main__":
    main()

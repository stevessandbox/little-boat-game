"""Summarize the v08.7 Play CSV."""
import csv
import statistics
from pathlib import Path

csv.field_size_limit(16 * 1024 * 1024)
path = Path(r"D:\GitHubRepos\little-boat-game\MyProject\Saved\WaterLab_v087NativeWaterReview\play\UserDir\Saved\Profiling\CSV\Profile(20261226_133610).csv")
rows = list(csv.DictReader(path.open(encoding="utf-8")))
print("frames", len(rows))
print("columns", ",".join(rows[0].keys()) if rows else "none")
skip = rows[60:] if len(rows) > 60 else rows
print("used", len(skip))
cols = (
    "FrameTime",
    "GameThreadTime",
    "GPUTime",
    "RenderThreadTime",
    "PhysicalUsedMB",
    "GPUMem/LocalUsedMB",
    "GPU/SingleLayerWater",
    "GPU/SingleLayerWaterDepthPrepass",
    "RHI/DrawCalls",
    "DrawCalls",
)
for col in cols:
    values = []
    for row in skip:
        try:
            values.append(float(row[col]))
        except (TypeError, ValueError, KeyError):
            pass
    if not values:
        print(col, "missing")
        continue
    values_sorted = sorted(values)
    p95 = values_sorted[min(len(values_sorted) - 1, int(round(0.95 * (len(values_sorted) - 1))))]
    print(
        col,
        "median", round(statistics.median(values), 4),
        "p95", round(p95, 4),
        "max", round(max(values), 4),
        "n", len(values),
    )

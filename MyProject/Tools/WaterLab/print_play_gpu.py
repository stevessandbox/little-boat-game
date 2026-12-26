import csv
import statistics
from pathlib import Path

csv.field_size_limit(16 * 1024 * 1024)
files = {
    "A": Path(r"D:\GitHubRepos\little-boat-game\MyProject\Saved\WaterLab_v083ShallowWaves\play_a\UserDir\Saved\Profiling\CSV\Profile(20261226_085202).csv"),
    "D": Path(r"D:\GitHubRepos\little-boat-game\MyProject\Saved\WaterLab_v083ShallowWaves\play_d\UserDir\Saved\Profiling\CSV\Profile(20261226_085223).csv"),
}
cols = (
    "GPU/SingleLayerWater",
    "GPU/SingleLayerWaterDepthPrepass",
    "Exclusive/RenderThread/Water",
    "GPUMem/LocalUsedMB",
    "Ticks/LagoonSurface",
    "PhysicalUsedMB",
)
for name, path in files.items():
    rows = list(csv.DictReader(path.open(encoding="utf-8")))[60:]
    print("==", name)
    for col in cols:
        values = []
        for row in rows:
            try:
                values.append(float(row[col]))
            except (TypeError, ValueError, KeyError):
                pass
        if values:
            print(col, "median", round(statistics.median(values), 4), "n", len(values))
        else:
            print(col, "missing")

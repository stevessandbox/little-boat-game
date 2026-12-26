"""Summarise the v08.4 Play CSV. Skip the first 60 frames."""
from pathlib import Path
import csv
import json
import statistics
import sys

sys.path.insert(0, str(Path(__file__).parent))
from summarize_shallow_csv import latest, percentile, summarise

csv.field_size_limit(16 * 1024 * 1024)
ROOT = Path(__file__).resolve().parents[2] / "Saved" / "WaterLab_v084TerrainBoundary"


def extra(path):
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))[60:]
    def median(name):
        values = []
        for row in rows:
            try:
                values.append(float(row[name]))
            except (TypeError, ValueError, KeyError):
                pass
        return statistics.median(values) if values else None
    return {
        "gpu_local_used_median": median("GPUMem/LocalUsedMB"),
        "slw_gpu_median": median("GPU/SingleLayerWater"),
        "slw_depth_prepass_median": median("GPU/SingleLayerWaterDepthPrepass"),
        "memory_free_median": median("MemoryFreeMB"),
    }


def main():
    path = latest(ROOT / "play")
    payload = summarise(path) if path else {"error": "missing csv"}
    if path:
        payload.update(extra(path))
    out = ROOT / "play_summary.json"
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(out)
    print(json.dumps({k: payload[k] for k in payload if k != "columns"}, indent=2))


if __name__ == "__main__":
    sys.exit(main())

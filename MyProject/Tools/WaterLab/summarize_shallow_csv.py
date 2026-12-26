"""Summarise v08.3 Play CSV files. Skip the first 60 frames."""
from pathlib import Path
import csv
import json
import statistics
import sys

csv.field_size_limit(16 * 1024 * 1024)

ROOT = Path(__file__).resolve().parents[2] / "Saved" / "WaterLab_v083ShallowWaves"


def percentile(values, p):
    ordered = sorted(values)
    if not ordered:
        return None
    index = min(len(ordered) - 1, max(0, int(round((p / 100.0) * (len(ordered) - 1)))))
    return ordered[index]


def summarise(path):
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    rows = rows[60:]
    def col(*names):
        for name in names:
            if rows and name in rows[0]:
                values = []
                for row in rows:
                    try:
                        values.append(float(row[name]))
                    except (TypeError, ValueError):
                        pass
                return values
        return []
    frame = col("FrameTime", "Frame")
    game = col("GameThreadTime", "GameThread")
    gpu = col("GPUTime", "GPU")
    mem = col("PhysicalUsedMB", "MemoryFreeMB")
    return {
        "csv": str(path),
        "frames": len(rows),
        "frame_median": statistics.median(frame) if frame else None,
        "frame_p95": percentile(frame, 95),
        "game_median": statistics.median(game) if game else None,
        "game_max": max(game) if game else None,
        "gpu_median": statistics.median(gpu) if gpu else None,
        "gpu_p95": percentile(gpu, 95),
        "memory_median": statistics.median(mem) if mem else None,
        "columns": list(rows[0].keys())[:40] if rows else [],
    }


def latest(folder):
    files = sorted(folder.rglob("Profile*.csv"), key=lambda p: p.stat().st_mtime, reverse=True)
    return files[0] if files else None


def main():
    payload = {}
    for name in ("play_a", "play_d"):
        path = latest(ROOT / name)
        payload[name] = summarise(path) if path else {"error": "missing csv"}
    out = ROOT / "play_summary.json"
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(out)
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    sys.exit(main())

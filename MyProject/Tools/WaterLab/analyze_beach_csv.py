"""Summarise WaterLab v0.8 Play and Bench CSV captures."""
from pathlib import Path
import csv
import statistics
import sys

csv.field_size_limit(16 * 1024 * 1024)

ROOT = Path(__file__).resolve().parents[2] / "Saved" / "WaterLab_v08Beach_review"
RUNS = (
    ("play_sheet", 60),
    ("play_hide", 60),
    ("bench_sheet", 60),
    ("bench_hide", 60),
)


def find_csv(folder):
    matches = sorted(folder.rglob("*.csv"))
    return matches[0] if matches else None


def column(rows, names):
    header = rows[0]
    for name in names:
        if name in header:
            return header.index(name)
    lower = {item.lower(): i for i, item in enumerate(header)}
    for name in names:
        if name.lower() in lower:
            return lower[name.lower()]
    return None


def values(rows, index, skip):
    out = []
    for row in rows[1 + skip:]:
        if index >= len(row):
            continue
        try:
            out.append(float(row[index]))
        except ValueError:
            continue
    return out


def percentile(samples, pct):
    if not samples:
        return float("nan")
    ordered = sorted(samples)
    rank = (len(ordered) - 1) * pct / 100.0
    low = int(rank)
    high = min(low + 1, len(ordered) - 1)
    frac = rank - low
    return ordered[low] * (1.0 - frac) + ordered[high] * frac


def summarise(path, skip):
    with path.open(newline="", encoding="utf-8", errors="replace") as handle:
        rows = list(csv.reader(handle))
    frame_i = column(rows, ("FrameTime", "Frame"))
    game_i = column(rows, ("GameThreadTime", "GameThread"))
    gpu_i = column(rows, ("GPUTime", "GPU"))
    frame = values(rows, frame_i, skip) if frame_i is not None else []
    game = values(rows, game_i, skip) if game_i is not None else []
    gpu = values(rows, gpu_i, skip) if gpu_i is not None else []
    return {
        "path": str(path),
        "frames": len(frame),
        "frame_median": statistics.median(frame) if frame else float("nan"),
        "frame_p95": percentile(frame, 95),
        "game_median": statistics.median(game) if game else float("nan"),
        "game_max": max(game) if game else float("nan"),
        "gpu_median": statistics.median(gpu) if gpu else float("nan"),
        "gpu_p95": percentile(gpu, 95),
        "header": rows[0][:12] if rows else [],
    }


def main():
    for name, skip in RUNS:
        folder = ROOT / name
        path = find_csv(folder)
        if path is None:
            print(f"{name}: missing CSV under {folder}")
            continue
        stats = summarise(path, skip)
        print(f"{name}: {stats['path']}")
        print(f"  frames={stats['frames']} skip={skip}")
        print(f"  Frame median/p95 {stats['frame_median']:.3f} / {stats['frame_p95']:.3f} ms")
        print(f"  GameThread median/max {stats['game_median']:.3f} / {stats['game_max']:.3f} ms")
        print(f"  GPU median/p95 {stats['gpu_median']:.3f} / {stats['gpu_p95']:.3f} ms")
        if stats["frames"] == 0:
            print(f"  header={stats['header']}")


if __name__ == "__main__":
    sys.exit(main())

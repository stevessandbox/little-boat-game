"""Summarise NW05 CSV benches. Measurements only."""
from pathlib import Path
import csv
import math
import sys

csv.field_size_limit(16 * 1024 * 1024)


def percentile(values, pct):
    if not values:
        return float("nan")
    ordered = sorted(values)
    index = (len(ordered) - 1) * pct / 100.0
    lo = int(math.floor(index))
    hi = int(math.ceil(index))
    if lo == hi:
        return ordered[lo]
    weight = index - lo
    return ordered[lo] * (1.0 - weight) + ordered[hi] * weight


def stats(values):
    return {
        "avg": sum(values) / len(values),
        "min": min(values),
        "p50": percentile(values, 50),
        "p95": percentile(values, 95),
        "max": max(values),
    }


def fmt(values, digits=3):
    s = stats(values)
    return (
        f"avg {s['avg']:.{digits}f}, min {s['min']:.{digits}f}, "
        f"p50 {s['p50']:.{digits}f}, p95 {s['p95']:.{digits}f}, max {s['max']:.{digits}f}"
    )


def load_csv(path):
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.reader(handle))
    header = rows[0]
    data = []
    for row in rows[1:]:
        if not row or row[0].startswith("["):
            continue
        if len(row) < len(header):
            continue
        data.append(row)
    # Drop the last two footer-like rows if they are not numeric frames.
    cleaned = []
    for row in data:
        try:
            float(row[header.index("FrameTime")])
        except Exception:
            continue
        cleaned.append(row)
    return header, cleaned


def column(header, rows, name):
    if name not in header:
        return None
    index = header.index(name)
    values = []
    for row in rows:
        try:
            values.append(float(row[index]))
        except Exception:
            values.append(0.0)
    return values


def latest_csv(folder):
    files = list(Path(folder).rglob("*.csv"))
    if not files:
        raise FileNotFoundError(folder)
    return max(files, key=lambda path: path.stat().st_mtime)


def summarise(label, csv_path, out_path):
    header, rows = load_csv(csv_path)
    if len(rows) < 40:
        raise RuntimeError(f"{csv_path} has too few frames: {len(rows)}")
    stable = rows[30:]
    lines = [
        f"{label}",
        f"Source: {csv_path.name}",
        "Mode: -game, DX12/SM6, 1920x1080, r.ScreenPercentage 100, VSync off, t.MaxFPS 0",
        "Camera: Gameplay / PlayerStart",
        f"CSV frames captured: {len(rows)}",
        "Warmup skipped: first 30 frames",
        f"Stable frames used: {len(stable)}",
        "",
        "All values below are CSV measurements, not estimates.",
        "",
    ]
    frame = column(header, stable, "FrameTime")
    lines.append(f"FrameTime ms: {fmt(frame)}")
    lines.append(f"FPS from average FrameTime: {1000.0 / (sum(frame) / len(frame)):.2f}")
    lines.append(f"FPS from median FrameTime: {1000.0 / percentile(frame, 50):.2f}")
    for name, digits in (
        ("GameThreadTime", 3),
        ("RenderThreadTime", 3),
        ("GPUTime", 3),
        ("RHIThreadTime", 3),
    ):
        values = column(header, stable, name)
        if values:
            lines.append(f"{name} ms: {fmt(values, digits)}")
    lines.append("")
    lines.append("Water-related CSV stats:")
    for name in (
        "Exclusive/RenderThread/Water",
        "Exclusive/AllWorkers/Water",
        "GPU/SingleLayerWater",
        "GPU/SingleLayerWaterDepthPrepass",
        "DrawCall/SingleLayerWater",
        "DrawCall/SingleLayerWaterDepthPrepass",
        "DrawCall/WaterInfoTexture",
    ):
        values = column(header, stable, name)
        if values is None:
            lines.append(f"{name}: not present")
        elif name.startswith("DrawCall/WaterInfoTexture"):
            unique = sorted(set(values))
            lines.append(f"{name}: unique {unique}")
        else:
            lines.append(f"{name}: {fmt(values)}")
    lines.append("")
    lines.append("Memory and texture CSV stats:")
    for name in (
        "PhysicalUsedMB",
        "MemoryFreeMB",
        "Shaders/ShaderMemoryMB",
        "TextureStreaming/StreamingPool",
        "TextureStreaming/NonStreamingMips",
        "RDGCount/Textures",
        "RHI/DrawCalls",
    ):
        values = column(header, stable, name)
        if values:
            lines.append(f"{name}: {fmt(values)}")
        else:
            lines.append(f"{name}: not present")
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(out_path)
    print("\n".join(lines))


def main():
    saved = Path(__file__).resolve().parents[2] / "Saved" / "NativeWaterLab_NW05"
    jobs = (
        ("NW01 baseline bench", saved / "bench_nw01", saved / "bench_nw01" / "bench_summary.txt"),
        ("NW05 selected bench", saved / "bench", saved / "bench" / "bench_summary.txt"),
    )
    if len(sys.argv) > 1:
        csv_path = Path(sys.argv[1])
        out_path = Path(sys.argv[2]) if len(sys.argv) > 2 else csv_path.with_suffix(".summary.txt")
        summarise(csv_path.stem, csv_path, out_path)
        return
    for label, folder, out_path in jobs:
        summarise(label, latest_csv(folder), out_path)


if __name__ == "__main__":
    main()

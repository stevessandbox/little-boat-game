"""Summarise SW01 CSV benches. Measurements only."""
from pathlib import Path
import csv
import math

csv.field_size_limit(16 * 1024 * 1024)


def percentile(values, pct):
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
        "p50": percentile(values, 50),
        "p95": percentile(values, 95),
    }


def fmt(values, digits=3):
    s = stats(values)
    return f"avg {s['avg']:.{digits}f}, p50 {s['p50']:.{digits}f}, p95 {s['p95']:.{digits}f}"


def load_csv(path):
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.reader(handle))
    header = rows[0]
    cleaned = []
    for row in rows[1:]:
        if not row or row[0].startswith("[") or len(row) < len(header):
            continue
        try:
            float(row[header.index("FrameTime")])
        except Exception:
            continue
        cleaned.append(row)
    return header, cleaned[30:]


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


def main():
    folder = Path(__file__).resolve().parents[2] / "Saved" / "StylisedWaterLab_SW01" / "bench"
    csv_path = latest_csv(folder)
    header, rows = load_csv(csv_path)
    lines = [f"csv={csv_path}", f"frames={len(rows)}"]
    for name in (
        "FrameTime", "GameThreadTime", "RenderThreadTime", "GPUTime",
        "RHI/DrawCalls", "DrawCalls", "PhysicalUsedMB", "GPUMem/LocalUsedMB",
        "Exclusive/RenderThread/Water", "GPU/SingleLayerWater",
        "GPU/SingleLayerWaterDepthPrepass", "DrawCall/WaterInfoTexture",
        "RenderTargetPool/PeakUsedMB", "RDGCount/Textures",
    ):
        values = column(header, rows, name)
        if values:
            lines.append(f"{name}: {fmt(values)}")
    out = folder / "bench_summary.txt"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()

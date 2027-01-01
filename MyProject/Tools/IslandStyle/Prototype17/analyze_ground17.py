"""Summarise Prototype 17 ground-follow diagnostic measurements."""
import json
from collections import Counter
from pathlib import Path

SAVED = Path(__file__).resolve().parents[3] / "Saved" / "IslandStyle" / "Prototype17"
SRC = SAVED / "ground_diag.json"
OUT = SAVED / "ground_summary.json"


def stats(values):
    vals = [v for v in values if v is not None]
    if not vals:
        return None
    abs_vals = [abs(v) for v in vals]
    return {
        "n": len(vals),
        "min": round(min(vals), 3),
        "max": round(max(vals), 3),
        "mean": round(sum(vals) / len(vals), 3),
        "max_abs": round(max(abs_vals), 3),
        "mean_abs": round(sum(abs_vals) / len(abs_vals), 3),
    }


def transect_steps(rows):
    steps = []
    plateaus = 1
    last = None
    for row in rows:
        z = row["ground_z"]
        if last is not None and abs(z - last) > 0.05:
            steps.append(round(z - last, 3))
            plateaus += 1
        last = z
    return {
        "samples": len(rows),
        "plateau_changes": len(steps),
        "step_dz": stats(steps),
        "ground_minus_trace": stats(
            [None if r["trace_z"] is None else r["ground_z"] - r["trace_z"] for r in rows]
        ),
    }


def classify_trace_windows(data):
    from collections import defaultdict

    by = defaultdict(list)
    for frame in data.get("frames", []):
        for row in frame.get("animals", []):
            by[row["i"]].append(row)

    def kind_of(seq, idx):
        window = seq[max(0, idx - 12) : idx + 13]
        traces = [r["trace_z"] for r in window if r.get("trace_z") is not None]
        if len(traces) < 8:
            return None
        span = max(traces) - min(traces)
        net = traces[-1] - traces[0]
        mid = traces[len(traces) // 2]
        ends = (traces[0] + traces[-1]) / 2.0
        if span < 1.2:
            return "flat"
        if abs(net) >= 1.5 and span < 8 and abs(net) > 0.6 * span:
            return "gentle_slope"
        if mid > ends + 1.0 and span < 10:
            return "raised"
        first = sum(traces[: len(traces) // 3]) / max(1, len(traces) // 3)
        last = sum(traces[-len(traces) // 3 :]) / max(1, len(traces) // 3)
        if abs(last - first) >= 1.2 and span < 8:
            return "transition"
        if 1.2 <= span <= 12:
            return "uneven"
        return "other"

    out = {}
    buckets = defaultdict(list)
    for seq in by.values():
        for idx, row in enumerate(seq):
            if row.get("speed", 0) <= 5 or "dz" not in row:
                continue
            kind = kind_of(seq, idx)
            if kind:
                buckets[kind].append(row)
    for kind, rows in buckets.items():
        snaps = [r for r in rows if abs(r.get("dz", 0.0)) >= 0.35]
        out[kind] = {
            "n": len(rows),
            "snaps": len(snaps),
            "snaps_on_ground_change": sum(1 for r in snaps if r.get("ground_changed")),
            "dz": stats([r.get("dz") for r in rows]),
            "d_trace": stats([r.get("d_trace") for r in rows]),
            "max_abs_dz": round(max(abs(r.get("dz", 0.0)) for r in rows), 3),
            "max_abs_d_trace": round(max(abs(r.get("d_trace") or 0.0) for r in rows), 3),
        }
    return out


def summarise_controlled(data):
    out = {}
    for kind, block in data.get("regions", {}).items():
        if not block:
            out[kind] = None
            continue
        rows = block.get("frames", [])
        moving = [r for r in rows if r.get("speed", 0) > 5.0 and "dz" in r]
        snaps = [r for r in moving if abs(r.get("dz", 0.0)) >= 0.35]
        out[kind] = {
            "patch": block.get("patch"),
            "samples": len(rows),
            "moving": len(moving),
            "snaps": len(snaps),
            "snaps_on_ground_change": sum(1 for r in snaps if r.get("ground_changed")),
            "dz": stats([r.get("dz") for r in moving]),
            "d_trace": stats([r.get("d_trace") for r in moving]),
            "rig_minus_animal_z": stats([r.get("rig_minus_animal_z") for r in rows]),
            "ground_minus_trace": stats([r.get("ground_minus_trace") for r in rows]),
        }
    return out


def main():
    data = json.loads(SRC.read_text(encoding="utf-8"))
    frames = data.get("frames", [])
    animal_rows = []
    for frame in frames:
        animal_rows.extend(frame.get("animals", []))

    moving = [r for r in animal_rows if r.get("speed", 0) > 5.0 and "dz" in r]
    cell_jumps = [r for r in moving if r.get("cell_changed")]
    same_cell = [r for r in moving if r.get("cell_changed") is False]
    snap_like = [r for r in moving if abs(r.get("dz", 0.0)) >= 0.35]
    snap_on_cell = [r for r in snap_like if r.get("cell_changed")]
    snap_off_cell = [r for r in snap_like if not r.get("cell_changed")]
    staircase = [
        r
        for r in moving
        if abs(r.get("dz", 0.0)) >= 0.35 and abs(r.get("d_trace") or 0.0) < 0.20
    ]

    slow = [r for r in moving if 8.0 <= r.get("speed", 0) <= 28.0]
    normal = [r for r in moving if r.get("speed", 0) >= 40.0]

    summary = {
        "frames": len(frames),
        "animal_samples": len(animal_rows),
        "moving_samples": len(moving),
        "cell_changes": len(cell_jumps),
        "snap_like": len(snap_like),
        "snap_on_cell_change": len(snap_on_cell),
        "snap_without_cell_change": len(snap_off_cell),
        "staircase_snaps": len(staircase),
        "walkable_cells": data.get("walkable_cells"),
        "continuity": data.get("continuity"),
        "map_edges": data.get("map_edges"),
        "boundary_crossings": {
            axis: (data.get("boundaries", {}).get(axis) or {}).get("crossings")
            for axis in ("x", "y")
        },
        "dz_minus_d_trace": stats(
            [
                None
                if r.get("d_trace") is None
                else r.get("dz", 0.0) - r.get("d_trace")
                for r in moving
            ]
        ),
        "dz_moving": stats([r.get("dz") for r in moving]),
        "dz_cell_change": stats([r.get("dz") for r in cell_jumps]),
        "dz_same_cell": stats([r.get("dz") for r in same_cell]),
        "d_trace_cell_change": stats([r.get("d_trace") for r in cell_jumps]),
        "d_trace_same_cell": stats([r.get("d_trace") for r in same_cell]),
        "z_minus_ground": stats([r.get("z_minus_ground") for r in animal_rows]),
        "ground_minus_trace": stats([r.get("ground_minus_trace") for r in animal_rows]),
        "rig_minus_animal_z": stats([r.get("rig_minus_animal_z") for r in animal_rows]),
        "rig_minus_prev_animal_z": stats([r.get("rig_minus_prev_animal_z") for r in animal_rows]),
        "d_rig_z_cell_change": stats([r.get("d_rig_z") for r in cell_jumps]),
        "foot_minus_trace": stats([r.get("foot_minus_trace") for r in animal_rows]),
        "slow_dz": stats([r.get("dz") for r in slow]),
        "normal_dz": stats([r.get("dz") for r in normal]),
        "transect_x": transect_steps(data.get("transects", {}).get("x", [])),
        "transect_y": transect_steps(data.get("transects", {}).get("y", [])),
        "region_seen": data.get("region_seen"),
        "regions": {k: data.get("regions", {}).get(k) for k in ("flat", "gentle_slope", "raised", "transition", "uneven")},
        "largest_snaps": sorted(snap_like, key=lambda r: abs(r.get("dz", 0.0)), reverse=True)[:12],
        "states": dict(Counter(r.get("state") for r in animal_rows)),
    }

    region_stats = {}
    for kind, rows in data.get("region_frames", {}).items():
        moving_r = [r for r in rows if r.get("speed", 0) > 5.0 and "dz" in r]
        region_stats[kind] = {
            "samples": len(rows),
            "moving": len(moving_r),
            "dz": stats([r.get("dz") for r in moving_r]),
            "cell_changes": sum(1 for r in moving_r if r.get("cell_changed")),
            "ground_minus_trace": stats([r.get("ground_minus_trace") for r in rows]),
            "rig_minus_animal_z": stats([r.get("rig_minus_animal_z") for r in rows]),
        }
    summary["region_stats"] = region_stats
    summary["trace_classes"] = classify_trace_windows(data)
    stationary_rows = []
    for frame in data.get("stationary_frames", []):
        stationary_rows.extend(frame.get("animals", []))
    stationary_moving = [r for r in stationary_rows if r.get("speed", 0) > 5.0 and "dz" in r]
    summary["stationary_camera"] = {
        "frames": len(data.get("stationary_frames", [])),
        "moving": len(stationary_moving),
        "dz": stats([r.get("dz") for r in stationary_moving]),
        "d_trace": stats([r.get("d_trace") for r in stationary_moving]),
        "staircase_snaps": sum(
            1
            for r in stationary_moving
            if abs(r.get("dz", 0.0)) >= 0.35 and abs(r.get("d_trace") or 0.0) < 0.20
        ),
        "ground_minus_trace": stats([r.get("ground_minus_trace") for r in stationary_rows]),
        "rig_minus_animal_z": stats([r.get("rig_minus_animal_z") for r in stationary_rows]),
        "foot_minus_trace": stats([r.get("foot_minus_trace") for r in stationary_rows]),
    }
    regions_path = SAVED / "ground_regions.json"
    if regions_path.exists():
        summary["controlled_regions"] = summarise_controlled(json.loads(regions_path.read_text(encoding="utf-8")))
    OUT.write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in summary if k != "largest_snaps"}, indent=1))


if __name__ == "__main__":
    main()

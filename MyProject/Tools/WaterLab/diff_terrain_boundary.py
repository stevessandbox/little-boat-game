"""Pixel diffs of v08.4 stills against the opaque baseline."""
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).parent))
from diff_shallow_waves import diff

ROOT = Path(__file__).resolve().parents[2] / "Saved" / "WaterLab_v084TerrainBoundary"
VIEWS = (
    "BeachClose", "CurveShore", "BeachOverhead", "SteepClose", "RockWaterline",
    "InletClose", "Overhead", "LakeClose", "CloseShore", "SteepContact",
    "GrazingWaterline",
)
TIMES = ("0.00", "1.50", "2.50")
PASSES = ("clipoff", "clip")


def main():
    out = {}
    for experiment in PASSES:
        out[experiment] = {}
        for view in VIEWS:
            out[experiment][view] = {}
            for time in TIMES:
                a = ROOT / "baseline" / f"{view}_t{time}_contact.png"
                b = ROOT / experiment / f"{view}_t{time}_contact.png"
                if a.exists() and b.exists():
                    out[experiment][view][time] = diff(a, b)
    path = ROOT / "pixel_diffs.json"
    path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(path)
    for experiment in PASSES:
        beach = out.get(experiment, {}).get("BeachClose", {}).get("1.50")
        print(experiment, "BeachClose t=1.50", beach)


if __name__ == "__main__":
    main()

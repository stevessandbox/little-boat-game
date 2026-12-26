"""Compare baseline and shoaled Gerstner heights. Does not save maps."""
from math import cos, pi, radians, sin
from pathlib import Path
import json
import sys

import unreal as ue

sys.path.insert(0, str(Path(__file__).parent))
import capture_living_coast as capture
import terrain_lab

MAP = "/Game/WaterLab_v083ShallowWaves/L_WaterLab_v083ShallowWaves"
POINTS = (
    ("offshore", -22.0, -28.0),
    ("beach", -4.0, -28.0),
    ("runup", -2.0, -28.0),
    ("curve", -8.0, -22.0),
    ("inlet", -10.0, 0.15),
    ("inlet_bank", -10.0, 1.85),
    ("lake", 16.2, 0.4),
    ("lake_shore", 16.2, 7.35),
    ("steep", -1.2, 24.8),
    ("cliff", 0.35, 24.8),
    ("rock", -9.8, -26.4),
)
EXPERIMENTS = {
    "A_baseline": (0.0, 0.0),
    "B_vertical": (1.0, 0.0),
    "C_horizontal": (0.0, 1.0),
    "D_combined": (0.85, 0.70),
}


def shoal(x_m, y_m, vertical, horizontal, depth_cm=100.0):
    z = terrain_lab.height(x_m, y_m) * 100.0
    depth = max(-z, 0.0)
    t = max(0.0, min(1.0, depth / max(depth_cm, 1.0)))
    smooth = t * t * (3.0 - 2.0 * t)
    return (1.0 - vertical) + vertical * smooth, (1.0 - horizontal) + horizontal * smooth


def gerstner(x_cm, y_cm, seconds, packed, omega, ratio, vertical, horizontal):
    x_m, y_m = x_cm / 100.0, y_cm / 100.0
    vert, horiz = shoal(x_m, y_m, vertical, horizontal)
    height = dx = dy = 0.0
    for i, wave in enumerate(packed):
        kx, ky, amp, phase = wave
        amp *= vert
        angle = kx * x_cm + ky * y_cm + phase
        s, c = sin(angle), cos(angle)
        height += amp * s
        k = max((kx * kx + ky * ky) ** 0.5, 1e-12)
        b = ratio * horiz * amp / k
        dx += b * kx * c
        dy += b * ky * c
    return height, dx, dy


def inverse_height(x_m, y_m, seconds, packed, omega, ratio, vertical, horizontal):
    target = (x_m * 100.0, y_m * 100.0)
    u = [target[0], target[1]]
    for _ in range(8):
        height, dx, dy = gerstner(u[0], u[1], seconds, packed, omega, ratio, vertical, horizontal)
        rx, ry = u[0] + dx - target[0], u[1] + dy - target[1]
        if rx * rx + ry * ry <= 1e-8:
            return height
        u[0] -= rx
        u[1] -= ry
    height, _, _ = gerstner(u[0], u[1], seconds, packed, omega, ratio, vertical, horizontal)
    return height


def main():
    if not ue.EditorLoadingAndSavingUtils.load_map(MAP):
        raise RuntimeError("Could not load " + MAP)
    actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
    lagoon = next(actor for actor in actors if isinstance(actor, ue.LagoonSurface))
    out = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v083ShallowWaves"
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    native = []
    for name, (vertical, horizontal) in EXPERIMENTS.items():
        lagoon.set_editor_property("vertical_shoal", float(vertical))
        lagoon.set_editor_property("horizontal_shoal", float(horizontal))
        for seconds in (0.0, 1.5, 2.5):
            packed, omega, ratio = capture.pack_waves(seconds, 0.55)
            for label, x, y in POINTS:
                height = inverse_height(x, y, seconds, packed, omega, ratio, vertical, horizontal)
                terrain = terrain_lab.height(x, y) * 100.0
                sample = None
                try:
                    hit = lagoon.sample_water_surface(ue.Vector(x * 100.0, y * 100.0, 0.0))
                    if isinstance(hit, tuple):
                        ok, surf = hit[0], hit[1]
                        sample = float(surf.height_cm) if ok else None
                    elif hit:
                        sample = float(hit.height_cm)
                except Exception as error:
                    sample = "unavailable: " + str(error)
                rows.append({
                    "experiment": name,
                    "t": seconds,
                    "point": label,
                    "x_m": x,
                    "y_m": y,
                    "terrain_cm": terrain,
                    "offline_height_cm": height,
                    "offline_depth_cm": height - terrain,
                    "sample_height_cm": sample,
                    "vertical_factor": shoal(x, y, vertical, horizontal)[0],
                    "horizontal_factor": shoal(x, y, vertical, horizontal)[1],
                })
                native.append(sample)
    path = out / "query_heights.json"
    path.write_text(json.dumps(rows, indent=2), encoding="utf-8")
    ue.log(f"Wrote {path}")
    misses = sum(1 for item in native if not isinstance(item, float))
    ue.log(f"SampleWaterSurface unavailable or failed at {misses} of {len(native)} queries")


if __name__ == "__main__":
    main()

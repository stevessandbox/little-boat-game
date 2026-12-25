"""Dump writable Gerstner wave struct fields."""
from pathlib import Path

import unreal as ue


OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW01" / "wavestruct.txt"
asset = ue.load_object(None, "/Water/Waves/GerstnerWaves_Ocean.GerstnerWaves_Ocean")
waves = asset.get_editor_property("WaterWaves")
first = waves.get_editor_property("gerstner_waves")[0]
lines = [f"dir={dir(first)}"]
for name in (
    "wave_length", "amplitude", "steepness", "direction", "wave_vector",
    "wave_speed", "wka", "q", "phase_offset",
):
    try:
        lines.append(f"{name}={first.get_editor_property(name)}")
    except Exception as exc:
        lines.append(f"{name} failed: {exc}")
OUT.write_text("\n".join(str(line) for line in lines) + "\n", encoding="utf-8")
ue.log("Wrote " + str(OUT))

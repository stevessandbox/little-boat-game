"""Dump stock Gerstner ocean wave generator settings."""
import json
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype12_1"
asset = ue.load_asset("/Water/Waves/GerstnerWaves_Ocean.GerstnerWaves_Ocean")
src = asset.get_editor_property("water_waves")
out = {"asset": asset.get_path_name(), "source": src.get_class().get_name()}
for key in ("max_wave_height",):
    try:
        out[key] = src.get_editor_property(key)
    except Exception as err:
        out[key] = str(err)
gen = None
for key in ("gerstner_wave_generator", "wave_generator"):
    try:
        gen = src.get_editor_property(key)
        out["generator_prop"] = key
        break
    except Exception:
        pass
if gen:
    out["generator"] = gen.get_class().get_name()
    for key in (
        "num_waves", "seed", "randomness", "min_wavelength", "max_wavelength",
        "min_amplitude", "max_amplitude", "wavelength_falloff", "amplitude_falloff",
        "wind_angle_deg", "direction_angular_spread_deg", "small_wave_steepness",
        "large_wave_steepness",
    ):
        try:
            out[key] = gen.get_editor_property(key)
        except Exception:
            pass
try:
    waves = src.get_editor_property("gerstner_waves")
    out["gerstner_count"] = len(waves)
    out["directions"] = []
    for g in waves:
        row = {}
        for key in ("wave_length", "amplitude", "steepness", "direction"):
            try:
                val = g.get_editor_property(key)
                row[key] = [round(val.x, 3), round(val.y, 3)] if hasattr(val, "x") else round(float(val), 3)
            except Exception:
                pass
        out["directions"].append(row)
except Exception as err:
    out["gerstner_error"] = str(err)
(SAVED / "waves_dump.json").write_text(json.dumps(out, indent=1, default=str))
ue.log("UW121 dumped waves " + json.dumps({k: out[k] for k in out if k != "directions"}, default=str))

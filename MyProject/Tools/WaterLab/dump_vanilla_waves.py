"""Dump engine Gerstner wave asset defaults used by the vanilla baseline."""
from pathlib import Path

import unreal as ue

OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v086VanillaWater" / "waves.txt"
FIELDS = (
    "num_waves", "seed", "randomness",
    "min_wavelength", "max_wavelength", "wavelength_falloff",
    "min_amplitude", "max_amplitude", "amplitude_falloff",
    "wind_angle_deg", "direction_angular_spread_deg",
    "small_wave_steepness", "large_wave_steepness", "steepness_falloff",
    "spectrum_type", "octaves", "max_wave_height",
)


def dump_matching(lines, cls):
    lines.append("class " + cls.__name__)
    count = 0
    for obj in ue.ObjectIterator(cls):
        path = obj.get_path_name()
        if "GerstnerWaves_" not in path and "WaterLab_v086VanillaWater" not in path:
            continue
        count += 1
        lines.append("  " + path)
        for name in FIELDS:
            try:
                lines.append(f"    {name}={obj.get_editor_property(name)}")
            except Exception:
                pass
        try:
            generator = obj.get_editor_property("gerstner_wave_generator")
            if generator:
                lines.append("    generator=" + generator.get_path_name())
        except Exception:
            pass
        try:
            waves = obj.get_editor_property("gerstner_waves")
            lines.append("    gerstner_waves_count=" + str(len(waves) if waves is not None else 0))
            if waves:
                first = waves[0]
                lines.append("    first_wave length=%s amp=%s steep=%s" % (
                    first.get_editor_property("wave_length"),
                    first.get_editor_property("amplitude"),
                    first.get_editor_property("steepness"),
                ))
        except Exception:
            pass
    lines.append("  matched=" + str(count))
    lines.append("")


def main():
    ue.load_asset("/Water/Waves/GerstnerWaves_Ocean.GerstnerWaves_Ocean")
    ue.load_asset("/Water/Waves/GerstnerWaves_Lake.GerstnerWaves_Lake")
    if not ue.EditorLoadingAndSavingUtils.load_map("/Game/WaterLab_v086VanillaWater/L_WaterLab_v086VanillaWater"):
        raise RuntimeError("Could not load vanilla map")
    lines = []
    dump_matching(lines, ue.GerstnerWaterWaveGeneratorSimple)
    dump_matching(lines, ue.GerstnerWaterWaves)
    lines.append("loaded classes: " + ",".join(
        name for name in ("GerstnerWaterWaveGeneratorSimple", "GerstnerWaterWaves", "WaterWavesAsset", "WaterWavesAssetReference")
        if hasattr(ue, name)
    ))
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    ue.log("Vanilla waves written")


main()

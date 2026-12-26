"""Probe UE Python names for native water wave assignment. Does not save maps."""
from pathlib import Path

import unreal as ue

OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v088NativeWaterArt" / "waves_api.txt"


def try_prop(obj, name):
    try:
        return obj.get_editor_property(name)
    except Exception as exc:
        return f"<{exc}>"


def main():
    lines = []
    asset = ue.load_asset("/Game/WaterLab_v088NativeWaterArt/GerstnerWaves_Ocean_Art.GerstnerWaves_Ocean_Art")
    lake = ue.load_asset("/Game/WaterLab_v088NativeWaterArt/GerstnerWaves_Lake_Art.GerstnerWaves_Lake_Art")
    ocean_mi = ue.load_asset("/Game/WaterLab_v088NativeWaterArt/MI_Water_Ocean_Art.MI_Water_Ocean_Art")
    for label, item in (("ocean_asset", asset), ("lake_asset", lake)):
        lines.append(label + "=" + str(item))
        if not item:
            continue
        for prop in ("WaterWaves", "water_waves", "Waves Source"):
            value = try_prop(item, prop)
            lines.append(f"  {prop}={value}")
            if value and not str(value).startswith("<"):
                gen = try_prop(value, "gerstner_wave_generator")
                lines.append(f"  generator={gen}")
                if gen and not str(gen).startswith("<"):
                    for field in ("num_waves", "max_amplitude", "min_amplitude", "small_wave_steepness", "large_wave_steepness", "direction_angular_spread_deg", "max_wavelength"):
                        lines.append(f"    {field}={try_prop(gen, field)}")
                lines.append("  max_wave_height=" + str(try_prop(value, "max_wave_height")))
    if ocean_mi:
        lines.append("ocean_mi parent=" + str(try_prop(ocean_mi, "parent")))
        lines.append("ocean_mi albedo=" + str(ue.MaterialEditingLibrary.get_material_instance_vector_parameter_value(ocean_mi, "Water Albedo")))
        lines.append("ocean_mi scattering=" + str(ue.MaterialEditingLibrary.get_material_instance_vector_parameter_value(ocean_mi, "Scattering")))
        lines.append("ocean_mi absorption=" + str(ue.MaterialEditingLibrary.get_material_instance_vector_parameter_value(ocean_mi, "Absorption")))
        lines.append("ocean_mi roughness=" + str(ue.MaterialEditingLibrary.get_material_instance_scalar_parameter_value(ocean_mi, "Water Roughness")))
        lines.append("ocean_mi foam=" + str(ue.MaterialEditingLibrary.get_material_instance_scalar_parameter_value(ocean_mi, "Foam Opacity")))
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    ue.log("Native water art dump written to " + str(OUT))


main()

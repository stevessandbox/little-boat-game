"""Check whether edit_property recomputes native Gerstner waves."""
from pathlib import Path

import unreal as ue


OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW01" / "editprop.txt"
LINES = []
NATIVE = "/Water/Waves/GerstnerWaves_Ocean"
TEST = "/Game/NativeWaterLab/GW_NW01_EditPropProbe"
assets = ue.EditorAssetLibrary


def log(text):
    LINES.append(str(text))
    ue.log(str(text))


def state(tag, waves, generator):
    generated = waves.get_editor_property("gerstner_waves")
    first = generated[0] if generated else None
    log(
        f"{tag} max={waves.get_editor_property('max_wave_height')} "
        f"gen_amp={generator.get_editor_property('max_amplitude')} "
        f"first_amp={first.get_editor_property('amplitude') if first else None} "
        f"first_len={first.get_editor_property('wave_length') if first else None}"
    )


registry = ue.AssetRegistryHelpers.get_asset_registry()
registry.scan_paths_synchronous(["/Water", "/Game/NativeWaterLab"], True)
if assets.does_asset_exist(TEST):
    assets.delete_asset(TEST)
asset = assets.duplicate_asset(NATIVE, TEST)
waves = asset.get_editor_property("WaterWaves")
generator = waves.get_editor_property("gerstner_wave_generator")
state("before", waves, generator)

try:
    with generator.edit_property("max_amplitude"):
        generator.set_editor_property("max_amplitude", 22.0)
    state("generator.edit_property max_amplitude", waves, generator)
except Exception as exc:
    log(f"generator.edit_property failed: {exc}")

try:
    with waves.edit_property("gerstner_wave_generator"):
        generator.set_editor_property("max_wavelength", 1900.0)
    state("waves.edit_property generator", waves, generator)
except Exception as exc:
    log(f"waves.edit_property failed: {exc}")

try:
    with asset.edit_property("WaterWaves"):
        generator.set_editor_property("min_amplitude", 2.0)
    state("asset.edit_property WaterWaves", waves, generator)
except Exception as exc:
    log(f"asset.edit_property failed: {exc}")

OUT.write_text("\n".join(LINES) + "\n", encoding="utf-8")
assets.delete_asset(TEST)

"""Force Gerstner recompute through editor property change notifications."""
from pathlib import Path

import unreal as ue


OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW01" / "notify.txt"
LINES = []
NATIVE = "/Water/Waves/GerstnerWaves_Ocean"
TEST = "/Game/NativeWaterLab/GW_NW01_NotifyProbe"
assets = ue.EditorAssetLibrary


def log(text):
    LINES.append(str(text))
    ue.log(str(text))


def state(tag, waves, generator):
    generated = waves.get_editor_property("gerstner_waves")
    first = generated[0]
    log(
        f"{tag} max={waves.get_editor_property('max_wave_height')} "
        f"first_amp={first.get_editor_property('amplitude')} "
        f"first_len={first.get_editor_property('wave_length')} "
        f"count={len(generated)}"
    )


registry = ue.AssetRegistryHelpers.get_asset_registry()
registry.scan_paths_synchronous(["/Water", "/Game/NativeWaterLab"], True)
if assets.does_asset_exist(TEST):
    assets.delete_asset(TEST)
asset = assets.duplicate_asset(NATIVE, TEST)
waves = asset.get_editor_property("WaterWaves")
generator = waves.get_editor_property("gerstner_wave_generator")
state("before", waves, generator)
generator.set_editor_property("max_amplitude", 22.0)
generator.set_editor_property("max_wavelength", 1900.0)
state("after generator set", waves, generator)

notify = ue.PropertyAccessChangeNotifyMode.ALWAYS
try:
    waves.set_editor_property("gerstner_wave_generator", generator, notify)
    state("waves.set generator ALWAYS", waves, generator)
except Exception as exc:
    log(f"waves.set generator ALWAYS failed: {exc}")

try:
    asset.set_editor_property("WaterWaves", waves, notify)
    state("asset.set WaterWaves ALWAYS", waves, generator)
except Exception as exc:
    log(f"asset.set WaterWaves ALWAYS failed: {exc}")

try:
    generator.set_editor_property("max_amplitude", 18.0, notify)
    state("generator.set max_amplitude ALWAYS", waves, generator)
except Exception as exc:
    log(f"generator.set ALWAYS failed: {exc}")

OUT.write_text("\n".join(LINES) + "\n", encoding="utf-8")
assets.delete_asset(TEST)

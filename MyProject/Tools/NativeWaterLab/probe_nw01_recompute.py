"""Find a Python path that recomputes native Gerstner waves after generator edits."""
from pathlib import Path

import unreal as ue


OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW01" / "recompute.txt"
LINES = []
NATIVE = "/Water/Waves/GerstnerWaves_Ocean"
TEST = "/Game/NativeWaterLab/GW_NW01_RecomputeProbe"
assets = ue.EditorAssetLibrary


def log(text):
    LINES.append(str(text))
    ue.log(str(text))


registry = ue.AssetRegistryHelpers.get_asset_registry()
registry.scan_paths_synchronous(["/Water", "/Game/NativeWaterLab"], True)
if assets.does_asset_exist(TEST):
    assets.delete_asset(TEST)
asset = assets.duplicate_asset(NATIVE, TEST)
waves = asset.get_editor_property("WaterWaves")
generator = waves.get_editor_property("gerstner_wave_generator")
log(f"before max={waves.get_editor_property('max_wave_height')} amp={generator.get_editor_property('max_amplitude')}")
generated = waves.get_editor_property("gerstner_waves")
if generated:
    first = generated[0]
    log(f"before first amp={first.get_editor_property('amplitude')} wavelength={first.get_editor_property('wave_length')}")

generator.set_editor_property("max_amplitude", 22.0)
generator.set_editor_property("max_wavelength", 1900.0)
log(f"after generator edit max={waves.get_editor_property('max_wave_height')}")

for label, action in (
    ("waves.set generator", lambda: waves.set_editor_property("gerstner_wave_generator", generator)),
    ("asset.set WaterWaves", lambda: asset.set_editor_property("WaterWaves", waves)),
    ("waves.modify", lambda: waves.modify()),
    ("asset.modify", lambda: asset.modify()),
):
    try:
        action()
        log(f"{label} max={waves.get_editor_property('max_wave_height')}")
    except Exception as exc:
        log(f"{label} failed: {exc}")

try:
    result = generator.generate_gerstner_waves()
    log(f"generate_gerstner_waves type={type(result)} value={result}")
except Exception as exc:
    log(f"generate_gerstner_waves failed: {exc}")

try:
    result = generator.call_method("GenerateGerstnerWaves")
    log(f"call_method GenerateGerstnerWaves={result}")
except Exception as exc:
    log(f"call_method GenerateGerstnerWaves failed: {exc}")

log("waves methods=" + ",".join(name for name in dir(waves) if "recompute" in name.lower() or "wave" in name.lower() or "edit" in name.lower()))
log("asset methods=" + ",".join(name for name in dir(asset) if "recompute" in name.lower() or "edit" in name.lower() or "post" in name.lower()))
log("generator methods=" + ",".join(name for name in dir(generator) if "generat" in name.lower() or "wave" in name.lower()))

generated = waves.get_editor_property("gerstner_waves")
if generated:
    first = generated[0]
    log(f"after first amp={first.get_editor_property('amplitude')} wavelength={first.get_editor_property('wave_length')}")
log(f"final max={waves.get_editor_property('max_wave_height')}")
OUT.write_text("\n".join(LINES) + "\n", encoding="utf-8")
assets.delete_asset(TEST)

"""Capture native Gerstner parameter tests on the NW01 map."""
from pathlib import Path
import time

import unreal as ue


MAP_PATH = "/Game/NativeWaterLab/L_NW01_Ocean"
NATIVE_WAVES = "/Water/Waves/GerstnerWaves_Ocean"
TEST_WAVES = "/Game/NativeWaterLab/GW_NW01_WaveTest"
OUT_DIR = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW01" / "wave_tests"
OUT_DIR.mkdir(parents=True, exist_ok=True)
REPORT = OUT_DIR / "wave_tests.txt"
LINES = []
assets = ue.EditorAssetLibrary

VARIANTS = (
    ("native", {}),
    ("amplitude", {"min_amplitude": 2.0, "max_amplitude": 40.0}),
    ("wavelength", {"min_wavelength": 250.0, "max_wavelength": 1900.0}),
    ("direction", {"wind_angle_deg": 14.0, "direction_angular_spread_deg": 80.0}),
    ("steepness", {"small_wave_steepness": 0.35, "large_wave_steepness": 0.28}),
)


def log(text):
    LINES.append(str(text))
    ue.log(str(text))


def load(path):
    asset = ue.load_object(None, f"{path}.{path.rsplit('/', 1)[-1]}")
    if asset is None:
        asset = assets.load_asset(path)
    if asset is None:
        raise RuntimeError("Could not load " + path)
    return asset


def assign_waves(ocean, waves_asset):
    cls = ue.load_class(None, "/Script/Water.WaterWavesAssetReference")
    reference = ue.new_object(cls, ocean)
    assigned = False
    for name in ("WaterWavesAsset", "water_waves_asset"):
        try:
            reference.set_editor_property(name, waves_asset)
            assigned = True
            break
        except Exception:
            continue
    if not assigned:
        raise RuntimeError("Could not assign waves")
    ocean.set_water_waves(reference)


if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("Could not load " + MAP_PATH)
ue.AutomationLibrary.finish_loading_before_screenshot()

registry = ue.AssetRegistryHelpers.get_asset_registry()
registry.scan_paths_synchronous(["/Water", "/Game/NativeWaterLab"], True)
if assets.does_asset_exist(TEST_WAVES):
    test_asset = load(TEST_WAVES)
else:
    test_asset = assets.duplicate_asset(NATIVE_WAVES, TEST_WAVES)
native = load(NATIVE_WAVES)
native_waves = native.get_editor_property("WaterWaves")
native_gen = native_waves.get_editor_property("gerstner_wave_generator")
DEFAULTS = {name: native_gen.get_editor_property(name) for name in (
    "num_waves", "min_wavelength", "max_wavelength", "min_amplitude", "max_amplitude",
    "wind_angle_deg", "direction_angular_spread_deg", "small_wave_steepness", "large_wave_steepness",
)}
log("native defaults " + str(DEFAULTS))

actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
ocean = next(actor for actor in actors if isinstance(actor, ue.WaterBodyOcean))
cameras = {actor.get_actor_label(): actor for actor in actors if isinstance(actor, ue.CameraActor)}
SHOTS = []
for label, overrides in VARIANTS:
    SHOTS.append(("apply", label, overrides))
    SHOTS.append(("shot", label, "Gameplay", 0.0))
    SHOTS.append(("shot", label, "Low", 0.0))
    SHOTS.append(("shot", label, "Gameplay", 1.0))
    SHOTS.append(("shot", label, "Low", 1.0))

TASK = None
WARMUP = 90
SETTLE = 0
DEADLINE = time.monotonic() + 300
FINAL_WAVES = "/Game/NativeWaterLab/GW_NW01_Boat"


def apply_variant(label, overrides):
    waves = test_asset.get_editor_property("WaterWaves")
    generator = waves.get_editor_property("gerstner_wave_generator")
    values = dict(DEFAULTS)
    values.update(overrides)
    for name, value in values.items():
        generator.set_editor_property(name, value)
    waves.set_editor_property(
        "gerstner_wave_generator", generator, ue.PropertyAccessChangeNotifyMode.ALWAYS)
    assets.save_loaded_asset(test_asset)
    assigned = native if label == "native" else test_asset
    assign_waves(ocean, assigned)
    assigned_waves = assigned.get_editor_property("WaterWaves")
    first = assigned_waves.get_editor_property("gerstner_waves")[0]
    log(
        f"variant {label} max_wave_height={assigned_waves.get_editor_property('max_wave_height')} "
        f"first_amp={first.get_editor_property('amplitude')} first_len={first.get_editor_property('wave_length')} "
        f"overrides={overrides}"
    )


def tick(_delta):
    global TASK, WARMUP, SETTLE
    try:
        if time.monotonic() > DEADLINE:
            raise TimeoutError("wave tests timed out")
        if WARMUP:
            WARMUP -= 1
            return
        if TASK and not TASK.is_task_done():
            return
        if SETTLE:
            SETTLE -= 1
            return
        if not SHOTS:
            restore = FINAL_WAVES if assets.does_asset_exist(FINAL_WAVES) else NATIVE_WAVES
            assign_waves(ocean, load(restore))
            log("restored " + restore)
            REPORT.write_text("\n".join(LINES) + "\n", encoding="utf-8")
            ue.unregister_slate_post_tick_callback(HANDLE)
            ue.EditorPythonScripting.set_keep_python_script_alive(False)
            ue.SystemLibrary.quit_editor()
            return
        item = SHOTS.pop(0)
        if item[0] == "apply":
            apply_variant(item[1], item[2])
            SETTLE = 20
            return
        _, label, view, seconds = item
        world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
        ue.SystemLibrary.execute_console_command(world, f"r.Water.OverrideWavesTime {seconds:.3f}")
        path = OUT_DIR / f"{label}_{view}_t{seconds:.2f}.png"
        TASK = ue.AutomationLibrary.take_high_res_screenshot(1280, 720, str(path), camera=cameras[view], delay=0.45)
        SETTLE = 10
        log("Scheduled " + str(path))
    except Exception as exc:
        ue.log_error(str(exc))
        REPORT.write_text("\n".join(LINES + [str(exc)]) + "\n", encoding="utf-8")
        ue.unregister_slate_post_tick_callback(HANDLE)
        ue.EditorPythonScripting.set_keep_python_script_alive(False)
        ue.SystemLibrary.quit_editor()


ue.EditorPythonScripting.set_keep_python_script_alive(True)
HANDLE = ue.register_slate_post_tick_callback(tick)

"""Capture WaterTestMap with the same HighResShot path used by NW01."""
from pathlib import Path
import time

import unreal as ue


MAP_PATH = "/WaterExtras/Maps/WaterTestMap"
OUT_DIR = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW01" / "watertestmap"
OUT_DIR.mkdir(parents=True, exist_ok=True)

registry = ue.AssetRegistryHelpers.get_asset_registry()
registry.scan_paths_synchronous(["/Water", "/WaterExtras"], True)
if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("Could not load " + MAP_PATH)
ue.AutomationLibrary.finish_loading_before_screenshot()

actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
for actor in actors:
    ue.log(f"actor {actor.get_class().get_name()} '{actor.get_actor_label()}' loc={actor.get_actor_location()}")

# Look across the WaterTestMap ocean from a similar gameplay height.
camera = ue.get_editor_subsystem(ue.EditorActorSubsystem).spawn_actor_from_class(
    ue.CameraActor, ue.Vector(0.0, -2100.0, 2500.0), ue.Rotator(roll=0.0, pitch=-46.0, yaw=90.0))
camera.set_actor_label("NW01 Gameplay")
camera.camera_component.set_editor_properties(dict(field_of_view=60, constrain_aspect_ratio=False))

TASK = None
WARMUP = 150
DEADLINE = time.monotonic() + 180


def tick(_delta):
    global TASK, WARMUP
    try:
        if time.monotonic() > DEADLINE:
            raise TimeoutError("WaterTestMap capture timed out")
        if WARMUP:
            if WARMUP == 150:
                world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
                ue.SystemLibrary.execute_console_command(world, "r.Water.OverrideWavesTime 0.0")
            WARMUP -= 1
            return
        if TASK and not TASK.is_task_done():
            return
        if TASK and TASK.is_task_done():
            ue.unregister_slate_post_tick_callback(HANDLE)
            ue.EditorPythonScripting.set_keep_python_script_alive(False)
            ue.SystemLibrary.quit_editor()
            return
        path = OUT_DIR / "Gameplay.png"
        TASK = ue.AutomationLibrary.take_high_res_screenshot(
            1280, 720, str(path), camera=camera, delay=0.6)
        if not TASK or not TASK.is_valid_task():
            raise RuntimeError("Could not schedule WaterTestMap screenshot")
        ue.log("Scheduled " + str(path))
    except Exception as exc:
        ue.log_error(str(exc))
        ue.unregister_slate_post_tick_callback(HANDLE)
        ue.EditorPythonScripting.set_keep_python_script_alive(False)
        ue.SystemLibrary.quit_editor()


ue.EditorPythonScripting.set_keep_python_script_alive(True)
HANDLE = ue.register_slate_post_tick_callback(tick)

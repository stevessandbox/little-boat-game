"""Compare LowBeach with island WaterTerrain enabled and disabled. Does not save."""
from pathlib import Path
import time

import unreal as ue


MAP_PATH = "/Game/NativeWaterLab/L_NW02_Shoreline"
OUTPUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW02" / "terrain"
OUTPUT.mkdir(parents=True, exist_ok=True)

if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("Could not load " + MAP_PATH)
ue.AutomationLibrary.finish_loading_before_screenshot()

actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
camera = next(a for a in actors if a.get_actor_label() == "LowBeach")
island = next(a for a in actors if a.get_actor_label() == "Island")
zone = next(a for a in actors if isinstance(a, ue.WaterZone))
SHOTS = ["asis", "no_island_terrain", "pitch_down"]
TASK = None
WARMUP = 90
SETTLE = 0
DEADLINE = time.monotonic() + 180


def rebuild():
    try:
        zone.force_update_water_info_texture()
        ue.log("force_update_water_info_texture ok")
    except Exception as exc:
        ue.log(f"force_update failed: {exc}")
        try:
            zone.update_water_info_texture()
            ue.log("update_water_info_texture ok")
        except Exception as exc2:
            ue.log(f"update failed: {exc2}")


def tick(_delta):
    global TASK, WARMUP, SETTLE
    try:
        if time.monotonic() > DEADLINE:
            raise TimeoutError("terrain probe timed out")
        if WARMUP:
            WARMUP -= 1
            return
        if TASK and not TASK.is_task_done():
            return
        if SETTLE:
            SETTLE -= 1
            return
        if not SHOTS:
            ue.log("terrain captures written")
            ue.unregister_slate_post_tick_callback(HANDLE)
            ue.EditorPythonScripting.set_keep_python_script_alive(False)
            ue.SystemLibrary.quit_editor()
            return
        name = SHOTS.pop(0)
        if name == "no_island_terrain":
            terrain = island.get_component_by_class(ue.WaterTerrainComponent)
            if terrain:
                terrain.destroy_component(terrain)
                ue.log("destroyed island WaterTerrain")
            rebuild()
        elif name == "pitch_down":
            camera.set_actor_rotation(ue.Rotator(roll=0.0, pitch=-18.0, yaw=90.0), False)
            ue.log("LowBeach pitch set to -18")
        path = OUTPUT / f"{name}.png"
        TASK = ue.AutomationLibrary.take_high_res_screenshot(
            1280, 720, str(path), camera=camera, delay=0.55)
        SETTLE = 16
        ue.log(f"Scheduled {path}")
    except Exception as exc:
        ue.log_error(str(exc))
        ue.unregister_slate_post_tick_callback(HANDLE)
        ue.EditorPythonScripting.set_keep_python_script_alive(False)
        ue.SystemLibrary.quit_editor()


ue.EditorPythonScripting.set_keep_python_script_alive(True)
HANDLE = ue.register_slate_post_tick_callback(tick)

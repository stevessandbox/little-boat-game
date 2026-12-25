"""One-shot NW01 view probes. Does not modify WaterLab assets."""
from pathlib import Path
import time

import unreal as ue


MAP_PATH = "/Game/NativeWaterLab/L_NW01_Ocean"
OUTPUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW01" / "probe"
OUTPUT.mkdir(parents=True, exist_ok=True)
HIDE_SEABED = ue.SystemLibrary.get_command_line().find("NW01HideSeabed") >= 0
VIEWPORT = ue.SystemLibrary.get_command_line().find("NW01Viewport") >= 0

if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("Could not load " + MAP_PATH)
ue.AutomationLibrary.finish_loading_before_screenshot()

actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
cameras = {actor.get_actor_label(): actor for actor in actors if isinstance(actor, ue.CameraActor)}
if HIDE_SEABED:
    for actor in actors:
        if actor.get_actor_label().startswith("Seabed"):
            actor.set_actor_hidden_in_game(True)
            actor.set_is_temporarily_hidden_in_editor(True)
            ue.log("Hid " + actor.get_actor_label())

world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
ue.SystemLibrary.execute_console_command(world, "r.Water.OverrideWavesTime 0.0")
camera = cameras["Gameplay"]
if VIEWPORT:
    ue.get_editor_subsystem(ue.UnrealEditorSubsystem).set_level_viewport_camera_info(
        camera.get_actor_location(), camera.get_actor_rotation())

TASK = None
WARMUP = 120
DEADLINE = time.monotonic() + 180
SHOT = OUTPUT / ("Gameplay_viewport.png" if VIEWPORT else ("Gameplay_noseabed.png" if HIDE_SEABED else "Gameplay_probe.png"))


def tick(_delta):
    global TASK, WARMUP
    try:
        if time.monotonic() > DEADLINE:
            raise TimeoutError("NW01 probe timed out")
        if WARMUP:
            WARMUP -= 1
            return
        if TASK and not TASK.is_task_done():
            return
        if TASK and TASK.is_task_done():
            ue.log("Probe wrote " + str(SHOT))
            ue.unregister_slate_post_tick_callback(HANDLE)
            ue.EditorPythonScripting.set_keep_python_script_alive(False)
            ue.SystemLibrary.quit_editor()
            return
        kwargs = dict(camera=None if VIEWPORT else camera, delay=1.0)
        TASK = ue.AutomationLibrary.take_high_res_screenshot(1280, 720, str(SHOT), **kwargs)
        if not TASK or not TASK.is_valid_task():
            raise RuntimeError("Could not schedule probe screenshot")
        ue.log("Scheduled " + str(SHOT))
    except Exception as exc:
        ue.log_error(str(exc))
        ue.unregister_slate_post_tick_callback(HANDLE)
        ue.EditorPythonScripting.set_keep_python_script_alive(False)
        ue.SystemLibrary.quit_editor()


ue.EditorPythonScripting.set_keep_python_script_alive(True)
HANDLE = ue.register_slate_post_tick_callback(tick)

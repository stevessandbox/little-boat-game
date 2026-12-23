"""Capture the saved lab cameras sequentially in a dedicated editor process."""

from pathlib import Path
import time
import unreal as ue


if not ue.EditorLoadingAndSavingUtils.load_map("/Game/WaterLab/L_WaterLab"):
    raise RuntimeError("WaterLab map could not be loaded")
ue.AutomationLibrary.finish_loading_before_screenshot()
cameras = {a.get_actor_label(): a for a in
           ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors()
           if isinstance(a, ue.CameraActor)}
views = [cameras[name] for name in ("Gameplay", "Overhead", "Low")]
output = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab"
output.mkdir(exist_ok=True)
task = None
warmup_frames = 60
deadline = time.monotonic() + 180


def capture(delta):
    global task, warmup_frames
    try:
        if time.monotonic() > deadline:
            raise TimeoutError("WaterLab capture timed out")
        # Initial editor ticks can take seconds on a cold shader cache.
        # Give the water pass and temporal lighting actual frames to settle.
        if warmup_frames:
            warmup_frames -= 1
            return
        if task and not task.is_task_done():
            return
        if views:
            camera = views.pop(0)
            path = output / (camera.get_actor_label() + ".png")
            task = ue.AutomationLibrary.take_high_res_screenshot(
                1600, 900, str(path), camera=camera, delay=2.0)
            if not task or not task.is_valid_task():
                raise RuntimeError(f"Could not schedule {path}")
            return
    except Exception as exc:
        ue.log_error(str(exc))
    ue.unregister_slate_post_tick_callback(handle)
    ue.EditorPythonScripting.set_keep_python_script_alive(False)


ue.EditorPythonScripting.set_keep_python_script_alive(True)
handle = ue.register_slate_post_tick_callback(capture)

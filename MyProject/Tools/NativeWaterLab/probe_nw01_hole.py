"""Measure the rendered ocean hole after the island spline shrink."""
from pathlib import Path
import time

import unreal as ue


MAP_PATH = "/Game/NativeWaterLab/L_NW01_Ocean"
OUT_DIR = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW01" / "hole_probe"
OUT_DIR.mkdir(parents=True, exist_ok=True)
REPORT = OUT_DIR / "hole_probe.txt"
LINES = []

if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("Could not load " + MAP_PATH)
ue.AutomationLibrary.finish_loading_before_screenshot()

actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
found = list(actors.get_all_level_actors())
ocean = next(a for a in found if isinstance(a, ue.WaterBodyOcean))
spline = ocean.get_water_body_component().get_water_spline()


def log(text):
    LINES.append(str(text))
    ue.log(str(text))


log(f"spline_points={spline.get_number_of_spline_points()}")
for i in range(spline.get_number_of_spline_points()):
    log(f"spline[{i}]={spline.get_location_at_spline_point(i, ue.SplineCoordinateSpace.WORLD)}")
for component in ocean.get_components_by_class(ue.StaticMeshComponent):
    mesh = component.static_mesh
    if mesh:
        bounds = mesh.get_bounding_box()
        log(f"{component.get_name()} bbox min={bounds.min} max={bounds.max}")

camera = actors.spawn_actor_from_class(
    ue.CameraActor, ue.Vector(0.0, 0.0, 45000.0), ue.Rotator(roll=0.0, pitch=-90.0, yaw=0.0))
camera.camera_component.set_editor_properties(dict(field_of_view=80, constrain_aspect_ratio=False))
REPORT.write_text("\n".join(LINES) + "\n", encoding="utf-8")

TASK = None
WARMUP = 150
DEADLINE = time.monotonic() + 180


def tick(_delta):
    global TASK, WARMUP
    try:
        if time.monotonic() > DEADLINE:
            raise TimeoutError("hole probe timed out")
        if WARMUP:
            WARMUP -= 1
            return
        if TASK and not TASK.is_task_done():
            return
        if TASK and TASK.is_task_done():
            ue.unregister_slate_post_tick_callback(HANDLE)
            ue.EditorPythonScripting.set_keep_python_script_alive(False)
            ue.SystemLibrary.quit_editor()
            return
        path = OUT_DIR / "zone_overhead.png"
        TASK = ue.AutomationLibrary.take_high_res_screenshot(1280, 720, str(path), camera=camera, delay=0.6)
        log("Scheduled " + str(path))
        REPORT.write_text("\n".join(LINES) + "\n", encoding="utf-8")
    except Exception as exc:
        ue.log_error(str(exc))
        ue.unregister_slate_post_tick_callback(HANDLE)
        ue.EditorPythonScripting.set_keep_python_script_alive(False)
        ue.SystemLibrary.quit_editor()


ue.EditorPythonScripting.set_keep_python_script_alive(True)
HANDLE = ue.register_slate_post_tick_callback(tick)

"""Nudge the ocean spline on load to force a water-info mesh rebuild."""
from pathlib import Path
import time

import unreal as ue


MAP_PATH = "/Game/NativeWaterLab/L_NW01_Ocean"
OUT_DIR = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW01" / "nudge_spline"
OUT_DIR.mkdir(parents=True, exist_ok=True)
REPORT = OUT_DIR / "nudge_spline.txt"
LINES = []

if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("Could not load " + MAP_PATH)
ue.AutomationLibrary.finish_loading_before_screenshot()

actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
found = list(actors.get_all_level_actors())
ocean = next(a for a in found if isinstance(a, ue.WaterBodyOcean))
body = ocean.get_water_body_component()
spline = body.get_water_spline()


def log(text):
    LINES.append(str(text))
    ue.log(str(text))


def inner_extent():
    info = next(c for c in ocean.get_components_by_class(ue.StaticMeshComponent) if c.get_name() == "WaterInfoMeshComponent")
    mesh = info.static_mesh
    return f"mesh={mesh.get_name()} verts={mesh.get_num_vertices(0)}"


log("before " + inner_extent())
island = ((-200.0, -200.0, 0.0), (200.0, -200.0, 0.0), (200.0, 200.0, 0.0), (-200.0, 200.0, 0.0))
for index, point in enumerate(island):
    spline.set_location_at_spline_point(index, ue.Vector(*point), ue.SplineCoordinateSpace.LOCAL, True)
    spline.set_spline_point_type(index, ue.SplinePointType.LINEAR, True)
spline.update_spline()
log("after spline rewrite " + inner_extent())
try:
    body.set_editor_property("ocean_extents", body.get_editor_property("ocean_extents"))
    log("after ocean_extents set " + inner_extent())
except Exception as exc:
    log(f"ocean_extents set failed: {exc}")

camera = actors.spawn_actor_from_class(
    ue.CameraActor, ue.Vector(0.0, 0.0, 45000.0), ue.Rotator(roll=0.0, pitch=-90.0, yaw=0.0))
camera.camera_component.set_editor_properties(dict(field_of_view=80, constrain_aspect_ratio=False))
gameplay = next(a for a in found if isinstance(a, ue.CameraActor) and a.get_actor_label() == "Gameplay")
REPORT.write_text("\n".join(LINES) + "\n", encoding="utf-8")
SHOTS = [("zone", camera), ("Gameplay", gameplay)]
TASK = None
WARMUP = 90
DEADLINE = time.monotonic() + 180


def tick(_delta):
    global TASK, WARMUP
    try:
        if time.monotonic() > DEADLINE:
            raise TimeoutError("nudge timed out")
        if WARMUP:
            WARMUP -= 1
            return
        if TASK and not TASK.is_task_done():
            return
        if not SHOTS:
            REPORT.write_text("\n".join(LINES) + "\n", encoding="utf-8")
            ue.unregister_slate_post_tick_callback(HANDLE)
            ue.EditorPythonScripting.set_keep_python_script_alive(False)
            ue.SystemLibrary.quit_editor()
            return
        label, cam = SHOTS.pop(0)
        path = OUT_DIR / f"{label}.png"
        TASK = ue.AutomationLibrary.take_high_res_screenshot(1280, 720, str(path), camera=cam, delay=0.6)
        log("Scheduled " + str(path))
    except Exception as exc:
        ue.log_error(str(exc))
        REPORT.write_text("\n".join(LINES + [str(exc)]) + "\n", encoding="utf-8")
        ue.unregister_slate_post_tick_callback(HANDLE)
        ue.EditorPythonScripting.set_keep_python_script_alive(False)
        ue.SystemLibrary.quit_editor()


ue.EditorPythonScripting.set_keep_python_script_alive(True)
HANDLE = ue.register_slate_post_tick_callback(tick)

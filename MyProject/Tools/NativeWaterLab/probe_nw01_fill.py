"""Rebuild the ocean info mesh through the native FillWaterZoneWithOcean call."""
from pathlib import Path
import time

import unreal as ue


MAP_PATH = "/Game/NativeWaterLab/L_NW01_Ocean"
OUT_DIR = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW01" / "fill"
OUT_DIR.mkdir(parents=True, exist_ok=True)
REPORT = OUT_DIR / "fill.txt"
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


def mesh_state():
    parts = []
    for component in ocean.get_components_by_class(ue.StaticMeshComponent):
        mesh = component.static_mesh
        verts = mesh.get_num_vertices(0) if mesh else 0
        parts.append(f"{component.get_name()}={mesh.get_name() if mesh else None}:{verts}")
    return " | ".join(parts)


log(f"body={body.get_class().get_name()}")
log(f"spline_points={spline.get_number_of_spline_points()} segments={spline.get_number_of_spline_segments()}")
for index in range(spline.get_number_of_spline_points()):
    loc = spline.get_location_at_spline_point(index, ue.SplineCoordinateSpace.LOCAL)
    log(f"spline[{index}]=({loc.x:.1f},{loc.y:.1f},{loc.z:.1f})")
log("before " + mesh_state())
try:
    body.call_method("FillWaterZoneWithOcean")
    log("called FillWaterZoneWithOcean")
except Exception as exc:
    log(f"FillWaterZoneWithOcean failed: {exc}")
log("after fill " + mesh_state())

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
            raise TimeoutError("fill timed out")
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

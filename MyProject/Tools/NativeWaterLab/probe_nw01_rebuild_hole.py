"""Force water-body render rebuild on load, then recapture the zone."""
from pathlib import Path
import time

import unreal as ue


MAP_PATH = "/Game/NativeWaterLab/L_NW01_Ocean"
OUT_DIR = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW01" / "rebuild_hole"
OUT_DIR.mkdir(parents=True, exist_ok=True)
REPORT = OUT_DIR / "rebuild_hole.txt"
LINES = []

if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("Could not load " + MAP_PATH)
ue.AutomationLibrary.finish_loading_before_screenshot()

actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
found = list(actors.get_all_level_actors())
ocean = next(a for a in found if isinstance(a, ue.WaterBodyOcean))
zone = next(a for a in found if isinstance(a, ue.WaterZone))
body = ocean.get_water_body_component()
spline = body.get_water_spline()


def log(text):
    LINES.append(str(text))
    ue.log(str(text))


log(f"hasattr update_water_body_render_data={hasattr(body, 'update_water_body_render_data')}")
log(f"dir_update={[name for name in dir(body) if 'update' in name.lower() or 'render' in name.lower() or 'mesh' in name.lower()]}")
if hasattr(body, "update_water_body_render_data"):
    body.update_water_body_render_data()
    log("called update_water_body_render_data")
try:
    ocean.rerun_construction_scripts()
    log("rerun_construction_scripts")
except Exception as exc:
    log(f"rerun failed: {exc}")
try:
    spline.update_spline()
    log("spline.update_spline")
except Exception as exc:
    log(f"spline.update_spline failed: {exc}")

for component in ocean.get_components_by_class(ue.StaticMeshComponent):
    mesh = component.static_mesh
    log(f"{component.get_name()} mesh={mesh}")
    if mesh:
        try:
            log(f"  verts={mesh.get_num_vertices(0)}")
        except Exception as exc:
            log(f"  verts failed: {exc}")

camera = actors.spawn_actor_from_class(
    ue.CameraActor, ue.Vector(0.0, 0.0, 45000.0), ue.Rotator(roll=0.0, pitch=-90.0, yaw=0.0))
camera.camera_component.set_editor_properties(dict(field_of_view=80, constrain_aspect_ratio=False))
gameplay = next(a for a in found if isinstance(a, ue.CameraActor) and a.get_actor_label() == "Gameplay")
REPORT.write_text("\n".join(LINES) + "\n", encoding="utf-8")

SHOTS = [("zone", camera), ("Gameplay", gameplay)]
TASK = None
WARMUP = 150
DEADLINE = time.monotonic() + 180


def tick(_delta):
    global TASK, WARMUP
    try:
        if time.monotonic() > DEADLINE:
            raise TimeoutError("rebuild hole timed out")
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

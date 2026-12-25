"""Measure the rebuilt ocean hole and recapture Low with the shelf hidden."""
from pathlib import Path
import time

import unreal as ue


MAP_PATH = "/Game/NativeWaterLab/L_NW01_Ocean"
OUT_DIR = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW01" / "square"
OUT_DIR.mkdir(parents=True, exist_ok=True)
REPORT = OUT_DIR / "square.txt"
LINES = []

if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("Could not load " + MAP_PATH)
ue.AutomationLibrary.finish_loading_before_screenshot()

actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
found = list(actors.get_all_level_actors())
ocean = next(a for a in found if isinstance(a, ue.WaterBodyOcean))
body = ocean.get_water_body_component()
shelf = next(a for a in found if a.get_actor_label() == "Seabed shallow shelf")
low = next(a for a in found if isinstance(a, ue.CameraActor) and a.get_actor_label() == "Low")


def log(text):
    LINES.append(str(text))
    ue.log(str(text))


def vertex_position(desc, index):
    for maker in (
        lambda: desc.get_vertex_position(index),
        lambda: desc.get_vertex_position(ue.VertexID(index)),
        lambda: desc.get_vertex_position(ue.VertexID(id_value=index)),
    ):
        try:
            return maker()
        except Exception:
            continue
    raise RuntimeError("vertex read failed")


body.set_editor_property("shape_dilation", 256.0)
body.call_method("FillWaterZoneWithOcean")
info = next(c for c in ocean.get_components_by_class(ue.StaticMeshComponent) if c.get_name() == "WaterInfoMeshComponent")
desc = info.static_mesh.get_static_mesh_description(0)
positions = [vertex_position(desc, i) for i in range(desc.get_vertex_count())]
inner = [p for p in positions if abs(p.x) < 20000.0 and abs(p.y) < 20000.0]
log(f"verts={len(positions)} inner={len(inner)}")
if inner:
    log(f"inner x=[{min(p.x for p in inner):.1f},{max(p.x for p in inner):.1f}] y=[{min(p.y for p in inner):.1f},{max(p.y for p in inner):.1f}]")
    for p in inner:
        log(f"  {p.x:.1f},{p.y:.1f},{p.z:.1f}")

zone_cam = actors.spawn_actor_from_class(
    ue.CameraActor, ue.Vector(0.0, 0.0, 45000.0), ue.Rotator(roll=0.0, pitch=-90.0, yaw=0.0))
zone_cam.camera_component.set_editor_properties(dict(field_of_view=80, constrain_aspect_ratio=False))
REPORT.write_text("\n".join(LINES) + "\n", encoding="utf-8")
SHOTS = [("zone", zone_cam), ("Low", low)]
TASK = None
WARMUP = 90
HIDDEN = False
DEADLINE = time.monotonic() + 180


def tick(_delta):
    global TASK, WARMUP, HIDDEN
    try:
        if time.monotonic() > DEADLINE:
            raise TimeoutError("square timed out")
        if WARMUP:
            WARMUP -= 1
            return
        if TASK and not TASK.is_task_done():
            return
        if not SHOTS:
            if not HIDDEN:
                shelf.set_actor_hidden_in_game(True)
                shelf.set_is_temporarily_hidden_in_editor(True)
                HIDDEN = True
                SHOTS.extend([("zone_noshelf", zone_cam), ("Low_noshelf", low)])
                log("hid shallow shelf")
                return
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

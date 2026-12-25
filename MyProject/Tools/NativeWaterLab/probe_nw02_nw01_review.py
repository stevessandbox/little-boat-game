"""Investigate NW01 hole and zone-edge artefacts without saving the map."""
from pathlib import Path
import time

import unreal as ue


MAP_PATH = "/Game/NativeWaterLab/L_NW01_Ocean"
OUT_DIR = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW02" / "nw01_review"
OUT_DIR.mkdir(parents=True, exist_ok=True)
REPORT = OUT_DIR / "nw01_review.txt"
LINES = []


def log(text):
    LINES.append(str(text))
    ue.log(str(text))


if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("Could not load " + MAP_PATH)
ue.AutomationLibrary.finish_loading_before_screenshot()

actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
by_label = {actor.get_actor_label(): actor for actor in actors}
for actor in actors:
    origin, extent = actor.get_actor_bounds(False)
    log(
        f"{actor.get_class().get_name()} '{actor.get_actor_label()}' "
        f"loc={actor.get_actor_location()} bounds_origin={origin} extent={extent}"
    )

zone = next(actor for actor in actors if isinstance(actor, ue.WaterZone))
ocean = next(actor for actor in actors if isinstance(actor, ue.WaterBodyOcean))
mesh = zone.get_editor_property("WaterMesh")
log(f"zone_extent={zone.get_editor_property('zone_extent')}")
log(f"far_distance_mesh_extent={mesh.get_editor_property('far_distance_mesh_extent')}")
log(f"far_distance_material={mesh.get_editor_property('far_distance_material')}")
body = ocean.get_water_body_component()
log(f"ocean_extents={body.get_editor_property('ocean_extents')}")
log(f"shape_dilation={body.get_editor_property('shape_dilation')}")
spline = body.get_water_spline()
for index in range(spline.get_number_of_spline_points()):
    log(f"spline[{index}]={spline.get_location_at_spline_point(index, ue.SplineCoordinateSpace.WORLD)}")

spawned = ue.get_editor_subsystem(ue.EditorActorSubsystem)
hole = spawned.spawn_actor_from_class(
    ue.CameraActor, ue.Vector(-900.0, -900.0, 420.0), ue.Rotator(roll=0.0, pitch=-18.0, yaw=45.0))
hole.set_actor_label("HoleClose")
hole.camera_component.set_editor_properties(dict(field_of_view=50.0, constrain_aspect_ratio=False))
edge = spawned.spawn_actor_from_class(
    ue.CameraActor, ue.Vector(0.0, 0.0, 18000.0), ue.Rotator(roll=0.0, pitch=-90.0, yaw=90.0))
edge.set_actor_label("ZoneHigh")
edge.camera_component.set_editor_properties(dict(field_of_view=70.0, constrain_aspect_ratio=False))
side = spawned.spawn_actor_from_class(
    ue.CameraActor, ue.Vector(18000.0, 0.0, 2500.0), ue.Rotator(roll=0.0, pitch=-12.0, yaw=180.0))
side.set_actor_label("ZoneSide")
side.camera_component.set_editor_properties(dict(field_of_view=60.0, constrain_aspect_ratio=False))

CAMERAS = {
    "Overhead": by_label["Overhead"],
    "Gameplay": by_label["Gameplay"],
    "HoleClose": hole,
    "ZoneHigh": edge,
    "ZoneSide": side,
}
SHOTS = [
    ("baseline", "Overhead"),
    ("baseline", "Gameplay"),
    ("baseline", "HoleClose"),
    ("baseline", "ZoneHigh"),
    ("baseline", "ZoneSide"),
    ("nofar", "ZoneHigh"),
    ("nofar", "Gameplay"),
    ("noseabed", "ZoneHigh"),
    ("noseabed", "Overhead"),
]
TASK = None
WARMUP = 120
DEADLINE = time.monotonic() + 240
STATE = {"applied": None}


def apply_variant(name):
    if STATE["applied"] == name:
        return
    mesh.set_editor_property("far_distance_mesh_extent", 4000000.0 if name != "nofar" else 0.0)
    for label in ("Seabed deep", "Seabed shallow shelf"):
        actor = by_label.get(label)
        if actor:
            actor.set_actor_hidden_in_game(name == "noseabed")
            actor.set_is_temporarily_hidden_in_editor(name == "noseabed")
    STATE["applied"] = name
    log(f"variant {name}")


def tick(_delta):
    global TASK, WARMUP
    try:
        if time.monotonic() > DEADLINE:
            raise TimeoutError("NW01 review probe timed out")
        if WARMUP:
            if WARMUP == 120:
                world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
                ue.SystemLibrary.execute_console_command(world, "r.Water.OverrideWavesTime 0.0")
            WARMUP -= 1
            return
        if TASK and not TASK.is_task_done():
            return
        if not SHOTS:
            apply_variant("baseline")
            REPORT.write_text("\n".join(LINES) + "\n", encoding="utf-8")
            log("NW01 review probe finished without saving the map")
            ue.unregister_slate_post_tick_callback(HANDLE)
            ue.EditorPythonScripting.set_keep_python_script_alive(False)
            ue.SystemLibrary.quit_editor()
            return
        variant, view = SHOTS.pop(0)
        apply_variant(variant)
        path = OUT_DIR / f"{variant}_{view}.png"
        TASK = ue.AutomationLibrary.take_high_res_screenshot(
            1280, 720, str(path), camera=CAMERAS[view], delay=0.5)
        if not TASK or not TASK.is_valid_task():
            raise RuntimeError(f"Could not schedule {path}")
        log(f"Scheduled {path}")
    except Exception as exc:
        ue.log_error(str(exc))
        REPORT.write_text("\n".join(LINES) + "\n", encoding="utf-8")
        ue.unregister_slate_post_tick_callback(HANDLE)
        ue.EditorPythonScripting.set_keep_python_script_alive(False)
        ue.SystemLibrary.quit_editor()


ue.EditorPythonScripting.set_keep_python_script_alive(True)
HANDLE = ue.register_slate_post_tick_callback(tick)

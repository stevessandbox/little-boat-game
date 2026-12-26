"""Runtime-only collision probe on v08.6. Does not save the protected map."""
from pathlib import Path
import time

import unreal as ue

MAP_PATH = "/Game/WaterLab_v086VanillaWater/L_WaterLab_v086VanillaWater"
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v087NativeWaterReview" / "v086_buoyancy_collision_probe.csv"
HANDLE = None
STARTED = None
DEADLINE = None
ROWS = ["time,label,z,vz,overlap,bodies,object,profile,overlap_events"]
APPLIED = False


def game_world():
    try:
        return ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_game_world()
    except Exception:
        return None


def floats(world):
    found = []
    for actor in ue.GameplayStatics.get_all_actors_of_class(world, ue.Actor):
        if "Float" in actor.get_actor_label():
            found.append(actor)
    return found


def apply_runtime_collision(world):
    for actor in floats(world):
        mesh = actor.static_mesh_component
        mesh.set_collision_profile_name("PhysicsActor")
        mesh.set_collision_object_type(ue.CollisionChannel.ECC_PHYSICS_BODY)
        mesh.set_collision_enabled(ue.CollisionEnabled.QUERY_AND_PHYSICS)
        mesh.set_editor_property("generate_overlap_events", True)
        mesh.set_simulate_physics(True)


def tick(_delta):
    global STARTED, APPLIED
    try:
        now = time.monotonic()
        if now > DEADLINE:
            raise TimeoutError("collision probe timed out")
        world = game_world()
        if world is None:
            return
        if not APPLIED:
            apply_runtime_collision(world)
            APPLIED = True
        if STARTED is None:
            STARTED = now
        elapsed = now - STARTED
        for actor in floats(world):
            loc = actor.get_actor_location()
            mesh = actor.static_mesh_component
            vel = mesh.get_physics_linear_velocity()
            buoyancy = actor.get_component_by_class(ue.BuoyancyComponent)
            ROWS.append(
                "{0:.2f},{1},{2:.1f},{3:.1f},{4},{5},{6},{7},{8}".format(
                    elapsed,
                    actor.get_actor_label(),
                    loc.z,
                    vel.z,
                    buoyancy.is_overlapping_water_body() if buoyancy else False,
                    len(buoyancy.get_current_water_body_components()) if buoyancy else 0,
                    mesh.get_collision_object_type(),
                    mesh.get_collision_profile_name(),
                    mesh.get_editor_property("generate_overlap_events"),
                )
            )
        if elapsed >= 8.0:
            finish()
    except Exception as exc:
        ROWS.append("ERROR," + str(exc))
        finish()


def finish():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(ROWS) + "\n", encoding="utf-8")
    ue.log("v08.6 collision probe written")
    if HANDLE is not None:
        ue.unregister_slate_post_tick_callback(HANDLE)
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.SystemLibrary.quit_editor()


if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("Could not load " + MAP_PATH)

subsystem = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
if hasattr(subsystem, "editor_play_simulate"):
    subsystem.editor_play_simulate()
else:
    raise RuntimeError("No editor simulate entry point")

DEADLINE = time.monotonic() + 90.0
ue.EditorPythonScripting.set_keep_python_script_alive(True)
HANDLE = ue.register_slate_post_tick_callback(tick)

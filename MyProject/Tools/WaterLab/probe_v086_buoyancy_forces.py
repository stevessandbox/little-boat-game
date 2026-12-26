"""Runtime-only force probe on v08.6. Does not save the protected map."""
from pathlib import Path
import os
import time

import unreal as ue

MAP_PATH = "/Game/WaterLab_v086VanillaWater/L_WaterLab_v086VanillaWater"
MODE = os.environ.get("WATERLAB_BUOYANCY_MODE", "async_off")
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v087NativeWaterReview" / f"v086_buoyancy_{MODE}.csv"
HANDLE = None
STARTED = None
DEADLINE = None
ROWS = ["time,label,z,vz,overlap,in_water,bodies,p0_in,p0_water,p0_imm,coeff"]
APPLIED = False


def game_world():
    try:
        return ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_game_world()
    except Exception:
        return None


def floats(world):
    return [actor for actor in ue.GameplayStatics.get_all_actors_of_class(world, ue.Actor) if "Float" in actor.get_actor_label()]


def apply_runtime(world):
    if MODE == "async_off":
        ue.SystemLibrary.execute_console_command(world, "r.Water.UseBuoyancyAsyncPath 0")
    for actor in floats(world):
        mesh = actor.static_mesh_component
        mesh.set_collision_profile_name("PhysicsActor")
        mesh.set_collision_object_type(ue.CollisionChannel.ECC_PHYSICS_BODY)
        mesh.set_collision_enabled(ue.CollisionEnabled.QUERY_AND_PHYSICS)
        mesh.set_editor_property("generate_overlap_events", True)
        mesh.set_simulate_physics(True)


def pontoon0(buoyancy):
    data = buoyancy.get_editor_property("buoyancy_data")
    pontoons = data.get_editor_property("pontoons")
    if not pontoons:
        return "?", "?", "?"
    p0 = pontoons[0]
    try:
        inside = p0.get_editor_property("b_is_in_water")
    except Exception:
        inside = "?"
    try:
        water = f"{p0.get_editor_property('water_height'):.1f}"
    except Exception:
        water = "?"
    try:
        imm = f"{p0.get_editor_property('immersion_depth'):.1f}"
    except Exception:
        imm = "?"
    return inside, water, imm


def tick(_delta):
    global STARTED, APPLIED
    try:
        now = time.monotonic()
        if now > DEADLINE:
            raise TimeoutError("force probe timed out")
        world = game_world()
        if world is None:
            return
        if not APPLIED:
            apply_runtime(world)
            APPLIED = True
        if STARTED is None:
            STARTED = now
        elapsed = now - STARTED
        for actor in floats(world):
            loc = actor.get_actor_location()
            mesh = actor.static_mesh_component
            vel = mesh.get_physics_linear_velocity()
            buoyancy = actor.get_component_by_class(ue.BuoyancyComponent)
            inside, water, imm = pontoon0(buoyancy)
            data = buoyancy.get_editor_property("buoyancy_data")
            ROWS.append(
                "{0:.2f},{1},{2:.1f},{3:.1f},{4},{5},{6},{7},{8},{9},{10}".format(
                    elapsed,
                    actor.get_actor_label(),
                    loc.z,
                    vel.z,
                    buoyancy.is_overlapping_water_body(),
                    buoyancy.is_in_water_body(),
                    len(buoyancy.get_current_water_body_components()),
                    inside,
                    water,
                    imm,
                    data.get_editor_property("buoyancy_coefficient"),
                )
            )
        if elapsed >= 10.0:
            finish()
    except Exception as exc:
        ROWS.append("ERROR," + str(exc))
        finish()


def finish():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(ROWS) + "\n", encoding="utf-8")
    ue.log("v08.6 force probe written " + MODE)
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

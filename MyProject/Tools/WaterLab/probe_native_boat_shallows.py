"""Place the ocean test boat in shallower south-beach water and record native buoyancy."""
from pathlib import Path
import time

import unreal as ue

MAP_PATH = "/Game/WaterLab_v087NativeWaterReview/L_WaterLab_v087NativeWaterReview"
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v087NativeWaterReview" / "boat_shallows_probe.csv"
HANDLE = None
STARTED = None
DEADLINE = None
MOVED = False
ROWS = ["time,label,x,y,z,pitch,roll,vz,overlap,in_water,bodies,p0_water,p0_imm"]


def game_world():
    try:
        return ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_game_world()
    except Exception:
        return None


def boats(world):
    found = []
    for actor in ue.GameplayStatics.get_all_actors_of_class(world, ue.Actor):
        if actor.get_actor_label().startswith("Boat |"):
            found.append(actor)
    return found


def pontoon0(buoyancy):
    try:
        data = buoyancy.get_editor_property("buoyancy_data")
        pontoons = data.get_editor_property("pontoons")
        p0 = pontoons[0]
        return f"{p0.get_editor_property('water_height'):.1f}", f"{p0.get_editor_property('immersion_depth'):.1f}"
    except Exception:
        return "?", "?"


def tick(_delta):
    global STARTED, MOVED
    try:
        now = time.monotonic()
        if now > DEADLINE:
            raise TimeoutError("Shallows probe timed out")
        world = game_world()
        if world is None:
            return
        if STARTED is None:
            STARTED = now
        elapsed = now - STARTED
        found = boats(world)
        if elapsed >= 4.0 and not MOVED:
            for actor in found:
                if actor.get_actor_label() == "Boat | Ocean":
                    actor.set_actor_location(ue.Vector(-2000.0, -14800.0, 50.0), False, True)
                    actor.set_actor_rotation(ue.Rotator(roll=0.0, pitch=0.0, yaw=20.0), False)
                    mesh = actor.static_mesh_component
                    mesh.set_physics_linear_velocity(ue.Vector(0.0, 0.0, 0.0))
                    mesh.set_physics_angular_velocity_in_degrees(ue.Vector(0.0, 0.0, 0.0))
            MOVED = True
            ue.log("Native boat placed in shallower water")
        for actor in found:
            loc = actor.get_actor_location()
            rot = actor.get_actor_rotation()
            mesh = actor.static_mesh_component
            vel = mesh.get_physics_linear_velocity() if mesh else ue.Vector(0, 0, 0)
            buoyancy = actor.get_component_by_class(ue.BuoyancyComponent)
            water, imm = pontoon0(buoyancy) if buoyancy else ("?", "?")
            ROWS.append(
                "{0:.2f},{1},{2:.1f},{3:.1f},{4:.1f},{5:.1f},{6:.1f},{7:.1f},{8},{9},{10},{11},{12}".format(
                    elapsed,
                    actor.get_actor_label(),
                    loc.x, loc.y, loc.z,
                    rot.pitch, rot.roll,
                    vel.z,
                    buoyancy.is_overlapping_water_body() if buoyancy else False,
                    buoyancy.is_in_water_body() if buoyancy else False,
                    len(buoyancy.get_current_water_body_components()) if buoyancy else 0,
                    water, imm,
                )
            )
        if elapsed >= 14.0:
            finish()
    except Exception as exc:
        ROWS.append("ERROR," + str(exc))
        finish()


def finish():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(ROWS) + "\n", encoding="utf-8")
    ue.log("Native boat shallows probe written")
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

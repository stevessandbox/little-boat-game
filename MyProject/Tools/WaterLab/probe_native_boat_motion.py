"""Apply a native physics impulse after the v08.7 boats settle, then record motion."""
from pathlib import Path
import time

import unreal as ue

MAP_PATH = "/Game/WaterLab_v087NativeWaterReview/L_WaterLab_v087NativeWaterReview"
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v087NativeWaterReview" / "boat_motion_probe.csv"
HANDLE = None
STARTED = None
DEADLINE = None
PUSHED = False
ROWS = ["time,label,x,y,z,pitch,roll,vx,vy,vz,overlap,in_water,bodies,p0_water"]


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


def pontoon_water(buoyancy):
    try:
        data = buoyancy.get_editor_property("buoyancy_data")
        pontoons = data.get_editor_property("pontoons")
        return f"{pontoons[0].get_editor_property('water_height'):.1f}"
    except Exception:
        return "?"


def tick(_delta):
    global STARTED, PUSHED
    try:
        now = time.monotonic()
        if now > DEADLINE:
            raise TimeoutError("Boat motion probe timed out")
        world = game_world()
        if world is None:
            return
        if STARTED is None:
            STARTED = now
        elapsed = now - STARTED
        found = boats(world)
        if elapsed >= 6.0 and not PUSHED:
            for actor in found:
                mesh = actor.static_mesh_component
                label = actor.get_actor_label()
                if label == "Boat | Ocean":
                    impulse = ue.Vector(0.0, 90000.0, 0.0)
                elif label == "Boat | Inlet":
                    impulse = ue.Vector(0.0, -40000.0, 0.0)
                elif label == "Boat | Lake":
                    impulse = ue.Vector(40000.0, 0.0, 0.0)
                else:
                    continue
                mesh.add_impulse(impulse, ue.Name("None"), False)
            PUSHED = True
            ue.log("Native boat motion impulse applied")
        for actor in found:
            loc = actor.get_actor_location()
            rot = actor.get_actor_rotation()
            mesh = actor.static_mesh_component
            vel = mesh.get_physics_linear_velocity() if mesh else ue.Vector(0, 0, 0)
            buoyancy = actor.get_component_by_class(ue.BuoyancyComponent)
            ROWS.append(
                "{0:.2f},{1},{2:.1f},{3:.1f},{4:.1f},{5:.1f},{6:.1f},{7:.1f},{8:.1f},{9:.1f},{10},{11},{12},{13}".format(
                    elapsed,
                    actor.get_actor_label(),
                    loc.x, loc.y, loc.z,
                    rot.pitch, rot.roll,
                    vel.x, vel.y, vel.z,
                    buoyancy.is_overlapping_water_body() if buoyancy else False,
                    buoyancy.is_in_water_body() if buoyancy else False,
                    len(buoyancy.get_current_water_body_components()) if buoyancy else 0,
                    pontoon_water(buoyancy) if buoyancy else "?",
                )
            )
        if elapsed >= 20.0:
            finish()
    except Exception as exc:
        ROWS.append("ERROR," + str(exc))
        finish()


def finish():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(ROWS) + "\n", encoding="utf-8")
    ue.log("Native boat motion probe written")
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

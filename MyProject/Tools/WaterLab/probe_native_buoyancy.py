"""Record v08.7 native boat buoyancy during editor Simulate."""
from pathlib import Path
import time

import unreal as ue

MAP_PATH = "/Game/WaterLab_v087NativeWaterReview/L_WaterLab_v087NativeWaterReview"
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v087NativeWaterReview" / "buoyancy_probe.csv"
HANDLE = None
STARTED = None
DEADLINE = None
ROWS = ["time,label,x,y,z,pitch,roll,vz,overlap,in_water,bodies,p0_water,p0_imm"]


def game_world():
    try:
        return ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_game_world()
    except Exception:
        return None


def boats(world):
    found = []
    for actor in ue.GameplayStatics.get_all_actors_of_class(world, ue.Actor):
        if actor.get_actor_label().startswith("Boat |") or "NativeTestBoat" in actor.get_class().get_name():
            found.append(actor)
    return found


def pontoon0(buoyancy):
    try:
        data = buoyancy.get_editor_property("buoyancy_data")
        pontoons = data.get_editor_property("pontoons")
        if not pontoons:
            return "?", "?"
        p0 = pontoons[0]
        return f"{p0.get_editor_property('water_height'):.1f}", f"{p0.get_editor_property('immersion_depth'):.1f}"
    except Exception:
        return "?", "?"


def tick(_delta):
    global STARTED
    try:
        now = time.monotonic()
        if now > DEADLINE:
            raise TimeoutError("Buoyancy probe timed out")
        world = game_world()
        if world is None:
            return
        if STARTED is None:
            STARTED = now
        elapsed = now - STARTED
        for actor in boats(world):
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
        if elapsed >= 18.0:
            finish()
    except Exception as exc:
        ROWS.append("ERROR," + str(exc))
        finish()


def finish():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(ROWS) + "\n", encoding="utf-8")
    ue.log("Native buoyancy probe written")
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

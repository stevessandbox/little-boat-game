"""Confirm runtime landscape scalars change the rendered ground."""
import time
import traceback
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype13"
MAP = "/Game/IslandStyle/Prototype13/L_GroundLab"
G = {}
notes = []


def world():
    return ue.find_object(None, MAP + "." + MAP.rsplit("/", 1)[1])


def cmd(c):
    ue.SystemLibrary.execute_console_command(world(), c)


def note(s):
    notes.append(str(s))
    ue.log("GROUND13 " + str(s))


def wait(sec):
    end = time.monotonic() + sec
    while time.monotonic() < end:
        yield


def shot(name):
    path = SAVED / "captures" / "debug" / (name + ".png")
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    cmd("HighResShot 1600x900 filename=" + path.as_posix())
    end = time.monotonic() + 20
    yield from wait(0.6)
    while not (path.exists() and path.stat().st_size > 1000):
        if time.monotonic() > end:
            raise RuntimeError("no screenshot " + name)
        yield


def main():
    yield from wait(8)
    cmd("showhud 0")
    land = (ue.GameplayStatics.get_all_actors_of_class(world(), ue.Landscape) or
            ue.GameplayStatics.get_all_actors_of_class(world(), ue.LandscapeProxy))[0]
    cam = [a for a in ue.GameplayStatics.get_all_actors_of_class(world(), ue.CameraActor)
           if a.get_actor_label() == "Look_02_SoilPath"][0]
    cam.root_component.set_mobility(ue.ComponentMobility.MOVABLE)
    ue.GameplayStatics.get_player_controller(world(), 0).set_view_target_with_blend(cam, 0.0)
    pawn = ue.GameplayStatics.get_player_pawn(world(), 0)
    if pawn:
        pawn.set_actor_hidden_in_game(True)
    for key in ("FloorTile", "WarpAmount", "MacroAmount", "SandTile"):
        try:
            note(key + "=" + str(land.get_landscape_material_scalar_parameter_value(key)))
        except Exception as err:
            note(key + " read failed " + str(err))
    yield from wait(1.5)
    yield from shot("before")
    land.set_landscape_material_scalar_parameter_value("FloorTile", 18.0)
    land.set_landscape_material_scalar_parameter_value("WarpAmount", 0.9)
    land.set_landscape_material_scalar_parameter_value("MacroAmount", 1.0)
    for key in ("FloorTile", "WarpAmount", "MacroAmount"):
        try:
            note("after " + key + "=" + str(land.get_landscape_material_scalar_parameter_value(key)))
        except Exception as err:
            note("after " + key + " read failed " + str(err))
    yield from wait(1.5)
    yield from shot("extreme")


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / "debug.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    cmd("quit")


def tick(dt):
    try:
        if time.monotonic() - G["t0"] > 180:
            raise TimeoutError("debug timed out")
        next(G["run"])
    except StopIteration:
        finish()
    except Exception:
        ue.log_error(traceback.format_exc())
        notes.append("ERROR " + traceback.format_exc())
        finish()


G["t0"], G["run"] = time.monotonic(), main()
ue.EditorPythonScripting.set_keep_python_script_alive(True)
G["h"] = ue.register_slate_post_tick_callback(tick)

"""Unpaused Prototype 16 stills. Runtime only. Does not save maps."""
import time
import traceback
from pathlib import Path

import unreal as ue

MAP = "/Game/IslandStyle/Prototype16/L_WildlifeLab"
SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype16"
notes = []
G = {}


def world():
    return ue.find_object(None, MAP + "." + MAP.rsplit("/", 1)[1])


def cmd(c):
    ue.SystemLibrary.execute_console_command(world(), c)


def actors(cls):
    return ue.GameplayStatics.get_all_actors_of_class(world(), cls)


def note(s):
    notes.append(str(s))
    ue.log("LIFE16 " + str(s))


def wait(sec):
    end = time.monotonic() + sec
    while time.monotonic() < end:
        yield


def camera_by_label(label):
    for actor in actors(ue.CameraActor):
        if actor.get_actor_label() == label:
            return actor
    raise RuntimeError("missing camera " + label)


def shot(name):
    path = SAVED / "captures" / "poses" / (name + ".png")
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


def run():
    yield from wait(2.0)
    pc = ue.GameplayStatics.get_player_controller(world(), 0)
    cams = actors(ue.CameraActor)
    G["cam"] = cams[0]
    pc.set_view_target_with_blend(G["cam"], 0)
    src = camera_by_label("Life_05_CloseCrab")
    loc = src.get_actor_location()
    rot = src.get_actor_rotation()
    yaw = rot.yaw * 3.14159265 / 180.0
    pitch = rot.pitch * 3.14159265 / 180.0
    import math
    forward = ue.Vector(math.cos(pitch) * math.cos(yaw), math.cos(pitch) * math.sin(yaw), math.sin(pitch))
    G["cam"].set_actor_location_and_rotation(loc - forward * 150.0, rot, False, True)
    G["cam"].camera_component.set_field_of_view(src.camera_component.field_of_view)
    pc.set_view_target_with_blend(G["cam"], 0)
    cmd("r.SetRes 1600x900")
    yield from wait(2.0)
    for index in range(5):
        yield from wait(0.55)
        yield from shot("motion_%d" % index)
        note("motion still %d" % index)
    note("motion done")


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / "pose_motion.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.log("LIFE16 motion done")
    cmd("quit")


def tick(_dt):
    try:
        if time.monotonic() - G["t0"] > 180:
            raise TimeoutError("pose motion capture timed out")
        next(G["run"])
    except StopIteration:
        finish()
    except Exception:
        ue.log_error(traceback.format_exc())
        notes.append("ERROR " + traceback.format_exc())
        finish()


G["t0"], G["run"] = time.monotonic(), run()
ue.EditorPythonScripting.set_keep_python_script_alive(True)
G["h"] = ue.register_slate_post_tick_callback(tick)

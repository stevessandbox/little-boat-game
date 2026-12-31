"""Capture Prototype 13.2 ground looks. Runtime-only; the map is not saved."""
import json
import math
import os
import sys
import time
import traceback
from pathlib import Path

import unreal as ue

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from looks13_2 import LOOKS, PROTO13_COMBINED, VIEWS as DEFAULT_VIEWS  # noqa: E402

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype13_2"
TAG = os.environ.get("GROUND13_2_TAG", "capture")
ONLY = [s for s in os.environ.get("GROUND13_2_ONLY", "").split(",") if s]
MAP = os.environ.get("GROUND13_2_MAP", "/Game/IslandStyle/Prototype13_2/L_GroundLab")
VIEWS = json.loads((SAVED / "views.json").read_text()) if (SAVED / "views.json").exists() else DEFAULT_VIEWS
LOOK_TABLE = {spec["name"]: spec for spec in LOOKS}
LOOK_NAMES = set(LOOK_TABLE) | {"Proto13Combined", "OriginalRocks", "RestrainedRocks", "RestrainedNoBubble"}
LOOK_ONLY = [s for s in ONLY if s in LOOK_NAMES]
VIEW_ONLY = [s for s in ONLY if s not in LOOK_NAMES]
notes = []
G = {}
V = ue.Vector


def world():
    return ue.find_object(None, MAP + "." + MAP.rsplit("/", 1)[1])


def cmd(c):
    ue.SystemLibrary.execute_console_command(world(), c)


def actors(cls):
    return ue.GameplayStatics.get_all_actors_of_class(world(), cls)


def note(s):
    notes.append(str(s))
    ue.log("GROUND13_2 " + str(s))


def wait(sec):
    end = time.monotonic() + sec
    while time.monotonic() < end:
        yield


def aim(e, t, fov=60):
    d = t - e
    rot = ue.Rotator(roll=0.0, pitch=math.degrees(math.atan2(d.z, math.hypot(d.x, d.y))), yaw=math.degrees(math.atan2(d.y, d.x)))
    G["cam"].set_actor_location_and_rotation(e, rot, False, True)
    G["cam"].camera_component.set_field_of_view(fov)


def shot(name, folder="capture"):
    path = SAVED / "captures" / folder / (name + ".png")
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


def wanted(name):
    return not VIEW_ONLY or name in VIEW_ONLY or any(
        name.startswith(o + "_") or name.startswith(o) or name.endswith("_" + o)
        for o in VIEW_ONLY
    )


def apply_look(name):
    land = G["land"]
    if name == "Proto13Combined":
        for key, value in PROTO13_COMBINED.items():
            land.set_landscape_material_scalar_parameter_value(key, float(value))
        note("look Proto13Combined " + json.dumps(PROTO13_COMBINED))
        return
    if name in ("OriginalRocks", "RestrainedRocks", "RestrainedNoBubble"):
        spec = LOOK_TABLE["Hybrid"]
        for key, value in spec["scalars"].items():
            land.set_landscape_material_scalar_parameter_value(key, float(value))
        note("look " + name + " uses Hybrid ground")
        return
    spec = LOOK_TABLE[name]
    for key, value in spec["scalars"].items():
        land.set_landscape_material_scalar_parameter_value(key, float(value))
    note("look " + name + " " + json.dumps(spec["scalars"]))


def capture_views(prefix, folder="capture"):
    for v in VIEWS:
        name = prefix + v["name"]
        if not wanted(name) and not wanted(prefix.rstrip("_")):
            continue
        aim(V(*v["eye"]) * 100, V(*v["target"]) * 100, v["fov"])
        yield from wait(2.0)
        yield from shot(name, folder)


def measure(sec=2.4):
    yield from wait(1.2)
    ft = []
    end = time.monotonic() + sec
    while time.monotonic() < end:
        ft.append(G["dt"] * 1000)
        yield
    return round(sorted(ft)[len(ft) // 2], 3)


def main():
    yield from wait(10)
    cmd("showhud 0")
    cmd("r.LandscapeLOD0DistributionScale 3")
    cmd("r.StaticMeshLODDistanceScale 0.35")
    pawn = ue.GameplayStatics.get_player_pawn(world(), 0)
    if pawn:
        pawn.set_actor_hidden_in_game(True)
        pawn.set_actor_enable_collision(False)
    cams = actors(ue.CameraActor)
    if not cams:
        raise RuntimeError("no camera")
    G["cam"] = cams[0]
    G["cam"].root_component.set_mobility(ue.ComponentMobility.MOVABLE)
    lands = actors(ue.Landscape) or actors(ue.LandscapeProxy)
    G["land"] = lands[0]
    mat = G["land"].get_editor_property("landscape_material")
    note("landscape=" + (mat.get_path_name() if mat else "none"))
    try:
        note("dynamic=" + str(G["land"].get_editor_property("use_dynamic_material_instance")))
    except Exception as err:
        note("dynamic unreadable " + str(err))
    ue.GameplayStatics.get_player_controller(world(), 0).set_view_target_with_blend(G["cam"], 0.0)
    life = actors(ue.AquaticLifeManager)
    if life:
        note(str(life[0].get_stats()))
    boats = [a for a in actors(ue.Actor) if "Rowboat" in a.get_class().get_name()]
    if boats:
        note("boat z=%.1f" % boats[0].get_actor_location().z)

    looks = [spec["name"] for spec in LOOKS]
    folder = "capture"
    if TAG == "combined":
        looks = ["Proto13Combined"]
        folder = "combined"
    if TAG == "rocks":
        looks = ["RestrainedRocks"]
        folder = "rocks"
    if TAG == "nobubble":
        looks = ["RestrainedNoBubble"]
        folder = "nobubble"
    if TAG == "originalrocks":
        looks = ["OriginalRocks"]
        folder = "originalrocks"
    if TAG == "perf":
        looks = ["Combined", "Hybrid"]

    perf = {}
    for look in looks:
        if LOOK_ONLY and look not in LOOK_ONLY:
            continue
        apply_look(look)
        yield from wait(1.0)
        if TAG == "perf":
            cmd("t.MaxFPS 0")
            cmd("r.VSync 0")
            aim(V(*VIEWS[0]["eye"]) * 100, V(*VIEWS[0]["target"]) * 100, VIEWS[0]["fov"])
            beach = yield from measure()
            aim(V(*VIEWS[2]["eye"]) * 100, V(*VIEWS[2]["target"]) * 100, VIEWS[2]["fov"])
            floor = yield from measure()
            perf[look] = dict(beach=beach, forest=floor)
            note("perf " + look + " " + json.dumps(perf[look]))
        else:
            yield from capture_views(look + "_", folder)
    if TAG == "perf":
        (SAVED / "perf.json").write_text(json.dumps(perf, indent=1))
        apply_look("Combined")


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / (TAG + ".txt")).write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.log("GROUND13_2 capture done")
    cmd("quit")


def tick(dt):
    G["dt"] = dt
    try:
        if time.monotonic() - G["t0"] > 1800:
            raise TimeoutError("capture timed out")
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

"""Before/after captures from identical viewpoints. Moves one camera at runtime; never saves."""
import math
import json
import os
import time
import traceback
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype08"
TAG = os.environ.get("ROOTS08_TAG", "after")
MAP = {"before": "/Game/IslandStyle/Prototype07/L_ShelteredIsle_GroundIntegration",
       "after": "/Game/IslandStyle/Prototype08/L_ShelteredIsle_RootIntegration"}[TAG]
OUT = SAVED / "captures" / TAG
LOG = SAVED / ("capture_" + TAG + ".txt")
CAMS = {c["name"]: c for c in json.loads((SAVED / "views.json").read_text())}
VIEWS = tuple(os.environ["ROOTS08_VIEWS"].split(",")) if os.environ.get("ROOTS08_VIEWS") else tuple(CAMS)
WORLD = None
state = {
    "handle": None,
    "start": time.monotonic(),
    "done": False,
    "notes": [],
    "phase": "warmup",
    "wait_until": 0.0,
    "index": 0,
    "shot_name": "",
}


def log(msg):
    ue.log("ROOTS08 " + str(msg))
    state["notes"].append(str(msg))


def world():
    return WORLD or ue.find_object(None, MAP + "." + MAP.rsplit("/", 1)[1])


def cameras():
    found = {}
    for actor in ue.GameplayStatics.get_all_actors_of_class(world(), ue.CameraActor):
        found[actor.get_actor_label()] = actor
    return found


def hide_pawn():
    pawn = ue.GameplayStatics.get_player_pawn(world(), 0)
    if pawn:
        pawn.set_actor_hidden_in_game(True)
        pawn.set_actor_enable_collision(False)


def shot(name):
    path = OUT / name
    if path.exists():
        path.unlink()
    command = "HighResShot 1600x900 filename=" + path.as_posix()
    ue.SystemLibrary.execute_console_command(world(), command)
    log("shot " + path.as_posix())
    return path


def finish():
    if state["done"]:
        return
    state["done"] = True
    if state["handle"] is not None:
        ue.unregister_slate_post_tick_callback(state["handle"])
    LOG.write_text("\n".join(state["notes"]) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    log("ROOTS08 CAPTURE DONE")
    ue.SystemLibrary.execute_console_command(world(), "quit")


def tick(_dt):
    try:
        now = time.monotonic()
        if now - state["start"] > 900:
            raise TimeoutError("roots 08 capture timed out")
        if state["wait_until"] and now < state["wait_until"]:
            if state["phase"] == "settle" and state["wait_until"] - now < 1.8:
                state.setdefault("dt", []).append(_dt)
            return
        if state["phase"] == "warmup":
            if now - state["start"] < 10.0:
                return
            OUT.mkdir(parents=True, exist_ok=True)
            hide_pawn()
            ue.SystemLibrary.execute_console_command(world(), "showhud 0")
            ue.SystemLibrary.execute_console_command(world(), "r.LandscapeLOD0DistributionScale 3")
            ue.SystemLibrary.execute_console_command(world(), "r.StaticMeshLODDistanceScale 0.35")
            comps = [c for a in ue.GameplayStatics.get_all_actors_of_class(world(), ue.InstancedFoliageActor)
                     for c in a.get_components_by_class(ue.InstancedStaticMeshComponent)]
            log("foliage components={0} instances={1}".format(len(comps), sum(c.get_instance_count() for c in comps)))
            state["cam"] = cameras()["RockDetail"]
            state["cam"].root_component.set_mobility(ue.ComponentMobility.MOVABLE)
            state["phase"] = "aim"
            return
        if state["phase"] == "aim":
            if state["index"] >= len(VIEWS):
                finish()
                return
            view = VIEWS[state["index"]]
            camera = state["cam"]
            c = CAMS[view]
            e, t = c["eye"], c["target"]
            dx, dy, dz = (t[i] - e[i] for i in range(3))
            rot = ue.Rotator(roll=0.0, pitch=math.degrees(math.atan2(dz, math.hypot(dx, dy))), yaw=math.degrees(math.atan2(dy, dx)))
            camera.set_actor_location_and_rotation(ue.Vector(*(v * 100 for v in e)), rot, False, True)
            camera.camera_component.set_field_of_view(c["fov"])
            # Inspection-only toggles; the map is never saved.
            for cls, key in ((ue.LandscapeProxy, "no_ground"), (ue.InstancedFoliageActor, "no_grass")):
                for a in ue.GameplayStatics.get_all_actors_of_class(world(), cls):
                    a.set_actor_hidden_in_game(bool(c.get(key)))
            if "meshes" not in state:
                state["meshes"] = [a for a in ue.GameplayStatics.get_all_actors_of_class(world(), ue.StaticMeshActor)]
            solo = c.get("solo")
            for a in state["meshes"]:
                a.set_actor_hidden_in_game(bool(solo) and a.get_actor_label() != solo)
            # Even lighting for the per-tree inspection views.
            ue.SystemLibrary.execute_console_command(world(), "ShowFlag.DynamicShadows " + ("0" if c.get("flat") else "2"))
            pc = ue.GameplayStatics.get_player_controller(world(), 0)
            pc.set_view_target_with_blend(camera, 0.0)
            hide_pawn()
            state["shot_name"] = view + ".png"
            state["phase"] = "settle"
            state["wait_until"] = now + 2.5
            return
        if state["phase"] == "settle":
            dt = state.pop("dt", [])
            if dt:
                log("frametime {0} {1:.2f} ms".format(state["shot_name"], 1000 * sorted(dt)[len(dt) // 2]))
            shot(state["shot_name"])
            state["phase"] = "wait_file"
            state["wait_until"] = now + 0.8
            state["file_deadline"] = now + 20.0
            return
        if state["phase"] == "wait_file":
            path = OUT / state["shot_name"]
            if path.exists() and path.stat().st_size > 1000:
                log("wrote " + str(path) + " bytes=" + str(path.stat().st_size))
                state["index"] += 1
                state["phase"] = "aim"
                return
            if now > state.get("file_deadline", now):
                raise RuntimeError("HighResShot did not write " + str(path))
            return
    except Exception:
        ue.log_error(traceback.format_exc())
        log("ERROR " + traceback.format_exc())
        finish()


ue.EditorPythonScripting.set_keep_python_script_alive(True)
state["handle"] = ue.register_slate_post_tick_callback(tick)
log("ROOTS08 CAPTURE START")

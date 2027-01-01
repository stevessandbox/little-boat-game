"""Orbit a frozen Prototype 16 crab and record shadow visibility. Does not save maps."""
import json
import math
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


def shot(name):
    path = SAVED / "captures" / "audit" / (name + ".png")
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


def manager():
    found = actors(ue.LandWildlifeManager)
    if not found:
        raise RuntimeError("missing LandWildlifeManager")
    return found[0]


def freeze(paused):
    manager().set_paused(paused)
    cmd("r.Water.OverrideWavesTime 8.0" if paused else "r.Water.OverrideWavesTime -1")


def run():
    yield from wait(2.0)
    pc = ue.GameplayStatics.get_player_controller(world(), 0)
    cams = actors(ue.CameraActor)
    G["cam"] = cams[0]
    pc.set_view_target_with_blend(G["cam"], 0)
    dist = actors(ue.LandDisturbanceActor)
    if dist:
        dist[0].set_editor_property("auto_start", False)
        dist[0].stop_pass()
        dist[0].set_actor_hidden_in_game(True)
    cmd("r.SetRes 1600x900")
    cmd("r.Streaming.FullyLoadUsedTextures 1")
    yield from wait(3.0)
    freeze(True)
    yield from wait(1.0)

    mgr = manager()
    animal = mgr.get_animal(0)
    target = animal.location
    note("animal0 " + json.dumps({"x": target.x, "y": target.y, "z": target.z}))

    # Dump cutout rigs if present.
    rigs = []
    for actor in actors(ue.Actor):
        if actor.get_class().get_name() == "CrabCutoutRig":
            loc = actor.get_actor_location()
            rot = actor.get_actor_rotation()
            comps = actor.get_components_by_class(ue.StaticMeshComponent)
            row = {
                "label": actor.get_actor_label(),
                "loc": [round(loc.x, 2), round(loc.y, 2), round(loc.z, 2)],
                "yaw": round(rot.yaw, 2),
                "comps": [],
            }
            for comp in comps:
                cl = comp.get_world_location()
                cr = comp.get_world_rotation()
                cs = comp.get_world_scale()
                origin, extent = actor.get_actor_bounds(False)
                row["comps"].append({
                    "name": comp.get_name(),
                    "loc": [round(cl.x, 2), round(cl.y, 2), round(cl.z, 2)],
                    "rot": [round(cr.pitch, 2), round(cr.yaw, 2), round(cr.roll, 2)],
                    "scale": [round(cs.x, 3), round(cs.y, 3), round(cs.z, 3)],
                    "visible": bool(comp.is_visible()),
                    "hidden": bool(comp.get_editor_property("hidden_in_game")) if hasattr(comp, "get_editor_property") else None,
                })
            try:
                ground = mgr.get_ground_height(loc)
                row["ground"] = round(ground, 2)
                row["dz"] = round(loc.z - ground, 2)
            except Exception as exc:
                row["ground_err"] = str(exc)
            try:
                start = ue.Vector(loc.x, loc.y, loc.z + 80.0)
                end = ue.Vector(loc.x, loc.y, loc.z - 80.0)
                hit = ue.SystemLibrary.line_trace_single(
                    world(), start, end, ue.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [],
                    ue.DrawDebugTrace.NONE, True,
                )
                if hit:
                    row["trace_z"] = round(hit.to_tuple()[4].z, 2) if hasattr(hit, "to_tuple") else str(hit)
            except Exception as exc:
                row["trace_err"] = str(exc)
            rigs.append(row)
    (SAVED / "audit_rigs.json").write_text(json.dumps(rigs, indent=1), encoding="utf-8")
    note("rigs " + str(len(rigs)))

    radius = 220.0
    height = 90.0
    for i, yaw_deg in enumerate((0, 45, 90, 135, 180, 225, 270, 315)):
        yaw = math.radians(yaw_deg)
        eye = ue.Vector(target.x + math.cos(yaw) * radius, target.y + math.sin(yaw) * radius, target.z + height)
        look = ue.Rotator(0.0, 0.0, 0.0)
        dx, dy, dz = target.x - eye.x, target.y - eye.y, (target.z + 18.0) - eye.z
        look.yaw = math.degrees(math.atan2(dy, dx))
        look.pitch = math.degrees(math.atan2(dz, math.sqrt(dx * dx + dy * dy)))
        G["cam"].set_actor_location_and_rotation(eye, look, False, True)
        G["cam"].camera_component.set_field_of_view(50.0)
        pc.set_view_target_with_blend(G["cam"], 0)
        yield from wait(0.7)
        yield from shot("shadow_orbit_%d" % yaw_deg)
        note("orbit %d" % yaw_deg)

    freeze(False)
    note("audit done")


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / "audit_shadow.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.log("LIFE16 audit done")
    cmd("quit")


def tick(_dt):
    try:
        if time.monotonic() - G["t0"] > 240:
            raise TimeoutError("shadow audit timed out")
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

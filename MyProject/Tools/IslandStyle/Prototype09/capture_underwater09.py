"""Captures from fixed viewpoints. Moves one camera at runtime and never saves.
Diagnose views toggle render features for the session only."""
import json
import math
import os
import time
import traceback
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype09"
TAG = os.environ.get("UW09_TAG", "after")
MAP = "/Game/IslandStyle/Prototype09/L_ShelteredIsle_UnderwaterLife" if TAG == "after" else "/Game/IslandStyle/Prototype08/L_ShelteredIsle_RootIntegration"
OUT = SAVED / "captures" / TAG
LOG = SAVED / ("capture_" + TAG + ".txt")
CAMS = {c["name"]: c for c in json.loads((SAVED / ("diagnose.json" if TAG == "diagnose" else "views.json")).read_text())}
VIEWS = tuple(os.environ["UW09_VIEWS"].split(",")) if os.environ.get("UW09_VIEWS") else tuple(CAMS)
st = dict(start=time.monotonic(), phase="warmup", until=0.0, i=0, notes=[], reset=[], dt=[])


def world():
    return ue.find_object(None, MAP + "." + MAP.rsplit("/", 1)[1])


def cmd(c):
    ue.SystemLibrary.execute_console_command(world(), c)


def actors(cls):
    return ue.GameplayStatics.get_all_actors_of_class(world(), cls)


def finish():
    ue.unregister_slate_post_tick_callback(st["h"])
    LOG.write_text("\n".join(st["notes"]) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.log("UW09 capture done")
    cmd("quit")


def hide_pawn():
    p = ue.GameplayStatics.get_player_pawn(world(), 0)
    if p:
        p.set_actor_hidden_in_game(True)
        p.set_actor_enable_collision(False)


def tick(dt):
    try:
        now = time.monotonic()
        if now - st["start"] > 900:
            raise TimeoutError("capture timed out")
        if now < st["until"]:
            if st["phase"] == "settle" and st["until"] - now < 2.0:
                st["dt"].append(dt)
            return
        if st["phase"] == "warmup":
            if now - st["start"] < 10:
                return
            OUT.mkdir(parents=True, exist_ok=True)
            cmd("r.LandscapeLOD0DistributionScale 3")
            cmd("r.StaticMeshLODDistanceScale 0.35")
            comps = [c for a in actors(ue.InstancedFoliageActor) for c in a.get_components_by_class(ue.InstancedStaticMeshComponent)]
            st["notes"].append(f"foliage components={len(comps)} instances={sum(c.get_instance_count() for c in comps)}")
            fx = actors(ue.NiagaraActor)
            st["notes"].append(f"niagara actors={len(fx)} active={sum(a.niagara_component.is_active() for a in fx)}")
            w = actors(ue.WaterBody)[0].get_water_body_component()
            for a in actors(ue.Actor):
                if "Rowboat" in a.get_class().get_name():
                    st["notes"].append(f"boat z={a.get_actor_location().z:.1f} buoyancy={bool(a.get_component_by_class(ue.BuoyancyComponent))}")
            for x, y in ((-1600, 4000), (-6200, -4400), (0, 15000)):
                st["notes"].append(f"depth {x},{y} = {w.get_water_surface_info_at_location(ue.Vector(x, y, 0), True)[3]:.1f}")
            st["cam"] = [a for a in actors(ue.CameraActor) if a.get_actor_label() == "RockDetail"][0]
            st["cam"].root_component.set_mobility(ue.ComponentMobility.MOVABLE)
            st["phase"] = "aim"
        elif st["phase"] == "aim":
            for r in st["reset"]:
                cmd(r)
            st["reset"] = []
            if st["i"] >= len(VIEWS):
                finish()
                return
            v = CAMS[VIEWS[st["i"]]]
            for k, val in v.get("cvars", {}).items():
                old = ue.SystemLibrary.get_console_variable_float_value(k)
                st["notes"].append(f"{k} default {old}")
                st["reset"].append(f"{k} {old:g}")
                cmd(f"{k} {val}")
            for c, r in v.get("cmds", []):
                cmd(c)
                st["reset"].append(r)
            hide = tuple(v.get("hide", ()))
            for a in actors(ue.StaticMeshActor):
                m = a.static_mesh_component.static_mesh
                a.set_actor_hidden_in_game(bool(hide) and m is not None and m.get_name().startswith(hide))
            for a in actors(ue.LandscapeProxy):
                a.set_actor_hidden_in_game(bool(v.get("no_ground")))
            for a in actors(ue.InstancedFoliageActor):
                a.set_actor_hidden_in_game(bool(v.get("no_grass")))
            e, t = v["eye"], v["target"]
            dx, dy, dz = (t[i] - e[i] for i in range(3))
            rot = ue.Rotator(roll=0.0, pitch=math.degrees(math.atan2(dz, math.hypot(dx, dy))), yaw=math.degrees(math.atan2(dy, dx)))
            st["cam"].set_actor_location_and_rotation(ue.Vector(*(q * 100 for q in e)), rot, False, True)
            st["cam"].camera_component.set_field_of_view(v["fov"])
            ue.GameplayStatics.get_player_controller(world(), 0).set_view_target_with_blend(st["cam"], 0.0)
            hide_pawn()
            st["phase"], st["until"], st["dt"] = "settle", now + 3.0, []
        elif st["phase"] == "settle":
            n = VIEWS[st["i"]]
            if st["dt"]:
                st["notes"].append(f"frametime {n} {1000 * sorted(st['dt'])[len(st['dt']) // 2]:.2f} ms")
            st["path"] = OUT / (n + ".png")
            if st["path"].exists():
                st["path"].unlink()
            cmd("HighResShot 1600x900 filename=" + st["path"].as_posix())
            st["phase"], st["until"], st["dead"] = "wait", now + 0.8, now + 20
        elif st["phase"] == "wait":
            if st["path"].exists() and st["path"].stat().st_size > 1000:
                st["i"] += 1
                st["phase"] = "aim"
            elif now > st["dead"]:
                raise RuntimeError("no screenshot " + str(st["path"]))
    except Exception:
        ue.log_error(traceback.format_exc())
        st["notes"].append("ERROR " + traceback.format_exc())
        finish()


ue.EditorPythonScripting.set_keep_python_script_alive(True)
st["h"] = ue.register_slate_post_tick_callback(tick)

"""Diagnose Prototype 17 crab grounding against vegetation. Runtime only. Does not save maps."""
import json
import math
import time
import traceback
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype17"
MAP = "/Game/IslandStyle/Prototype17/L_WildlifeLab"
notes = []
G = {}

SOFT_KEYS = (
    "Grass", "Plant", "Flower", "Fern", "Bush", "Broadleaf", "Banana",
    "Reed", "Vine", "Hibiscus", "Creeper", "Litter", "Moss", "Weed",
)
HARD_KEYS = ("Rock", "Boulder", "Pebble", "Cliff", "CoastFormation", "Arch", "Mesa", "Tree", "Palm", "Root")


def world():
    return ue.find_object(None, MAP + "." + MAP.rsplit("/", 1)[1])


def cmd(c):
    ue.SystemLibrary.execute_console_command(world(), c)


def actors(cls):
    return ue.GameplayStatics.get_all_actors_of_class(world(), cls)


def note(s):
    notes.append(str(s))
    ue.log("LIFE17 " + str(s))


def wait(sec):
    end = time.monotonic() + sec
    while time.monotonic() < end:
        yield


def manager():
    found = actors(ue.LandWildlifeManager)
    if not found:
        raise RuntimeError("missing LandWildlifeManager")
    return found[0]


def hit_info(hit):
    if not hit:
        return None
    info = {"z": None, "actor": None, "label": None, "comp": None, "mesh": None, "kind": "other"}
    try:
        t = hit.to_tuple()
        info["z"] = float(t[4].z)
        actor = t[9] if len(t) > 9 else None
        comp = t[10] if len(t) > 10 else None
    except Exception:
        actor = None
        comp = None
        try:
            info["z"] = float(hit.impact_point.z)
        except Exception:
            return None
        try:
            actor = hit.get_actor()
        except Exception:
            actor = None
    if actor:
        try:
            info["actor"] = actor.get_class().get_name()
        except Exception:
            info["actor"] = str(actor)
        try:
            info["label"] = actor.get_actor_label()
        except Exception:
            info["label"] = None
    if comp:
        try:
            info["comp"] = comp.get_class().get_name()
        except Exception:
            info["comp"] = str(comp)
        try:
            mesh = comp.get_editor_property("static_mesh")
            if mesh:
                info["mesh"] = mesh.get_name()
        except Exception:
            pass
    blob = " ".join(str(v) for v in (info["actor"], info["label"], info["comp"], info["mesh"]) if v)
    if any(k in blob for k in SOFT_KEYS) or "Foliage" in blob:
        info["kind"] = "soft"
    elif any(k in blob for k in HARD_KEYS):
        info["kind"] = "hard"
    elif "Landscape" in blob:
        info["kind"] = "landscape"
    return info


def trace(x, y, ignore=None, z_hint=200.0):
    hit = ue.SystemLibrary.line_trace_single(
        world(),
        ue.Vector(x, y, z_hint + 800.0),
        ue.Vector(x, y, z_hint - 800.0),
        ue.TraceTypeQuery.TRACE_TYPE_QUERY1,
        True,
        ignore or [],
        ue.DrawDebugTrace.NONE,
        True,
    )
    return hit_info(hit)


def vegetation_actors():
    soft = []
    hard = []
    foliage = list(actors(ue.InstancedFoliageActor))
    for actor in actors(ue.StaticMeshActor):
        try:
            mesh = actor.static_mesh_component.static_mesh
            name = mesh.get_name() if mesh else actor.get_actor_label()
        except Exception:
            name = actor.get_actor_label()
        blob = name + " " + actor.get_actor_label()
        if any(k in blob for k in SOFT_KEYS):
            soft.append(actor)
        elif any(k in blob for k in HARD_KEYS):
            hard.append(actor)
    return foliage, soft, hard


def inventory():
    foliage_rows = []
    for actor in actors(ue.InstancedFoliageActor):
        for comp in actor.get_components_by_class(ue.InstancedStaticMeshComponent):
            mesh = None
            try:
                mesh = comp.static_mesh.get_name() if comp.static_mesh else None
            except Exception:
                mesh = None
            foliage_rows.append(
                {
                    "mesh": mesh,
                    "n": int(comp.get_instance_count()),
                    "collision": str(comp.get_collision_enabled()),
                    "wpo": bool(comp.get_editor_property("evaluate_world_position_offset")),
                }
            )
    plants = []
    for actor in actors(ue.StaticMeshActor):
        try:
            mesh = actor.static_mesh_component.static_mesh
            name = mesh.get_name() if mesh else ""
        except Exception:
            continue
        if not any(k in name for k in SOFT_KEYS + ("Tree", "Palm")):
            continue
        origin, extent = actor.get_actor_bounds(True)
        plants.append(
            {
                "label": actor.get_actor_label(),
                "mesh": name,
                "collision": str(actor.static_mesh_component.get_collision_enabled()),
                "x": round(float(origin.x), 1),
                "y": round(float(origin.y), 1),
                "z": round(float(origin.z), 1),
                "ez": round(float(extent.z), 1),
                "top": round(float(origin.z + extent.z), 1),
            }
        )
    return {"foliage": foliage_rows, "plants": plants}


def classify_trace_pair(x, y, ignore):
    first = trace(x, y)
    ground = trace(x, y, ignore)
    return first, ground


def sample_animals(ignore):
    mgr = manager()
    rows = []
    for i in range(mgr.get_animal_count()):
        a = mgr.get_animal(i)
        loc = a.location
        ground_z = float(mgr.get_ground_height(loc))
        first, land = classify_trace_pair(loc.x, loc.y, ignore)
        rows.append(
            {
                "i": i,
                "state": str(a.state),
                "speed": round(float(a.speed), 3),
                "x": round(float(loc.x), 2),
                "y": round(float(loc.y), 2),
                "z": round(float(loc.z), 3),
                "ground_z": round(ground_z, 3),
                "walkable": bool(mgr.is_walkable(loc)),
                "first": first,
                "ground": land,
                "z_minus_ground_trace": None if not land or land["z"] is None else round(float(loc.z) - land["z"], 3),
                "groundz_minus_first": None if not first or first["z"] is None else round(ground_z - first["z"], 3),
            }
        )
    return rows


def habitat_scan(ignore):
    mgr = manager()
    rows = []
    elevated = []
    soft_hits = []
    for x in range(-3400, -400, 50):
        for y in range(1100, 2500, 50):
            loc = ue.Vector(float(x), float(y), 0.0)
            walk = bool(mgr.is_walkable(loc))
            gz = float(mgr.get_ground_height(loc))
            first, land = classify_trace_pair(float(x), float(y), ignore)
            row = {
                "x": x,
                "y": y,
                "walkable": walk,
                "ground_z": round(gz, 3),
                "first": first,
                "ground": land,
            }
            rows.append(row)
            if first and first.get("kind") == "soft":
                soft_hits.append(row)
            if land and land.get("z") is not None and gz - land["z"] > 4.0:
                elevated.append(row)
    return {
        "samples": len(rows),
        "soft_hits": len(soft_hits),
        "elevated_groundz": len(elevated),
        "soft_examples": soft_hits[:24],
        "elevated_examples": elevated[:24],
        "walkable_soft": sum(1 for r in soft_hits if r["walkable"]),
        "unwalkable_soft": sum(1 for r in soft_hits if not r["walkable"]),
    }


def look_at(loc):
    eye = ue.Vector(loc.x + 110.0, loc.y - 140.0, loc.z + 55.0)
    rot = ue.MathLibrary.find_look_at_rotation(eye, ue.Vector(loc.x, loc.y, loc.z + 12.0))
    G["cam"].set_actor_location_and_rotation(eye, rot, False, True)
    G["cam"].camera_component.set_field_of_view(50.0)
    pc = ue.GameplayStatics.get_player_controller(world(), 0)
    pc.set_view_target_with_blend(G["cam"], 0)


def shot(name):
    path = SAVED / "captures" / "foliage" / (name + ".png")
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    cmd("HighResShot 1600x900 filename=" + path.as_posix())
    end = time.monotonic() + 20
    yield from wait(0.45)
    while not (path.exists() and path.stat().st_size > 1000):
        if time.monotonic() > end:
            raise RuntimeError("no screenshot " + name)
        yield


def setup():
    yield from wait(2.0)
    pc = ue.GameplayStatics.get_player_controller(world(), 0)
    cams = actors(ue.CameraActor)
    if not cams:
        raise RuntimeError("no cameras")
    G["cam"] = cams[0]
    pc.set_view_target_with_blend(G["cam"], 0)
    dist = actors(ue.LandDisturbanceActor)
    if dist:
        dist[0].set_editor_property("auto_start", False)
        dist[0].stop_pass()
        dist[0].set_actor_hidden_in_game(True)
    cmd("r.SetRes 1600x900")
    cmd("r.ScreenPercentage 100")
    cmd("r.AntiAliasingMethod 4")
    yield from wait(3.0)
    note("setup foliage")


def run():
    yield from setup()
    foliage, soft, hard = vegetation_actors()
    ignore = foliage + soft
    report = {
        "inventory": inventory(),
        "soft_actors": len(soft),
        "hard_actors": len(hard),
        "foliage_actors": len(foliage),
        "habitat": habitat_scan(ignore),
        "frames": [],
        "climbs": [],
    }
    note(
        "inventory foliage=%d plants=%d soft_actors=%d"
        % (len(report["inventory"]["foliage"]), len(report["inventory"]["plants"]), len(soft))
    )
    note(
        "habitat samples=%d soft_hits=%d elevated=%d walkable_soft=%d"
        % (
            report["habitat"]["samples"],
            report["habitat"]["soft_hits"],
            report["habitat"]["elevated_groundz"],
            report["habitat"]["walkable_soft"],
        )
    )

    shots = 0
    end = time.monotonic() + 16.0
    while time.monotonic() < end:
        rows = sample_animals(ignore)
        report["frames"].append({"t": round(time.monotonic() - G["t0"], 3), "animals": rows})
        for row in rows:
            climb = row.get("z_minus_ground_trace")
            first = row.get("first") or {}
            if climb is not None and climb > 4.0:
                report["climbs"].append(row)
                if shots < 6:
                    look_at(ue.Vector(row["x"], row["y"], row["z"]))
                    yield from wait(0.08)
                    yield from shot("climb_%02d_i%d" % (shots, row["i"]))
                    shots += 1
                    note("climb shot i=%d dz=%.2f first=%s" % (row["i"], climb, first.get("mesh") or first.get("label")))
                    break
            elif first.get("kind") == "soft" and shots < 6 and row["speed"] > 8.0:
                look_at(ue.Vector(row["x"], row["y"], row["z"]))
                yield from wait(0.08)
                yield from shot("soft_%02d_i%d" % (shots, row["i"]))
                shots += 1
                note("soft shot i=%d mesh=%s" % (row["i"], first.get("mesh")))
                break
        yield

    if shots < 2:
        mgr = manager()
        a = mgr.get_animal(0)
        look_at(a.location)
        yield from wait(0.1)
        yield from shot("fallback_00")

    (SAVED / "foliage_diag.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    note("climbs %d frames %d" % (len(report["climbs"]), len(report["frames"])))
    note("foliage diagnose done")


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / "foliage.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.log("LIFE17 capture done")
    cmd("quit")


def tick(_dt):
    try:
        if time.monotonic() - G["t0"] > 600:
            raise TimeoutError("foliage diagnose timed out")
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

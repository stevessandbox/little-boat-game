"""Scan Prototype 17 crab habitat for vegetation ground hits. Runtime only."""
import json
import time
import traceback
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype17"
MAP = "/Game/IslandStyle/Prototype17/L_WildlifeLab"
notes = []
G = {}
PLACEMENTS = [
    ("WestSand", -2600.0, 1400.0, 620.0),
    ("MidSand", -1800.0, 1600.0, 640.0),
    ("EastSand", -1000.0, 1800.0, 560.0),
    ("RockyShore", -3000.0, 1900.0, 520.0),
    ("TideLine", -2000.0, 2200.0, 540.0),
]
SOFT = ("Grass", "Plant", "Flower", "Fern", "Bush", "Broadleaf", "Banana", "Reed", "Vine", "Hibiscus")
TREE = ("Tree", "Palm")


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
    info = {"z": None, "label": None, "mesh": None, "kind": "other"}
    try:
        t = hit.to_tuple()
        info["z"] = float(t[4].z)
        actor = t[9] if len(t) > 9 else None
        comp = t[10] if len(t) > 10 else None
    except Exception:
        try:
            info["z"] = float(hit.impact_point.z)
            actor = hit.get_actor()
            comp = None
        except Exception:
            return None
    blob = ""
    if actor:
        try:
            info["label"] = actor.get_actor_label()
            blob += " " + actor.get_class().get_name() + " " + info["label"]
        except Exception:
            pass
    if comp:
        try:
            mesh = comp.get_editor_property("static_mesh")
            if mesh:
                info["mesh"] = mesh.get_name()
                blob += " " + info["mesh"]
        except Exception:
            pass
        blob += " " + comp.get_class().get_name()
    if any(k in blob for k in TREE):
        info["kind"] = "tree"
    elif any(k in blob for k in SOFT) or "Foliage" in blob:
        info["kind"] = "soft"
    elif "Landscape" in blob:
        info["kind"] = "landscape"
    elif any(k in blob for k in ("Rock", "Boulder", "Pebble", "Cliff")):
        info["kind"] = "rock"
    return info


def trace(x, y, ignore=None):
    hit = ue.SystemLibrary.line_trace_single(
        world(),
        ue.Vector(x, y, 1200.0),
        ue.Vector(x, y, -400.0),
        ue.TraceTypeQuery.TRACE_TYPE_QUERY1,
        True,
        ignore or [],
        ue.DrawDebugTrace.NONE,
        True,
    )
    return hit_info(hit)


def ignore_soft():
    ignore = list(actors(ue.InstancedFoliageActor))
    plants = []
    for actor in actors(ue.StaticMeshActor):
        try:
            mesh = actor.static_mesh_component.static_mesh
            name = mesh.get_name() if mesh else ""
        except Exception:
            continue
        if any(k in name for k in TREE):
            continue
        if any(k in name for k in SOFT):
            ignore.append(actor)
            origin, extent = actor.get_actor_bounds(False)
            plants.append(
                {
                    "label": actor.get_actor_label(),
                    "mesh": name,
                    "x": float(origin.x),
                    "y": float(origin.y),
                    "top": float(origin.z + extent.z),
                    "ez": float(extent.z),
                }
            )
    return ignore, plants


def in_habitat(x, y):
    for name, cx, cy, r in PLACEMENTS:
        if (x - cx) ** 2 + (y - cy) ** 2 <= (r + 80.0) ** 2:
            return name
    return None


def grass_near_habitat():
    rows = []
    for actor in actors(ue.InstancedFoliageActor):
        for comp in actor.get_components_by_class(ue.InstancedStaticMeshComponent):
            mesh = comp.static_mesh.get_name() if comp.static_mesh else ""
            if "Grass" not in mesh and "Plant" not in mesh and "Flower" not in mesh:
                continue
            n = min(int(comp.get_instance_count()), 4000)
            hits = 0
            samples = []
            step = max(1, n // 250)
            for i in range(0, n, step):
                try:
                    xf = comp.get_instance_transform(i, True)
                    loc = xf.translation
                except Exception:
                    try:
                        loc = comp.get_instance_transform(i, world_space=True).translation
                    except Exception:
                        continue
                home = in_habitat(loc.x, loc.y)
                if not home:
                    continue
                hits += 1
                if len(samples) < 8:
                    samples.append({"x": round(float(loc.x), 1), "y": round(float(loc.y), 1), "z": round(float(loc.z), 1), "home": home})
            rows.append({"mesh": mesh, "instances": int(comp.get_instance_count()), "habitat_hits_est": hits, "samples": samples, "collision": str(comp.get_collision_enabled())})
    return rows


def scan():
    mgr = manager()
    ignore, plants = ignore_soft()
    habitat_plants = [p for p in plants if in_habitat(p["x"], p["y"])]
    rows = []
    veg = []
    walk_veg = []
    for name, cx, cy, radius in PLACEMENTS:
        x = cx - radius
        while x <= cx + radius:
            y = cy - radius
            while y <= cy + radius:
                if (x - cx) ** 2 + (y - cy) ** 2 <= radius ** 2:
                    loc = ue.Vector(x, y, 0.0)
                    walk = bool(mgr.is_walkable(loc))
                    gz = float(mgr.get_ground_height(loc))
                    first = trace(x, y)
                    ground = trace(x, y, ignore)
                    row = {
                        "home": name,
                        "x": round(x, 1),
                        "y": round(y, 1),
                        "walkable": walk,
                        "ground_z": round(gz, 3),
                        "first": first,
                        "ground": ground,
                        "lift": None if not ground or ground.get("z") is None else round(gz - ground["z"], 3),
                    }
                    rows.append(row)
                    if first and first.get("kind") in ("soft", "tree"):
                        veg.append(row)
                        if walk:
                            walk_veg.append(row)
                y += 50.0
            x += 50.0
    # interpolation transect onto first walkable vegetation cell
    transect = []
    if walk_veg:
        target = walk_veg[0]
        x0 = target["x"] - 120.0
        for i in range(25):
            x = x0 + i * 10.0
            y = target["y"]
            loc = ue.Vector(x, y, 0.0)
            ground = trace(x, y, ignore)
            transect.append(
                {
                    "x": round(x, 1),
                    "y": round(y, 1),
                    "walkable": bool(mgr.is_walkable(loc)),
                    "ground_z": round(float(mgr.get_ground_height(loc)), 3),
                    "trace_z": None if not ground else ground.get("z"),
                    "first": trace(x, y),
                }
            )
    return {
        "samples": len(rows),
        "veg_hits": len(veg),
        "walkable_veg": len(walk_veg),
        "habitat_plants": habitat_plants,
        "grass": grass_near_habitat(),
        "walk_veg_examples": walk_veg[:20],
        "veg_examples": veg[:20],
        "transect": transect,
        "max_walk_lift": max((r["lift"] or 0.0) for r in walk_veg) if walk_veg else 0.0,
    }


def setup():
    yield from wait(4.0)
    dist = actors(ue.LandDisturbanceActor)
    if dist:
        dist[0].set_editor_property("auto_start", False)
        dist[0].stop_pass()
    note("setup foliage scan")


def run():
    yield from setup()
    report = scan()
    (SAVED / "foliage_scan.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    note(
        "scan samples=%d veg=%d walk_veg=%d plants=%d max_lift=%.2f"
        % (report["samples"], report["veg_hits"], report["walkable_veg"], len(report["habitat_plants"]), report["max_walk_lift"])
    )
    note("foliage scan done")


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / "foliage_scan.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.log("LIFE17 capture done")
    cmd("quit")


def tick(_dt):
    try:
        if time.monotonic() - G["t0"] > 300:
            raise TimeoutError("foliage scan timed out")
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

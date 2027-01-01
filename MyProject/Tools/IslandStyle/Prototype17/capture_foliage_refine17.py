"""Capture Prototype 17 foliage reaction comparisons. Runtime only. Does not save maps."""
import json
import math
import os
import time
import traceback
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype17"
MAP = "/Game/IslandStyle/Prototype17/L_WildlifeLab"
PHASE = os.environ.get("LIFE17_PHASE", "before")
ONLY = os.environ.get("LIFE17_ONLY", "").strip()
notes = []
G = {}
PLACEMENTS = [
    ("WestSand", -2600.0, 1400.0, 620.0),
    ("MidSand", -1800.0, 1600.0, 640.0),
    ("EastSand", -1000.0, 1800.0, 560.0),
    ("RockyShore", -3000.0, 1900.0, 520.0),
    ("TideLine", -2000.0, 2200.0, 540.0),
]
# Cameras sit on the beach side and far enough back to keep the plant silhouette in frame.
TARGETS = [
    {
        "name": "grass",
        "target": {"mesh": "SM_Grass_Tuft", "x": -2698.4, "y": 1025.1, "z": 147.9},
        "contact": {"x": -2698.4, "y": 1025.1},
        "radius": 72.0,
        "eye": (-2620.0, 1295.0, 228.0),
        "look": (-2698.4, 1025.1, 162.0),
        "fov": 46.0,
        "home": "WestSand",
        "timeout": 110.0,
    },
    {
        "name": "plant",
        "target": {"mesh": "SM_Fern", "label": "Fern_283", "x": -2675.92, "y": 954.15, "z": 194.0},
        "contact": {"x": -2675.92, "y": 954.15},
        "radius": 78.0,
        "eye": (-2518.0, 1238.0, 248.0),
        "look": (-2675.92, 980.0, 188.0),
        "fov": 46.0,
        "home": "WestSand",
        "timeout": 110.0,
    },
    {
        "name": "bush",
        "target": {"mesh": "SM_BushDense", "label": "BushDense_023", "x": -3117.33, "y": 954.35, "z": 178.0},
        "contact": {"x": -3120.0, "y": 1080.0},
        "radius": 96.0,
        "home": "WestSand",
        "eye": (-3040.0, 1495.0, 248.0),
        "look": (-3117.33, 1045.0, 188.0),
        "fov": 50.0,
        "timeout": 150.0,
    },
    {
        "name": "hibiscus",
        "target": {"mesh": "SM_Hibiscus", "label": "Hibiscus_001", "x": -902.67, "y": 1213.37, "z": 150.78},
        "contact": {"x": -902.67, "y": 1268.0},
        "radius": 88.0,
        "eye": (-760.0, 1495.0, 188.0),
        "look": (-902.67, 1235.0, 148.0),
        "fov": 50.0,
        "home": "EastSand",
        "timeout": 90.0,
    },
]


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


def animals():
    mgr = manager()
    rows = []
    for i in range(mgr.get_animal_count()):
        a = mgr.get_animal(i)
        loc = a.location
        rows.append(
            {
                "i": i,
                "home": str(a.placement),
                "speed": round(float(a.speed), 3),
                "x": round(float(loc.x), 2),
                "y": round(float(loc.y), 2),
                "z": round(float(loc.z), 3),
                "ground_z": round(float(mgr.get_ground_height(loc)), 3),
            }
        )
    return rows


def nearest(rows, point):
    best = None
    for row in rows:
        dist = math.hypot(row["x"] - point["x"], row["y"] - point["y"])
        if best is None or dist < best[0]:
            best = (dist, row)
    return best


def frame(spec):
    eye = ue.Vector(*spec["eye"])
    look = ue.Vector(*spec["look"])
    rot = ue.MathLibrary.find_look_at_rotation(eye, look)
    G["cam"].set_actor_location_and_rotation(eye, rot, False, True)
    G["cam"].camera_component.set_field_of_view(spec["fov"])
    pc = ue.GameplayStatics.get_player_controller(world(), 0)
    pc.set_view_target_with_blend(G["cam"], 0)


def shot(name):
    path = SAVED / "captures" / "foliage_refine" / PHASE / (name + ".png")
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


def camera_by_label(label):
    for actor in actors(ue.CameraActor):
        if actor.get_actor_label() == label:
            return actor
    return None


def setup():
    yield from wait(2.0)
    pc = ue.GameplayStatics.get_player_controller(world(), 0)
    cams = actors(ue.CameraActor)
    if not cams:
        raise RuntimeError("no cameras")
    src = camera_by_label("Life_05_CloseCrab") or camera_by_label("Life_03_RockyShore") or cams[0]
    G["cam"] = cams[0]
    G["cam"].set_actor_location_and_rotation(src.get_actor_location(), src.get_actor_rotation(), False, True)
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
    mgr = manager()
    for spec in TARGETS:
        pos = ue.Vector(spec["contact"]["x"], spec["contact"]["y"], 0.0)
        note("walkable %s %s" % (spec["name"], bool(mgr.is_walkable(pos))))
    note("setup refine " + PHASE)


def drive_crab(row, dest, flee=False):
    mgr = manager()
    dx = row["x"] - dest["x"]
    dy = row["y"] - dest["y"]
    length = math.hypot(dx, dy) or 1.0
    if flee:
        threat = ue.Vector(dest["x"], dest["y"], row["z"])
        vel = ue.Vector(dx / length * 90.0, dy / length * 90.0, 0.0)
    else:
        threat = ue.Vector(row["x"] + dx / length * 90.0, row["y"] + dy / length * 90.0, row["z"])
        vel = ue.Vector(-dx / length * 80.0, -dy / length * 80.0, 0.0)
    mgr.set_virtual_disturbance(True, threat, vel)


def herd_toward(spec, timeout=None):
    if timeout is None:
        timeout = spec.get("timeout", 110.0)
    mgr = manager()
    dest = spec["contact"]
    end = time.monotonic() + timeout
    locked = None
    last = None
    last_progress = time.monotonic()
    best_dist = 1.0e9
    last_note = 0.0
    while time.monotonic() < end:
        rows = animals()
        nearby = [r for r in rows if math.hypot(r["x"] - dest["x"], r["y"] - dest["y"]) < 1100.0]
        pool = nearby or rows
        if locked is not None:
            match = [r for r in pool if r["i"] == locked]
            row = match[0] if match else min(pool, key=lambda r: math.hypot(r["x"] - dest["x"], r["y"] - dest["y"]))
        else:
            row = min(pool, key=lambda r: math.hypot(r["x"] - dest["x"], r["y"] - dest["y"]))
            locked = row["i"]
        dist = math.hypot(row["x"] - dest["x"], row["y"] - dest["y"])
        last = (dist, row)
        if dist + 8.0 < best_dist:
            best_dist = dist
            last_progress = time.monotonic()
        elif time.monotonic() - last_progress > 7.0:
            locked = None
            last_progress = time.monotonic()
            best_dist = dist
        frame(spec)
        plant_dist = math.hypot(row["x"] - spec["target"]["x"], row["y"] - spec["target"]["y"])
        now = time.monotonic()
        if now - last_note >= 4.0:
            note("herd %s dist=%.1f plant=%.1f crab=%d" % (spec["name"], dist, plant_dist, row["i"]))
            last_note = now
        if dist <= spec["radius"] or plant_dist <= spec["radius"]:
            return last
        drive_crab(row, dest, flee=False)
        yield
    mgr.set_virtual_disturbance(False, ue.Vector(0, 0, 0), ue.Vector(0, 0, 0))
    return last


def hold_contact(spec, locked, seconds=0.55):
    dest = spec["contact"]
    end = time.monotonic() + seconds
    last = None
    while time.monotonic() < end:
        rows = animals()
        match = [r for r in rows if r["i"] == locked] if locked is not None else []
        row = match[0] if match else min(rows, key=lambda r: math.hypot(r["x"] - dest["x"], r["y"] - dest["y"]))
        dist = math.hypot(row["x"] - spec["target"]["x"], row["y"] - spec["target"]["y"])
        last = (dist, row)
        frame(spec)
        if dist > spec["radius"] + 18.0:
            drive_crab(row, dest, flee=False)
        else:
            drive_crab(row, dest, flee=False)
        yield
    return last


def herd_away(spec, locked, timeout=18.0):
    mgr = manager()
    dest = spec["contact"]
    end = time.monotonic() + timeout
    last = None
    while time.monotonic() < end:
        rows = animals()
        match = [r for r in rows if r["i"] == locked] if locked is not None else []
        row = match[0] if match else min(rows, key=lambda r: math.hypot(r["x"] - dest["x"], r["y"] - dest["y"]))
        dist = math.hypot(row["x"] - spec["target"]["x"], row["y"] - spec["target"]["y"])
        last = (dist, row)
        frame(spec)
        if dist >= 180.0:
            mgr.set_virtual_disturbance(False, ue.Vector(0, 0, 0), ue.Vector(0, 0, 0))
            return last
        drive_crab(row, dest, flee=True)
        yield
    mgr.set_virtual_disturbance(False, ue.Vector(0, 0, 0), ue.Vector(0, 0, 0))
    return last


def capture_target(spec):
    name = spec["name"]
    frame(spec)
    yield from wait(0.4)
    rest_near = nearest(animals(), spec["target"])
    yield from shot(name + "_rest")
    note("rest %s nearest=%s" % (name, None if not rest_near else round(rest_near[0], 1)))
    result = None
    pair = None
    for attempt in range(3):
        result = yield from herd_toward(spec)
        rows = animals()
        pair = nearest(rows, spec["contact"])
        plant_pair = nearest(rows, spec["target"])
        note("herd try %s attempt=%d contact=%s plant=%s" % (
            name,
            attempt + 1,
            None if not pair else round(pair[0], 1),
            None if not plant_pair else round(plant_pair[0], 1),
        ))
        if pair and pair[0] <= spec["radius"] + 8.0:
            break
        manager().set_virtual_disturbance(False, ue.Vector(0, 0, 0), ue.Vector(0, 0, 0))
        yield from wait(0.4)
    if not pair or pair[0] > spec["radius"] + 16.0:
        raise RuntimeError("contact herd failed for %s dist=%s" % (name, None if not pair else round(pair[0], 1)))
    locked = pair[1]["i"]
    yield from hold_contact(spec, locked)
    frame(spec)
    yield from shot(name + "_contact")
    rows = animals()
    pair = nearest(rows, spec["target"])
    locked = None if not pair else pair[1]["i"]
    note("contact %s dist=%s speed=%s" % (name, None if not pair else round(pair[0], 1), None if not pair else pair[1]["speed"]))
    manager().set_virtual_disturbance(False, ue.Vector(0, 0, 0), ue.Vector(0, 0, 0))
    manager().set_paused(True)
    yield from wait(1.5)
    frame(spec)
    yield from shot(name + "_stationary")
    manager().set_paused(False)
    away = yield from herd_away(spec, locked)
    yield from wait(1.5)
    frame(spec)
    yield from shot(name + "_recover")
    note("recover %s dist=%s" % (name, None if not away else round(away[0], 1)))
    return {
        "target": spec["target"],
        "contact": spec["contact"],
        "eye": spec["eye"],
        "look": spec["look"],
        "rest_nearest": None if not rest_near else round(rest_near[0], 2),
        "herd_dist": None if not result else round(result[0], 2),
        "nearest": None if not pair else {"dist": round(pair[0], 2), "row": pair[1]},
        "recover_dist": None if not away else round(away[0], 2),
    }


def run():
    yield from setup()
    report = {"phase": PHASE, "captures": {}}
    wanted = [item.strip() for item in ONLY.split(",") if item.strip()]
    for spec in TARGETS:
        name = spec["name"]
        if wanted and name not in wanted:
            continue
        report["captures"][name] = yield from capture_target(spec)
    (SAVED / ("foliage_refine_%s.json" % PHASE)).write_text(json.dumps(report, indent=1), encoding="utf-8")
    note("refine capture done " + PHASE)


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / ("foliage_refine_%s.txt" % PHASE)).write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.log("LIFE17 capture done")
    cmd("quit")


def tick(_dt):
    try:
        if time.monotonic() - G["t0"] > 1600:
            raise TimeoutError("foliage refine capture timed out")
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

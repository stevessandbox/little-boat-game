"""Capture Prototype 17 crabs on classified beach terrain. Runtime only."""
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
KINDS = ("flat", "gentle_slope", "raised", "transition", "uneven")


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


def trace_z(x, y, z_hint=80.0):
    hit = ue.SystemLibrary.line_trace_single(
        world(),
        ue.Vector(x, y, z_hint + 800.0),
        ue.Vector(x, y, z_hint - 800.0),
        ue.TraceTypeQuery.TRACE_TYPE_QUERY1,
        True,
        [],
        ue.DrawDebugTrace.NONE,
        True,
    )
    if not hit:
        return None
    try:
        return float(hit.to_tuple()[4].z)
    except Exception:
        return None


def sample_patch(x, y):
    mgr = manager()
    traces = []
    grounds = []
    for dx in (-50.0, -25.0, 0.0, 25.0, 50.0):
        for dy in (-50.0, 0.0, 50.0):
            px, py = x + dx, y + dy
            if not mgr.is_walkable(ue.Vector(px, py, 0.0)):
                return None
            ground = float(mgr.get_ground_height(ue.Vector(px, py, 0.0)))
            traced = trace_z(px, py, ground)
            if traced is None:
                return None
            traces.append(traced)
            grounds.append(ground)
    center = traces[7]
    span = max(traces) - min(traces)
    gspan = max(grounds) - min(grounds)
    left = traces[1]
    right = traces[13]
    net = right - left
    mid = center
    ends = 0.5 * (left + right)
    if span > 14.0 or gspan > 16.0:
        return None
    if span < 1.3 and gspan < 2.4:
        kind = "flat"
    elif abs(net) >= 2.0 and span < 9.0 and abs(net) > 0.55 * span:
        kind = "gentle_slope"
    elif mid > ends + 1.0 and 1.2 <= span <= 8.0:
        kind = "raised"
    elif abs(net) >= 1.4 and span < 8.0:
        kind = "transition"
    elif 1.6 <= span <= 9.0:
        kind = "uneven"
    else:
        return None
    return {
        "kind": kind,
        "x": round(x, 2),
        "y": round(y, 2),
        "trace_z": round(center, 3),
        "ground_z": round(float(mgr.get_ground_height(ue.Vector(x, y, 0.0))), 3),
        "trace_span": round(span, 3),
        "ground_span": round(gspan, 3),
        "net": round(net, 3),
    }


def find_regions():
    mgr = manager()
    found = {k: None for k in KINDS}
    scores = {k: -1.0 for k in KINDS}
    seeds = [mgr.get_animal(i).location for i in range(mgr.get_animal_count())]
    for seed in seeds:
        for ix in range(-10, 11):
            for iy in range(-10, 11):
                patch = sample_patch(seed.x + ix * 25.0, seed.y + iy * 25.0)
                if not patch:
                    continue
                kind = patch["kind"]
                if kind == "flat":
                    score = 3.0 - patch["trace_span"]
                elif kind == "gentle_slope":
                    score = abs(patch["net"])
                elif kind == "raised":
                    score = patch["trace_span"]
                elif kind == "transition":
                    score = abs(patch["net"])
                else:
                    score = patch["trace_span"]
                if score > scores[kind]:
                    scores[kind] = score
                    found[kind] = patch
    return found


def nearest_animal(x, y):
    mgr = manager()
    best = None
    best_d = 1.0e12
    for i in range(mgr.get_animal_count()):
        a = mgr.get_animal(i)
        d = math.hypot(a.location.x - x, a.location.y - y)
        if d < best_d:
            best_d = d
            best = i
    return best, best_d


def nearest_rig(loc):
    best = None
    best_d = 1.0e12
    try:
        rig_actors = actors(ue.CrabStrideRig)
    except Exception:
        rig_actors = []
    for rig in rig_actors:
        p = rig.get_actor_location()
        d = (p.x - loc.x) ** 2 + (p.y - loc.y) ** 2
        if d < best_d:
            best_d = d
            best = rig
    return best


def sample_animal(i, prev=None):
    mgr = manager()
    a = mgr.get_animal(i)
    loc = a.location
    ground = float(mgr.get_ground_height(loc))
    traced = trace_z(loc.x, loc.y, loc.z)
    rig = nearest_rig(loc)
    row = {
        "t": round(time.monotonic() - G["t0"], 4),
        "i": i,
        "state": str(a.state),
        "speed": round(float(a.speed), 3),
        "x": round(float(loc.x), 3),
        "y": round(float(loc.y), 3),
        "z": round(float(loc.z), 3),
        "ground_z": round(ground, 3),
        "trace_z": None if traced is None else round(traced, 3),
        "z_minus_ground": round(float(loc.z) - ground, 3),
        "ground_minus_trace": None if traced is None else round(ground - traced, 3),
    }
    if rig:
        rp = rig.get_actor_location()
        row["rig_z"] = round(float(rp.z), 3)
        row["rig_minus_animal_z"] = round(float(rp.z) - float(loc.z), 3)
    if prev:
        row["dz"] = round(float(loc.z) - prev["z"], 3)
        row["dxy"] = round(math.hypot(float(loc.x) - prev["x"], float(loc.y) - prev["y"]), 3)
        row["d_ground"] = round(ground - prev["ground_z"], 3)
        row["ground_changed"] = abs(ground - prev["ground_z"]) > 0.02
        if traced is not None and prev.get("trace_z") is not None:
            row["d_trace"] = round(traced - prev["trace_z"], 3)
        if "rig_z" in row and "rig_z" in prev:
            row["d_rig_z"] = round(row["rig_z"] - prev["rig_z"], 3)
    return row


def look_at(x, y, z):
    eye = ue.Vector(x + 95.0, y - 120.0, z + 48.0)
    rot = ue.MathLibrary.find_look_at_rotation(eye, ue.Vector(x, y, z + 10.0))
    G["cam"].set_actor_location_and_rotation(eye, rot, False, True)
    G["cam"].camera_component.set_field_of_view(50.0)
    pc = ue.GameplayStatics.get_player_controller(world(), 0)
    pc.set_view_target_with_blend(G["cam"], 0)


def shot(name):
    path = SAVED / "captures" / "ground" / (name + ".png")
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


def wait_near(x, y, radius, timeout):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        i, d = nearest_animal(x, y)
        if d <= radius:
            return i
        yield
    return None


def record_kind(kind, patch, report):
    note("wait " + kind)
    idx = None
    end = time.monotonic() + 14.0
    while time.monotonic() < end and idx is None:
        i, d = nearest_animal(patch["x"], patch["y"])
        if d <= 160.0:
            idx = i
            break
        yield
    if idx is None:
        idx, dist = nearest_animal(patch["x"], patch["y"])
        note("timeout near %s dist=%.1f" % (kind, dist))
    rows = []
    prev = None
    shots = 0
    snap_seq = 0
    end = time.monotonic() + 4.0
    while time.monotonic() < end:
        i, d = nearest_animal(patch["x"], patch["y"])
        row = sample_animal(i, prev)
        row["region"] = kind
        row["region_dist"] = round(d, 2)
        rows.append(row)
        prev = row
        look_at(row["x"], row["y"], row["z"])
        if shots < 2:
            yield from shot("%s_%s" % (kind, "slow" if row["speed"] < 30.0 else "normal"))
            shots += 1
        if row.get("ground_changed") and abs(row.get("dz", 0.0)) >= 0.3 and snap_seq < 1:
            for n in range(3):
                yield from wait(0.05)
                yield from shot("%s_snap_%02d" % (kind, n))
            snap_seq += 1
        yield
    report["regions"][kind] = {"patch": patch, "frames": rows}
    moving = [r for r in rows if r.get("speed", 0) > 5.0 and "dz" in r]
    snaps = [r for r in moving if abs(r.get("dz", 0.0)) >= 0.35]
    note(
        "region %s frames=%d moving=%d snaps=%d maxdz=%.3f"
        % (
            kind,
            len(rows),
            len(moving),
            len(snaps),
            max([abs(r.get("dz", 0.0)) for r in moving], default=0.0),
        )
    )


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
    note("setup ground regions")


def run():
    yield from setup()
    report = {"regions": {}, "snap_seq": []}
    found = find_regions()
    for kind in KINDS:
        patch = found.get(kind)
        if not patch:
            note("region missing " + kind)
            report["regions"][kind] = None
            continue
        note("found %s at %.1f %.1f span=%.2f" % (kind, patch["x"], patch["y"], patch["trace_span"]))
        yield from record_kind(kind, patch, report)

    # Consecutive frames around the next GroundZ snap on any walking crab.
    prev = {}
    end = time.monotonic() + 10.0
    captured = False
    while time.monotonic() < end and not captured:
        mgr = manager()
        for i in range(mgr.get_animal_count()):
            row = sample_animal(i, prev.get(i))
            prev[i] = row
            if row.get("speed", 0) > 20.0 and row.get("ground_changed") and abs(row.get("dz", 0.0)) >= 0.35:
                look_at(row["x"], row["y"], row["z"])
                report["snap_seq"].append(row)
                for n in range(4):
                    yield from wait(0.04)
                    yield from shot("snapseq_%02d" % n)
                    report["snap_seq"].append(sample_animal(i))
                captured = True
                note("snap sequence dz=%.3f dtrace=%.3f" % (row.get("dz", 0.0), row.get("d_trace") or 0.0))
                break
        yield
    if not captured:
        note("timeout snap sequence")

    (SAVED / "ground_regions.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    note("regions done")


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / "ground_regions.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.log("LIFE17 capture done")
    cmd("quit")


def tick(_dt):
    try:
        if time.monotonic() - G["t0"] > 900:
            raise TimeoutError("ground region capture timed out")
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

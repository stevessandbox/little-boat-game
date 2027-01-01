"""Follow walking crabs and capture each terrain class. Runtime only."""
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


def classify_at(x, y, z_hint):
    traces = []
    for dx, dy in ((-40.0, 0.0), (0.0, 0.0), (40.0, 0.0), (0.0, -40.0), (0.0, 40.0)):
        z = trace_z(x + dx, y + dy, z_hint)
        if z is None:
            return None, None
        traces.append(z)
    span = max(traces) - min(traces)
    net = traces[2] - traces[0]
    mid = traces[1]
    ends = 0.5 * (traces[0] + traces[2])
    # This beach is a sloping shore. An 80 cm neighbourhood rarely stays
    # within 1 cm, so the flattest local patches are still reported as flat.
    if span < 5.0 and abs(net) < 1.8:
        kind = "flat"
    elif abs(net) >= 1.6 and span < 8.0 and abs(net) > 0.55 * span:
        kind = "gentle_slope"
    elif mid > ends + 0.45 and span < 10.0:
        kind = "raised"
    elif abs(net) >= 1.2 and span < 8.0:
        kind = "transition"
    elif 1.2 <= span <= 10.0:
        kind = "uneven"
    else:
        kind = "other"
    return kind, {
        "span": round(span, 3),
        "net": round(net, 3),
        "trace_z": round(mid, 3),
        "raise": round(mid - ends, 3),
    }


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


def sample(i, prev=None):
    mgr = manager()
    a = mgr.get_animal(i)
    loc = a.location
    ground = float(mgr.get_ground_height(loc))
    traced = trace_z(loc.x, loc.y, loc.z)
    kind, info = classify_at(loc.x, loc.y, loc.z)
    rig = nearest_rig(loc)
    row = {
        "i": i,
        "state": str(a.state),
        "speed": round(float(a.speed), 3),
        "x": round(float(loc.x), 3),
        "y": round(float(loc.y), 3),
        "z": round(float(loc.z), 3),
        "ground_z": round(ground, 3),
        "trace_z": None if traced is None else round(traced, 3),
        "kind": kind,
        "info": info,
        "z_minus_ground": round(float(loc.z) - ground, 3),
        "ground_minus_trace": None if traced is None else round(ground - traced, 3),
    }
    if rig:
        row["rig_z"] = round(float(rig.get_actor_location().z), 3)
        row["rig_minus_animal_z"] = round(row["rig_z"] - float(loc.z), 3)
    if prev:
        row["dz"] = round(float(loc.z) - prev["z"], 3)
        row["d_trace"] = None if traced is None or prev.get("trace_z") is None else round(traced - prev["trace_z"], 3)
        row["ground_changed"] = abs(ground - prev["ground_z"]) > 0.02
    return row


def look_at(row):
    eye = ue.Vector(row["x"] + 95.0, row["y"] - 120.0, row["z"] + 48.0)
    rot = ue.MathLibrary.find_look_at_rotation(eye, ue.Vector(row["x"], row["y"], row["z"] + 10.0))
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


def setup():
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
    cmd("r.ScreenPercentage 100")
    cmd("r.AntiAliasingMethod 4")
    yield from wait(3.0)
    note("setup ground follow")


def run():
    yield from setup()
    report = {"captures": {}, "samples": []}
    seen = {k: {"slow": False, "normal": False} for k in KINDS}
    prev = {}
    end = time.monotonic() + 20.0
    while time.monotonic() < end:
        mgr = manager()
        for i in range(mgr.get_animal_count()):
            row = sample(i, prev.get(i))
            prev[i] = row
            report["samples"].append(row)
            kind = row.get("kind")
            if kind not in KINDS or row["speed"] < 8.0:
                continue
            pace = "slow" if row["speed"] < 30.0 else "normal"
            if seen[kind][pace]:
                continue
            look_at(row)
            yield from wait(0.08)
            name = "fix_follow_%s_%s" % (kind, pace)
            yield from shot(name)
            report["captures"][name] = row
            seen[kind][pace] = True
            note("captured %s speed=%.1f dz=%s dtrace=%s" % (name, row["speed"], row.get("dz"), row.get("d_trace")))
        if all(seen[k]["slow"] or seen[k]["normal"] for k in KINDS) and time.monotonic() > G["t0"] + 12.0:
            if all(any(seen[k].values()) for k in KINDS):
                break
        yield
    report["seen"] = seen
    (SAVED / "ground_follow.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    note("follow done " + json.dumps(seen))


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / "ground_follow.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.log("LIFE17 capture done")
    cmd("quit")


def tick(_dt):
    try:
        if time.monotonic() - G["t0"] > 600:
            raise TimeoutError("ground follow timed out")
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

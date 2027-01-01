"""Diagnose Prototype 17 crab vertical snapping. Runtime only. Does not save maps."""
import json
import math
import os
import time
import traceback
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype17"
TAG = os.environ.get("LIFE17_TAG", "ground")
MAP = "/Game/IslandStyle/Prototype17/L_WildlifeLab"
notes = []
G = {}
CELL = 50.0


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


def camera_by_label(label):
    for actor in actors(ue.CameraActor):
        if actor.get_actor_label() == label:
            return actor
    raise RuntimeError("missing camera " + label)


def manager():
    found = actors(ue.LandWildlifeManager)
    if not found:
        raise RuntimeError("missing LandWildlifeManager")
    return found[0]


def freeze_scene(paused):
    mgrs = actors(ue.LandWildlifeManager)
    if mgrs:
        mgrs[0].set_paused(paused)
    for mgr in actors(ue.AquaticLifeManager):
        for key in ("paused", "b_paused"):
            try:
                mgr.set_editor_property(key, paused)
            except Exception:
                pass
    cmd("r.Water.OverrideWavesTime 8.0" if paused else "r.Water.OverrideWavesTime -1")


def trace_z(x, y, z_hint=200.0):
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
        try:
            return float(hit.impact_point.z)
        except Exception:
            return None


def cell_key(x, y):
    return (int(math.floor(x / CELL)), int(math.floor(y / CELL)))


def rigs():
    try:
        return list(actors(ue.CrabStrideRig))
    except Exception:
        return []


def nearest_rig(loc):
    best = None
    best_d = 1.0e12
    for rig in rigs():
        p = rig.get_actor_location()
        d = (p.x - loc.x) ** 2 + (p.y - loc.y) ** 2
        if d < best_d:
            best_d = d
            best = rig
    return best, math.sqrt(best_d) if best else None


def bone_z(rig, name):
    try:
        mesh = rig.get_component_by_class(ue.SkeletalMeshComponent)
        if not mesh:
            return None
        return float(mesh.get_socket_location(name).z)
    except Exception:
        return None


def sample_animal(i, prev=None):
    mgr = manager()
    a = mgr.get_animal(i)
    loc = a.location
    ground = float(mgr.get_ground_height(loc))
    traced = trace_z(loc.x, loc.y, loc.z)
    rig, rig_dist = nearest_rig(loc)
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
        "cell": list(cell_key(loc.x, loc.y)),
        "z_minus_ground": round(float(loc.z) - ground, 3),
        "ground_minus_trace": None if traced is None else round(ground - traced, 3),
    }
    if rig:
        rp = rig.get_actor_location()
        row["rig_x"] = round(float(rp.x), 3)
        row["rig_y"] = round(float(rp.y), 3)
        row["rig_z"] = round(float(rp.z), 3)
        row["rig_dist"] = round(float(rig_dist), 3)
        row["rig_minus_animal_z"] = round(float(rp.z) - float(loc.z), 3)
        row["foot_z"] = bone_z(rig, "leg_L_0_c")
        row["body_z"] = bone_z(rig, "body")
        if row["foot_z"] is not None:
            row["foot_z"] = round(row["foot_z"], 3)
            if traced is not None:
                row["foot_minus_trace"] = round(row["foot_z"] - traced, 3)
        if row["body_z"] is not None:
            row["body_z"] = round(row["body_z"], 3)
    if prev:
        row["dz"] = round(float(loc.z) - prev["z"], 3)
        row["dxy"] = round(math.hypot(float(loc.x) - prev["x"], float(loc.y) - prev["y"]), 3)
        row["cell_changed"] = row["cell"] != prev["cell"]
        row["ground_changed"] = abs(ground - prev["ground_z"]) > 0.02
        row["d_ground"] = round(ground - prev["ground_z"], 3)
        if traced is not None and prev.get("trace_z") is not None:
            row["d_trace"] = round(traced - prev["trace_z"], 3)
        if "rig_z" in row and "rig_z" in prev:
            row["d_rig_z"] = round(row["rig_z"] - prev["rig_z"], 3)
        if prev.get("z") is not None and "rig_z" in row:
            row["rig_minus_prev_animal_z"] = round(row["rig_z"] - prev["z"], 3)
    return row


def classify_local(x, y):
    mgr = manager()
    samples = []
    for dx in (-CELL, 0.0, CELL):
        for dy in (-CELL, 0.0, CELL):
            p = ue.Vector(x + dx, y + dy, 0.0)
            samples.append(float(mgr.get_ground_height(p)))
    center = samples[4]
    deltas = [abs(s - center) for s in samples]
    span = max(samples) - min(samples)
    mean_step = sum(deltas) / len(deltas)
    left = float(mgr.get_ground_height(ue.Vector(x - 80.0, y, 0.0)))
    right = float(mgr.get_ground_height(ue.Vector(x + 80.0, y, 0.0)))
    if span < 0.8:
        kind = "flat"
    elif span < 4.0 and mean_step < 1.6:
        kind = "gentle_slope"
    elif center > left + 1.2 and center > right + 1.2:
        kind = "raised"
    elif abs(left - right) >= 1.2 and min(abs(center - left), abs(center - right)) < 0.8:
        kind = "transition"
    else:
        kind = "uneven"
    return {
        "kind": kind,
        "center": round(center, 3),
        "span": round(span, 3),
        "mean_step": round(mean_step, 3),
        "left": round(left, 3),
        "right": round(right, 3),
    }


def sample_transect(origin, axis="x", length=250.0, step=5.0):
    mgr = manager()
    rows = []
    n = int(length / step) + 1
    for i in range(n):
        d = i * step
        x = origin.x + (d if axis == "x" else 0.0)
        y = origin.y + (d if axis == "y" else 0.0)
        loc = ue.Vector(x, y, 0.0)
        ground = float(mgr.get_ground_height(loc))
        traced = trace_z(x, y, ground if ground else 80.0)
        rows.append(
            {
                "d": round(d, 2),
                "x": round(x, 2),
                "y": round(y, 2),
                "ground_z": round(ground, 3),
                "trace_z": None if traced is None else round(traced, 3),
                "cell": list(cell_key(x, y)),
            }
        )
    return rows


def transect_continuity(rows):
    steps = []
    last = None
    for row in rows:
        z = row["ground_z"]
        if last is not None:
            steps.append(abs(z - last))
        last = z
    jumps = [s for s in steps if s >= 0.35]
    return {
        "samples": len(rows),
        "max_step": None if not steps else round(max(steps), 3),
        "mean_step": None if not steps else round(sum(steps) / len(steps), 3),
        "jumps_ge_0_35": len(jumps),
        "ground_minus_trace": None
        if not rows
        else round(
            sum((r["ground_z"] - r["trace_z"]) for r in rows if r["trace_z"] is not None)
            / max(1, sum(1 for r in rows if r["trace_z"] is not None)),
            3,
        ),
    }


def sample_boundary(origin, axis="x", reach=900.0, step=10.0):
    mgr = manager()
    rows = []
    last_walk = None
    crossings = []
    n = int(reach / step) + 1
    for i in range(n):
        d = i * step
        x = origin.x + (d if axis == "x" else 0.0)
        y = origin.y + (d if axis == "y" else 0.0)
        loc = ue.Vector(x, y, 0.0)
        walk = bool(mgr.is_walkable(loc))
        ground = float(mgr.get_ground_height(loc))
        traced = trace_z(x, y, ground if ground else 80.0)
        row = {
            "d": round(d, 2),
            "x": round(x, 2),
            "y": round(y, 2),
            "walkable": walk,
            "ground_z": round(ground, 3),
            "trace_z": None if traced is None else round(traced, 3),
            "ground_minus_trace": None if traced is None else round(ground - traced, 3),
        }
        rows.append(row)
        if last_walk is not None and walk != last_walk:
            crossings.append(row)
        last_walk = walk
        if not walk and i > 8:
            break
    return {"samples": rows, "crossings": crossings, "continuity": transect_continuity(rows)}


def sample_map_edges(origin):
    mgr = manager()
    rows = []
    for dx, dy in (
        (0.0, 0.0),
        (2500.0, 0.0),
        (-2500.0, 0.0),
        (0.0, 2500.0),
        (0.0, -2500.0),
        (4000.0, 4000.0),
        (-4000.0, -4000.0),
    ):
        x = origin.x + dx
        y = origin.y + dy
        loc = ue.Vector(x, y, 0.0)
        ground = float(mgr.get_ground_height(loc))
        traced = trace_z(x, y, ground if ground else 80.0)
        rows.append(
            {
                "x": round(x, 2),
                "y": round(y, 2),
                "walkable": bool(mgr.is_walkable(loc)),
                "ground_z": round(ground, 3),
                "finite": math.isfinite(ground),
                "trace_z": None if traced is None else round(traced, 3),
            }
        )
    return rows


def look_at_crab(loc):
    eye = ue.Vector(loc.x + 95.0, loc.y - 120.0, loc.z + 48.0)
    rot = ue.MathLibrary.find_look_at_rotation(eye, ue.Vector(loc.x, loc.y, loc.z + 10.0))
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


def pick_follow():
    mgr = manager()
    best = None
    best_score = -1.0
    for i in range(mgr.get_animal_count()):
        a = mgr.get_animal(i)
        score = float(a.speed)
        if "WANDER" in str(a.state) or "RETREAT" in str(a.state):
            score += 20.0
        if score > best_score:
            best_score = score
            best = i
    return 0 if best is None else best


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
    cmd("r.Streaming.FullyLoadUsedTextures 1")
    yield from wait(3.0)
    note("setup ground")


def run_diagnose():
    yield from setup()
    mgr = manager()
    report = {
        "recording": "Post-fix GroundZ interpolation diagnostic.",
        "animals": mgr.get_animal_count(),
        "rigs": len(rigs()),
        "cell_cm": CELL,
        "walkable_cells": int(mgr.get_stats().walkable_cells),
        "transects": {},
        "continuity": {},
        "boundaries": {},
        "map_edges": [],
        "regions": {},
        "frames": [],
        "stationary_frames": [],
        "snaps": [],
        "slow": [],
        "normal": [],
    }

    animals0 = [mgr.get_animal(i) for i in range(mgr.get_animal_count())]
    origin = animals0[0].location
    report["transects"]["x"] = sample_transect(origin, "x", 300.0, 5.0)
    report["transects"]["y"] = sample_transect(origin, "y", 300.0, 5.0)
    report["continuity"]["x"] = transect_continuity(sample_transect(origin, "x", 200.0, 1.0))
    report["continuity"]["y"] = transect_continuity(sample_transect(origin, "y", 200.0, 1.0))
    report["boundaries"]["x"] = sample_boundary(origin, "x")
    report["boundaries"]["y"] = sample_boundary(origin, "y")
    report["map_edges"] = sample_map_edges(origin)
    note("transects sampled walkable=%d" % report["walkable_cells"])

    for i, a in enumerate(animals0):
        report["regions"][str(i)] = classify_local(a.location.x, a.location.y)

    follow = pick_follow()
    note("follow %d" % follow)
    prev = {}
    snap_shots = 0
    slow_shots = 0
    normal_shots = 0
    region_seen = {k: 0 for k in ("flat", "gentle_slope", "raised", "transition", "uneven")}
    end = time.monotonic() + 22.0
    while time.monotonic() < end:
        frame = {"t": round(time.monotonic() - G["t0"], 4), "animals": []}
        for i in range(mgr.get_animal_count()):
            row = sample_animal(i, prev.get(i))
            frame["animals"].append(row)
            prev[i] = row
        report["frames"].append(frame)
        cur = prev[follow]
        look_at_crab(ue.Vector(cur["x"], cur["y"], cur["z"]))
        local = classify_local(cur["x"], cur["y"])
        region_seen[local["kind"]] = region_seen.get(local["kind"], 0) + 1
        dz = abs(cur.get("dz", 0.0))
        d_trace = abs(cur.get("d_trace") or 0.0)
        if dz >= 0.35 and d_trace < 0.20 and snap_shots < 8:
            report["snaps"].append(cur)
            yield from shot("fix_snap_%02d_i%d" % (snap_shots, follow))
            snap_shots += 1
            note("snap shot %d dz=%.3f dtrace=%.3f" % (snap_shots, dz, d_trace))
        speed = cur["speed"]
        if 8.0 <= speed <= 28.0 and slow_shots < 3 and len(report["frames"]) % 18 == 0:
            report["slow"].append(cur)
            yield from shot("fix_slow_%02d" % slow_shots)
            slow_shots += 1
        if speed >= 40.0 and normal_shots < 3 and len(report["frames"]) % 18 == 0:
            report["normal"].append(cur)
            yield from shot("fix_normal_%02d" % normal_shots)
            normal_shots += 1
        yield

    # Stationary camera: keep the last follow view and record moving crabs.
    prev = {}
    end = time.monotonic() + 6.0
    while time.monotonic() < end:
        frame = {"t": round(time.monotonic() - G["t0"], 4), "animals": []}
        for i in range(mgr.get_animal_count()):
            row = sample_animal(i, prev.get(i))
            frame["animals"].append(row)
            prev[i] = row
        report["stationary_frames"].append(frame)
        yield

    if slow_shots < 2:
        yield from wait_until_speed(8.0, 28.0, 8.0)
        follow = pick_follow()
        for n in range(3 - slow_shots):
            cur = sample_animal(follow)
            look_at_crab(ue.Vector(cur["x"], cur["y"], cur["z"]))
            yield from wait(0.12)
            yield from shot("fix_slow_%02d" % (slow_shots + n))
            report["slow"].append(cur)
    if normal_shots < 2:
        yield from wait_until_speed(40.0, 200.0, 8.0)
        follow = pick_follow()
        for n in range(3 - normal_shots):
            cur = sample_animal(follow)
            look_at_crab(ue.Vector(cur["x"], cur["y"], cur["z"]))
            yield from wait(0.12)
            yield from shot("fix_normal_%02d" % (normal_shots + n))
            report["normal"].append(cur)

    for kind in ("flat", "gentle_slope", "raised", "transition", "uneven"):
        found = find_region(kind)
        report["regions"][kind] = found
        if not found:
            note("region missing " + kind)
            continue
        note("region %s at %.1f %.1f" % (kind, found["x"], found["y"]))
        look_at_crab(ue.Vector(found["x"], found["y"], found["ground_z"]))
        yield from wait(0.25)
        yield from shot("fix_region_" + kind)
        yield from record_region(kind, found, report)

    report["region_seen"] = region_seen
    report["follow"] = follow
    (SAVED / "ground_diag.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    note("frames %d snaps %d" % (len(report["frames"]), len(report["snaps"])))
    note("diagnose done")


def wait_until_speed(lo, hi, timeout):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        mgr = manager()
        for i in range(mgr.get_animal_count()):
            speed = float(mgr.get_animal(i).speed)
            if lo <= speed <= hi:
                note("ready speed %.1f" % speed)
                return True
        yield
    note("timeout speed %.1f-%.1f" % (lo, hi))
    return False


def find_region(kind):
    mgr = manager()
    best = None
    best_score = -1.0
    for i in range(mgr.get_animal_count()):
        a = mgr.get_animal(i)
        for dx in range(-6, 7):
            for dy in range(-6, 7):
                x = a.location.x + dx * CELL
                y = a.location.y + dy * CELL
                if not mgr.is_walkable(ue.Vector(x, y, 0.0)):
                    continue
                info = classify_local(x, y)
                if info["kind"] != kind:
                    continue
                score = info["span"] if kind != "flat" else (2.0 - info["span"])
                if score > best_score:
                    best_score = score
                    best = {
                        "x": round(x, 2),
                        "y": round(y, 2),
                        "ground_z": info["center"],
                        "info": info,
                        "near_animal": i,
                    }
    return best


def record_region(kind, found, report):
    rows = []
    prev = None
    end = time.monotonic() + 3.2
    shots = 0
    while time.monotonic() < end:
        mgr = manager()
        chosen = None
        chosen_d = 1.0e12
        for i in range(mgr.get_animal_count()):
            a = mgr.get_animal(i)
            d = math.hypot(a.location.x - found["x"], a.location.y - found["y"])
            if d < chosen_d:
                chosen_d = d
                chosen = i
        if chosen is None:
            yield
            continue
        row = sample_animal(chosen, prev)
        row["region"] = kind
        row["region_dist"] = round(chosen_d, 2)
        rows.append(row)
        prev = row
        if chosen_d < 180.0:
            look_at_crab(ue.Vector(row["x"], row["y"], row["z"]))
            if shots < 2 and (row.get("cell_changed") or shots == 0):
                yield from shot("fix_%s_%02d" % (kind, shots))
                shots += 1
        yield
    report.setdefault("region_frames", {})[kind] = rows
    note("region frames %s %d" % (kind, len(rows)))


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / (TAG + ".txt")).write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.log("LIFE17 capture done")
    cmd("quit")


def tick(_dt):
    try:
        if time.monotonic() - G["t0"] > 900:
            raise TimeoutError("ground diagnose timed out")
        next(G["run"])
    except StopIteration:
        finish()
    except Exception:
        ue.log_error(traceback.format_exc())
        notes.append("ERROR " + traceback.format_exc())
        finish()


def main():
    yield from run_diagnose()


G["t0"], G["run"] = time.monotonic(), main()
ue.EditorPythonScripting.set_keep_python_script_alive(True)
G["h"] = ue.register_slate_post_tick_callback(tick)

"""Runtime review of Prototype 14.3. Nothing is saved to the map."""
import json
import math
import os
import time
import traceback
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype14_3"
TAG = os.environ.get("LIFE143_TAG", "capture")
MAP = "/Game/IslandStyle/Prototype14_3/L_WildlifeLab"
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
    ue.log("LIFE143 " + str(s))


def wait(sec):
    end = time.monotonic() + sec
    while time.monotonic() < end:
        yield


def aim(e, t, fov=60):
    d = t - e
    rot = ue.Rotator(roll=0.0, pitch=math.degrees(math.atan2(d.z, math.hypot(d.x, d.y))), yaw=math.degrees(math.atan2(d.y, d.x)))
    G["cam"].set_actor_location_and_rotation(e, rot, False, True)
    G["cam"].camera_component.set_field_of_view(fov)


def shot(name, folder=None):
    folder = folder or TAG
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


def manager():
    found = actors(ue.LandWildlifeManager)
    if not found:
        raise RuntimeError("missing LandWildlifeManager")
    return found[0]


def disturbance():
    found = actors(ue.LandDisturbanceActor)
    return found[0] if found else None


def animal(mgr, i):
    return mgr.get_animal(i)


def loc_of(a):
    return a.location


def dist2(a, b):
    return math.hypot(a.x - b.x, a.y - b.y)


def snapshot(mgr):
    rows = []
    for i in range(mgr.get_animal_count()):
        a = animal(mgr, i)
        rows.append(dict(i=i, x=a.location.x, y=a.location.y, z=a.location.z, speed=a.speed, state=str(a.state), yaw=a.yaw))
    return rows


def velocities(prev, now, dt):
    out = []
    for a, b in zip(prev, now):
        out.append(((b["x"] - a["x"]) / max(dt, 1e-3), (b["y"] - a["y"]) / max(dt, 1e-3)))
    return out


def moving_index(mgr, prefer=None):
    best, score = 0, -1.0
    for i in range(mgr.get_animal_count()):
        a = animal(mgr, i)
        s = a.speed
        if prefer is not None:
            s -= 0.002 * math.hypot(a.location.x - prefer.x, a.location.y - prefer.y)
        if s > score:
            best, score = i, s
    return best


def follow(mgr, i, back=210.0, height=95.0, fov=42.0):
    a = animal(mgr, i)
    yaw = math.radians(a.yaw)
    eye = a.location + V(-math.cos(yaw) * back + math.sin(yaw) * 90.0,
                         -math.sin(yaw) * back - math.cos(yaw) * 90.0, height + 55.0)
    aim(eye, a.location + V(-math.cos(yaw) * 55.0, -math.sin(yaw) * 55.0, 4), fov)
    return a


def follow_trail(mgr, i, prev=None, back=230.0, height=145.0, fov=44.0):
    a = animal(mgr, i)
    yaw = G.get("trail_yaw", {}).get(i)
    if prev is not None:
        dx, dy = a.location.x - prev.x, a.location.y - prev.y
        if math.hypot(dx, dy) >= 2.0:
            yaw = math.atan2(dy, dx)
            G.setdefault("trail_yaw", {})[i] = yaw
    if yaw is None:
        yaw = math.radians(a.yaw) - math.pi * 0.5
    eye = a.location + V(-math.cos(yaw) * back, -math.sin(yaw) * back, height)
    aim(eye, a.location + V(-math.cos(yaw) * 36.0, -math.sin(yaw) * 36.0, 3.0), fov)
    return a


def look_at_pair(mgr, i, j, height=165.0, fov=48.0):
    a, b = animal(mgr, i), animal(mgr, j)
    mid = V((a.location.x + b.location.x) * 0.5, (a.location.y + b.location.y) * 0.5, (a.location.z + b.location.z) * 0.5)
    eye = mid + V(-70.0, -90.0, height)
    aim(eye, mid + V(0, 0, 4), fov)
    return mid


def look_at_point(p, height=180.0, fov=50.0):
    eye = p + V(-80.0, -110.0, height)
    aim(eye, p + V(0, 0, 4), fov)


def setup():
    pc = ue.GameplayStatics.get_player_controller(world(), 0)
    cams = actors(ue.CameraActor)
    G["cam"] = cams[0] if cams else None
    if G["cam"] is None:
        G["cam"] = world().spawn_actor(ue.CameraActor, V(0, 0, 200), ue.Rotator())
    pc.set_view_target_with_blend(G["cam"], 0)
    mgr = manager()
    dist = disturbance()
    if dist:
        dist.set_editor_property("auto_start", False)
        dist.stop_pass()
        dist.set_actor_location(V(-3200, 1800, 80), False, True)
        dist.set_actor_hidden_in_game(True)
    try:
        mgr.set_draw_debug(False)
        mgr.set_debug_meshes(False)
    except Exception:
        pass
    return mgr, dist


def stats_row(mgr):
    st = mgr.get_stats()
    return dict(
        animals=st.animals, batches=st.batches, footprints=mgr.get_footprint_count(),
        cap=getattr(st, "footprint_cap", 0), print_batches=getattr(st, "footprint_batches", 0),
        sim_ms=round(st.simulation_ms, 3), upload_ms=round(st.upload_ms, 3),
        footprint_ms=round(getattr(st, "footprint_ms", 0.0), 3),
        separation_ms=round(getattr(st, "separation_ms", 0.0), 4),
        pair_stamps=getattr(st, "pair_stamps", 0),
        pair_nudges=getattr(st, "pair_nudges", 0),
        pair_skips=getattr(st, "pair_skips", 0),
        retreating=st.retreating, sheltering=st.sheltering, foraging=st.foraging,
        draw_debug=bool(mgr.get_editor_property("draw_debug")),
        separation=bool(mgr.get_editor_property("enable_separation")),
    )


def closest_pair(rows):
    best = (0, 1, 1e9)
    for i in range(len(rows)):
        for j in range(i + 1, len(rows)):
            d = math.hypot(rows[i]["x"] - rows[j]["x"], rows[i]["y"] - rows[j]["y"])
            if d < best[2]:
                best = (i, j, d)
    return best


def find_head_on(prev, now, vel):
    best = None
    for i in range(len(now)):
        for j in range(i + 1, len(now)):
            dx = now[j]["x"] - now[i]["x"]
            dy = now[j]["y"] - now[i]["y"]
            d = math.hypot(dx, dy)
            if d < 28 or d > 110:
                continue
            if now[i]["speed"] < 12 or now[j]["speed"] < 12:
                continue
            vix, viy = vel[i]
            vjx, vjy = vel[j]
            si, sj = math.hypot(vix, viy), math.hypot(vjx, vjy)
            if si < 8 or sj < 8:
                continue
            toward_j = (vix * dx + viy * dy) / (si * d)
            toward_i = (vjx * -dx + vjy * -dy) / (sj * d)
            closing = toward_j > 0.45 and toward_i > 0.45
            if closing and (best is None or d < best[2]):
                best = (i, j, d, toward_j, toward_i)
    return best


def find_cross(now, vel):
    best = None
    for i in range(len(now)):
        for j in range(i + 1, len(now)):
            dx = now[j]["x"] - now[i]["x"]
            dy = now[j]["y"] - now[i]["y"]
            d = math.hypot(dx, dy)
            if d < 24 or d > 100:
                continue
            vix, viy = vel[i]
            vjx, vjy = vel[j]
            si, sj = math.hypot(vix, viy), math.hypot(vjx, vjy)
            if si < 10 or sj < 10:
                continue
            dot = (vix * vjx + viy * vjy) / (si * sj)
            if abs(dot) < 0.45 and (best is None or d < best[2]):
                best = (i, j, d, dot)
    return best


def find_cluster(now, radius=130.0, need=3):
    best = None
    for i in range(len(now)):
        members = [i]
        for j in range(len(now)):
            if i == j:
                continue
            if math.hypot(now[i]["x"] - now[j]["x"], now[i]["y"] - now[j]["y"]) <= radius:
                members.append(j)
        if len(members) >= need:
            cx = sum(now[k]["x"] for k in members) / len(members)
            cy = sum(now[k]["y"] for k in members) / len(members)
            score = len(members)
            if best is None or score > best[0]:
                best = (score, members, V(cx, cy, now[i]["z"]))
    return best


def run_capture():
    yield from wait(2.0)
    mgr, dist = setup()
    note("stats " + json.dumps(stats_row(mgr)))
    yield from wait(1.4)

    idx = moving_index(mgr, V(-1800, 1600, 50))
    prev = animal(mgr, idx).location
    follow(mgr, idx, back=180.0, height=88.0, fov=42.0)
    yield from wait(0.45)
    start = animal(mgr, idx).location
    yaw0 = animal(mgr, idx).yaw
    for _ in range(20):
        yield from wait(0.28)
        a = animal(mgr, idx)
        follow_trail(mgr, idx, prev)
        prev = a.location
        if a.speed < 8:
            idx = moving_index(mgr, V(-1800, 1600, 50))
            prev = animal(mgr, idx).location
        if _ >= 16 and a.speed > 12:
            break
    follow_trail(mgr, idx, prev, back=245.0, height=150.0, fov=42.0)
    yield from wait(0.2)
    yield from shot("01_PairedWalk", "review")
    note("walk " + json.dumps(dict(index=idx, prints=mgr.get_footprint_count(), stats=stats_row(mgr))))

    curved = False
    if idx in G.get("trail_yaw", {}):
        G["trail_yaw0"] = G["trail_yaw"][idx]
    prev = animal(mgr, idx).location
    for _ in range(48):
        yield from wait(0.28)
        a = animal(mgr, idx)
        follow_trail(mgr, idx, prev, back=245.0, height=150.0, fov=42.0)
        prev = a.location
        travel = G.get("trail_yaw", {}).get(idx)
        turned = travel is not None and abs(((math.degrees(travel) - math.degrees(G.get("trail_yaw0", travel)) + 180) % 360) - 180) > 28
        isolated = True
        for j in range(mgr.get_animal_count()):
            if j == idx:
                continue
            if dist2(animal(mgr, j).location, a.location) < 90:
                isolated = False
                break
        if turned and isolated and a.speed > 10:
            curved = True
            for _hold in range(6):
                yield from wait(0.25)
                a = animal(mgr, idx)
                follow_trail(mgr, idx, prev, back=245.0, height=150.0, fov=42.0)
                prev = a.location
            break
        if a.speed < 8 and _ > 6:
            idx = moving_index(mgr)
            prev = animal(mgr, idx).location
            if idx in G.get("trail_yaw", {}):
                G["trail_yaw0"] = G["trail_yaw"][idx]
    follow_trail(mgr, idx, prev, back=245.0, height=150.0, fov=42.0)
    yield from wait(0.2)
    yield from shot("02_PairedCurve", "review")
    note("curve " + json.dumps(dict(found=curved, prints=mgr.get_footprint_count(), start=[start.x, start.y])))

    pause_i = None
    stayed = False
    hold = None
    prints0 = prints1 = 0
    now = None
    for attempt in range(8):
        pause_i = None
        for _ in range(70):
            for i in range(mgr.get_animal_count()):
                a = animal(mgr, i)
                state = str(a.state).upper()
                if a.speed < 2.0 and ("PAUSE" in state or "FORAGE" in state):
                    if math.hypot(a.location.x + 1800.0, a.location.y - 1600.0) > 520.0:
                        continue
                    pause_i = i
                    break
            if pause_i is not None:
                break
            yield from wait(0.18)
        if pause_i is None:
            continue
        hold = animal(mgr, pause_i).location
        prints0 = mgr.get_footprint_count()
        follow(mgr, pause_i, back=190.0, height=95.0, fov=42.0)
        yield from shot("04_PauseStart", "review")
        stayed = True
        for _ in range(7):
            yield from wait(0.18)
            now = animal(mgr, pause_i)
            if now.speed > 3.5 or dist2(now.location, hold) > 2.5:
                stayed = False
                break
        now = animal(mgr, pause_i)
        prints1 = mgr.get_footprint_count()
        follow(mgr, pause_i, back=190.0, height=95.0, fov=42.0)
        yield from shot("04_PauseHold", "review")
        if stayed and now is not None and now.speed < 2.0:
            break
        stayed = False
    if now is None:
        now = animal(mgr, pause_i if pause_i is not None else idx)
        hold = now.location
    note("pause " + json.dumps(dict(
        index=pause_i, stayed=stayed, state=str(now.state),
        moved=round(dist2(now.location, hold), 2),
        speed=round(now.speed, 2), prints_before=prints0, prints_after=prints1)))

    (SAVED / "review_states.json").write_text(json.dumps(dict(stats=stats_row(mgr), curve=curved), indent=1))


def run_pause():
    yield from wait(2.0)
    mgr, dist = setup()
    yield from wait(1.0)
    pause_i = None
    stayed = False
    hold = None
    prints0 = prints1 = 0
    now = None
    for attempt in range(8):
        pause_i = None
        for _ in range(70):
            for i in range(mgr.get_animal_count()):
                a = animal(mgr, i)
                state = str(a.state).upper()
                if a.speed < 2.0 and ("PAUSE" in state or "FORAGE" in state):
                    if math.hypot(a.location.x + 1800.0, a.location.y - 1600.0) > 520.0:
                        continue
                    pause_i = i
                    break
            if pause_i is not None:
                break
            yield from wait(0.18)
        if pause_i is None:
            continue
        hold = animal(mgr, pause_i).location
        prints0 = mgr.get_footprint_count()
        follow(mgr, pause_i, back=190.0, height=95.0, fov=42.0)
        yield from shot("04_PauseStart", "review")
        stayed = True
        for _ in range(7):
            yield from wait(0.18)
            now = animal(mgr, pause_i)
            if now.speed > 3.5 or dist2(now.location, hold) > 2.5:
                stayed = False
                break
        now = animal(mgr, pause_i)
        prints1 = mgr.get_footprint_count()
        follow(mgr, pause_i, back=190.0, height=95.0, fov=42.0)
        yield from shot("04_PauseHold", "review")
        if stayed and now is not None and now.speed < 2.0:
            break
        stayed = False
    if now is None:
        now = animal(mgr, pause_i if pause_i is not None else 0)
        hold = now.location
    note("pause " + json.dumps(dict(
        index=pause_i, stayed=stayed, state=str(now.state),
        moved=round(dist2(now.location, hold), 2),
        speed=round(now.speed, 2), prints_before=prints0, prints_after=prints1)))


def run_disturb():
    yield from wait(2.0)
    mgr, dist = setup()
    if dist:
        dist.set_actor_hidden_in_game(False)
        dist.set_editor_property("show_marker", True)
    cams = [a for a in actors(ue.CameraActor) if a.get_actor_label() == "Life_03_RockyShore"]
    if cams:
        G["cam"].set_actor_location_and_rotation(cams[0].get_actor_location(), cams[0].get_actor_rotation(), False, True)
    yield from wait(1.2)
    if dist:
        dist.start_pass()
    captured_retreat = False
    captured_shelter = False
    max_retreat = 0
    max_shelter = 0
    for step in range(42):
        yield from wait(0.4)
        st = mgr.get_stats()
        max_retreat = max(max_retreat, st.retreating)
        max_shelter = max(max_shelter, st.sheltering)
        note("t=%.1f retreat=%s shelter=%s prints=%s" % (step * 0.4, st.retreating, st.sheltering, mgr.get_footprint_count()))
        if st.retreating >= 2 and not captured_retreat:
            idx = moving_index(mgr)
            prev = animal(mgr, idx).location
            follow_trail(mgr, idx, prev, back=220.0, height=130.0, fov=42.0)
            yield from wait(0.35)
            follow_trail(mgr, idx, prev, back=220.0, height=130.0, fov=42.0)
            yield from wait(0.2)
            yield from shot("03_PairedRetreat", "review")
            captured_retreat = True
        if captured_retreat and st.sheltering >= 2 and not captured_shelter:
            if cams:
                G["cam"].set_actor_location_and_rotation(cams[0].get_actor_location(), cams[0].get_actor_rotation(), False, True)
            yield from wait(0.3)
            yield from shot("08_ShelterGather", "review")
            captured_shelter = True
        if captured_retreat and captured_shelter:
            break
    if not captured_retreat:
        yield from shot("03_PairedRetreat", "review")
    if not captured_shelter:
        if cams:
            G["cam"].set_actor_location_and_rotation(cams[0].get_actor_location(), cams[0].get_actor_rotation(), False, True)
        yield from shot("08_ShelterGather", "review")
    (SAVED / "disturb_report.json").write_text(json.dumps(dict(
        captured_retreat=captured_retreat, captured_shelter=captured_shelter,
        max_retreat=max_retreat, max_shelter=max_shelter, stats=stats_row(mgr)), indent=1))


def run_separate():
    yield from wait(2.0)
    mgr, dist = setup()
    note("stats " + json.dumps(stats_row(mgr)))
    prev = snapshot(mgr)
    yield from wait(0.25)
    found = dict(head_on=False, cross=False, cluster=False)
    min_seen = 1e9
    stuck_notes = []
    last_progress = {}
    for step in range(90):
        now = snapshot(mgr)
        vel = velocities(prev, now, 0.25)
        pair = closest_pair(now)
        min_seen = min(min_seen, pair[2])
        head = find_head_on(prev, now, vel)
        cross = find_cross(now, vel)
        cluster = find_cluster(now)
        if head and not found["head_on"]:
            look_at_pair(mgr, head[0], head[1])
            yield from wait(0.15)
            yield from shot("05_HeadOn", "review")
            found["head_on"] = True
            note("head_on " + json.dumps(dict(i=head[0], j=head[1], d=round(head[2], 1))))
        if cross and not found["cross"]:
            look_at_pair(mgr, cross[0], cross[1])
            yield from wait(0.15)
            yield from shot("06_Crossing", "review")
            found["cross"] = True
            note("cross " + json.dumps(dict(i=cross[0], j=cross[1], d=round(cross[2], 1), dot=round(cross[3], 2))))
        if cluster and not found["cluster"]:
            look_at_point(cluster[2])
            yield from wait(0.15)
            yield from shot("07_Cluster", "review")
            found["cluster"] = True
            note("cluster " + json.dumps(dict(count=cluster[0], members=cluster[1])))
        for row in now:
            key = row["i"]
            last = last_progress.get(key)
            if last and row["speed"] > 10:
                moved = math.hypot(row["x"] - last[0], row["y"] - last[1])
                if moved < 1.2:
                    stuck_notes.append(dict(i=key, step=step, moved=round(moved, 2)))
            last_progress[key] = (row["x"], row["y"])
        prev = now
        if all(found.values()):
            break
        yield from wait(0.25)

    if not found["head_on"]:
        i, j, d = closest_pair(snapshot(mgr))
        look_at_pair(mgr, i, j)
        yield from shot("05_HeadOn", "review")
        note("head_on fallback " + json.dumps(dict(i=i, j=j, d=round(d, 1))))
    if not found["cross"]:
        i, j, d = closest_pair(snapshot(mgr))
        look_at_pair(mgr, i, j)
        yield from shot("06_Crossing", "review")
        note("cross fallback " + json.dumps(dict(i=i, j=j, d=round(d, 1))))
    if not found["cluster"]:
        cluster = find_cluster(snapshot(mgr), radius=180.0, need=2)
        if cluster:
            look_at_point(cluster[2])
        yield from shot("07_Cluster", "review")
        note("cluster fallback")

    (SAVED / "separate_report.json").write_text(json.dumps(dict(
        found=found, min_distance=round(min_seen, 2), stuck=stuck_notes[:12], stats=stats_row(mgr)), indent=1))
    note("separate " + json.dumps(dict(found=found, min_distance=round(min_seen, 2), stuck=len(stuck_notes))))


def run_diagnose():
    yield from wait(2.0)
    mgr, dist = setup()
    mgr.set_draw_debug(True)
    yield from wait(2.8)
    idx = moving_index(mgr, V(-1800, 1600, 50))
    follow(mgr, idx, back=260.0, height=130.0, fov=46.0)
    yield from wait(0.5)
    yield from shot("09_Diagnostic", "review")
    note("diagnose " + json.dumps(stats_row(mgr)))
    mgr.set_draw_debug(False)


def run_perf():
    yield from wait(2.0)
    mgr, dist = setup()
    cmd("r.SetRes 1600x900")
    try:
        mgr.set_editor_property("sleep_distance", 0.0)
    except Exception:
        pass
    aim(V(-1800.0, 1600.0, 420.0), V(-1800.0, 1600.0, 40.0), 70.0)
    yield from wait(1.0)
    rows = {}
    for scale, name in ((1.0, "normal"), (3.0, "stress48")):
        mgr.set_paused(False)
        if scale != 1.0 or name != "normal":
            mgr.rebuild(scale)
            mgr.advance(4.0)
        try:
            mgr.set_editor_property("sleep_distance", 0.0)
        except Exception:
            pass
        aim(V(-1800.0, 1600.0, 420.0), V(-1800.0, 1600.0, 40.0), 70.0)
        yield from wait(6.0)
        note("live prints %s states %s" % (mgr.get_footprint_count(), [(str(animal(mgr, i).state), round(animal(mgr, i).speed, 1)) for i in range(min(6, mgr.get_animal_count()))]))
        samples = []
        sep_samples = []
        foot_samples = []
        sim_samples = []
        for _ in range(20):
            yield from wait(0.05)
            samples.append(ue.LandWildlifeManager.get_frame_costs())
            st = mgr.get_stats()
            sep_samples.append(float(getattr(st, "separation_ms", 0.0)))
            if _ == 0:
                note("sep_raw " + name + " " + str(getattr(st, "separation_ms", None)) + " " + str(st))
            foot_samples.append(getattr(st, "footprint_ms", 0.0))
            sim_samples.append(st.simulation_ms)
        row = stats_row(mgr)
        row.update(
            game=round(sum(s.x for s in samples) / len(samples), 3),
            render=round(sum(s.y for s in samples) / len(samples), 3),
            gpu=round(sum(s.z for s in samples) / len(samples), 3),
            separation_ms=round(sum(sep_samples) / len(sep_samples), 4),
            separation_ms_max=round(max(sep_samples), 4),
            footprint_ms=round(sum(foot_samples) / len(foot_samples), 4),
            sim_ms=round(sum(sim_samples) / len(sim_samples), 4),
        )
        rows[name] = row
        note("perf " + name + " " + json.dumps(row))
    mgr.rebuild(1.0)
    (SAVED / "perf.json").write_text(json.dumps(rows, indent=1))


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / (TAG + ".txt")).write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.log("LIFE143 capture done")
    cmd("quit")


def tick(_dt):
    try:
        if time.monotonic() - G["t0"] > 1200:
            raise TimeoutError("capture timed out")
        next(G["run"])
    except StopIteration:
        finish()
    except Exception:
        ue.log_error(traceback.format_exc())
        notes.append("ERROR " + traceback.format_exc())
        finish()


def main():
    if TAG == "disturb":
        yield from run_disturb()
    elif TAG == "pause":
        yield from run_pause()
    elif TAG == "separate":
        yield from run_separate()
    elif TAG == "perf":
        yield from run_perf()
    elif TAG == "diagnose":
        yield from run_diagnose()
    else:
        yield from run_capture()


G["t0"], G["run"] = time.monotonic(), main()
ue.EditorPythonScripting.set_keep_python_script_alive(True)
G["h"] = ue.register_slate_post_tick_callback(tick)

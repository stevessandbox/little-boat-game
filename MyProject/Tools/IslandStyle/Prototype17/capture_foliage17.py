"""Capture Prototype 17 crab foliage traversal and reaction. Runtime only. Does not save maps."""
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
SOFT = ("Grass", "Plant", "Flower", "Fern", "Bush", "Broadleaf", "Banana", "Reed", "Vine", "Hibiscus")
PLANT_KEYS = ("Fern", "Flower", "Hibiscus", "Broadleaf", "Banana", "Plant", "Reed")
BUSH_KEYS = ("Bush",)
GRASS_KEYS = ("Grass",)
PLACEMENTS = [
    ("WestSand", -2600.0, 1400.0, 620.0),
    ("MidSand", -1800.0, 1600.0, 640.0),
    ("EastSand", -1000.0, 1800.0, 560.0),
    ("RockyShore", -3000.0, 1900.0, 520.0),
    ("TideLine", -2000.0, 2200.0, 540.0),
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


def in_habitat(x, y, pad=40.0):
    for _name, hx, hy, radius in PLACEMENTS:
        if math.hypot(x - hx, y - hy) <= radius + pad:
            return True
    return False


def ignore_soft():
    ignore = list(actors(ue.InstancedFoliageActor))
    for actor in actors(ue.StaticMeshActor):
        try:
            mesh = actor.static_mesh_component.static_mesh
            name = mesh.get_name() if mesh else ""
        except Exception:
            continue
        if "Tree" in name or "Palm" in name:
            continue
        if any(k in name for k in SOFT):
            ignore.append(actor)
    return ignore


def trace_z(x, y, ignore):
    hit = ue.SystemLibrary.line_trace_single(
        world(),
        ue.Vector(x, y, 1200.0),
        ue.Vector(x, y, -400.0),
        ue.TraceTypeQuery.TRACE_TYPE_QUERY1,
        True,
        ignore,
        ue.DrawDebugTrace.NONE,
        True,
    )
    if not hit:
        return None
    try:
        return float(hit.to_tuple()[4].z)
    except Exception:
        return None


def game_world():
    pc = ue.GameplayStatics.get_player_controller(world(), 0)
    if pc:
        try:
            return pc.get_world()
        except Exception:
            pass
    return world()


def color_tuple(value):
    if value is None:
        return None
    r = getattr(value, "r", getattr(value, "x", 0.0))
    g = getattr(value, "g", getattr(value, "y", 0.0))
    b = getattr(value, "b", getattr(value, "z", 0.0))
    a = getattr(value, "a", getattr(value, "w", 0.0))
    return [round(float(r), 2), round(float(g), 2), round(float(b), 2), round(float(a), 3)]


def foliage_stats():
    names = [n for n in dir(ue) if "Foliage" in n or "CrabFoliage" in n]
    sub = None
    err = None
    for candidate in (game_world(), world()):
        if not candidate:
            continue
        try:
            cls = getattr(ue, "CrabFoliageSubsystem", None)
            if cls is None:
                err = "missing class " + ",".join(names)
                break
            getter = getattr(candidate, "get_subsystem", None)
            if getter:
                sub = getter(cls)
            if sub:
                break
        except Exception as exc:
            err = str(exc)
    crab0 = None
    try:
        mpc = ue.load_asset("/Game/IslandStyle/Prototype17/Foliage/MPC_CrabFoliage17.MPC_CrabFoliage17")
        if mpc:
            getter = getattr(game_world(), "get_parameter_collection_instance", None)
            inst = getter(mpc) if getter else None
            if inst:
                crab0 = inst.get_vector_parameter_value("Crab0")
            elif hasattr(ue, "MaterialLibrary"):
                crab0 = ue.MaterialLibrary.get_vector_parameter_value(game_world(), mpc, "Crab0")
    except Exception as exc:
        err = (err or "") + " mpc:" + str(exc)
    crab = color_tuple(crab0)
    stats = {
        "ready": bool(sub) or (crab is not None and abs(crab[3]) > 0.01),
        "python_class": names,
        "error": err,
    }
    if sub:
        stats["interaction_ms"] = round(float(sub.get_interaction_ms()), 4)
        stats["disturbances"] = int(sub.get_active_disturbances())
    if crab is not None:
        stats["crab0"] = crab
    return stats


def swapped_materials():
    rows = []
    for actor in actors(ue.InstancedFoliageActor):
        for comp in actor.get_components_by_class(ue.InstancedStaticMeshComponent):
            mesh = comp.static_mesh.get_name() if comp.static_mesh else ""
            if not any(k in mesh for k in SOFT):
                continue
            mat = comp.get_material(0)
            rows.append({"mesh": mesh, "material": mat.get_name() if mat else None, "n": int(comp.get_instance_count())})
    for actor in actors(ue.StaticMeshActor):
        try:
            mesh = actor.static_mesh_component.static_mesh
            name = mesh.get_name() if mesh else ""
        except Exception:
            continue
        if "Tree" in name or "Palm" in name:
            continue
        if not any(k in name for k in SOFT):
            continue
        mat = actor.static_mesh_component.get_material(0)
        rows.append(
            {
                "mesh": name,
                "label": actor.get_actor_label(),
                "material": mat.get_name() if mat else None,
            }
        )
        if len(rows) > 40:
            break
    return rows


def discover_targets():
    grass = []
    plants = []
    bushes = []
    for actor in actors(ue.InstancedFoliageActor):
        for comp in actor.get_components_by_class(ue.InstancedStaticMeshComponent):
            mesh = comp.static_mesh.get_name() if comp.static_mesh else ""
            count = int(comp.get_instance_count())
            for i in range(count):
                try:
                    xf = comp.get_instance_transform(i, True)
                    loc = xf.translation
                except Exception:
                    continue
                if not in_habitat(loc.x, loc.y, pad=120.0):
                    continue
                row = {"mesh": mesh, "x": float(loc.x), "y": float(loc.y), "z": float(loc.z)}
                if any(k in mesh for k in GRASS_KEYS):
                    grass.append(row)
                elif any(k in mesh for k in PLANT_KEYS):
                    plants.append(row)
    for actor in actors(ue.StaticMeshActor):
        try:
            mesh = actor.static_mesh_component.static_mesh
            name = mesh.get_name() if mesh else ""
        except Exception:
            continue
        if "Tree" in name or "Palm" in name:
            continue
        loc = actor.get_actor_location()
        if not in_habitat(loc.x, loc.y, pad=220.0):
            continue
        row = {"mesh": name, "label": actor.get_actor_label(), "x": float(loc.x), "y": float(loc.y), "z": float(loc.z)}
        if any(k in name for k in BUSH_KEYS):
            bushes.append(row)
        elif any(k in name for k in PLANT_KEYS):
            plants.append(row)
    return {"grass": grass, "plant": plants, "bush": bushes}


def sample(ignore):
    mgr = manager()
    rows = []
    for i in range(mgr.get_animal_count()):
        a = mgr.get_animal(i)
        loc = a.location
        gz = float(mgr.get_ground_height(loc))
        land = trace_z(loc.x, loc.y, ignore)
        rows.append(
            {
                "i": i,
                "state": str(a.state),
                "speed": round(float(a.speed), 3),
                "x": round(float(loc.x), 2),
                "y": round(float(loc.y), 2),
                "z": round(float(loc.z), 3),
                "ground_z": round(gz, 3),
                "land_z": None if land is None else round(land, 3),
                "lift": None if land is None else round(float(loc.z) - land, 3),
                "z_minus_ground": round(float(loc.z) - gz, 3),
                "walkable": bool(mgr.is_walkable(loc)),
            }
        )
    return rows


def nearest_target(rows, targets, max_dist):
    best = None
    for row in rows:
        for target in targets:
            dist = math.hypot(row["x"] - target["x"], row["y"] - target["y"])
            if dist <= max_dist and (best is None or dist < best[0]):
                best = (dist, row, target)
    return best


def look_at(x, y, z, pull=0.0):
    # Keep the camera on the crab from the beach side so leaves do not fill the lens.
    eye = ue.Vector(x + 150.0 + pull * 0.4, y - 175.0 - pull * 0.4, z + 62.0 + pull * 0.15)
    rot = ue.MathLibrary.find_look_at_rotation(eye, ue.Vector(x, y, z + 12.0))
    G["cam"].set_actor_location_and_rotation(eye, rot, False, True)
    G["cam"].camera_component.set_field_of_view(50.0)
    pc = ue.GameplayStatics.get_player_controller(world(), 0)
    pc.set_view_target_with_blend(G["cam"], 0)


def look_at_veg(row, target):
    look_at(row["x"], row["y"], row["z"], pull=40.0)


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
    # Keep the view on the beach so LandWildlife habitats stay awake.
    src = camera_by_label("Life_05_CloseCrab") or camera_by_label("Life_03_RockyShore") or cams[0]
    G["cam"] = cams[0]
    G["cam"].set_actor_location_and_rotation(src.get_actor_location(), src.get_actor_rotation(), False, True)
    G["cam"].camera_component.set_field_of_view(src.camera_component.field_of_view)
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
    note("setup foliage capture")
    note("camera " + str(G["cam"].get_actor_location()))
    note("stats_time " + str(round(float(manager().get_stats().time), 3)))
    note("foliage " + json.dumps(foliage_stats()))


def closest_pair(rows, targets):
    best = None
    for row in rows:
        for target in targets:
            dist = math.hypot(row["x"] - target["x"], row["y"] - target["y"])
            if best is None or dist < best[0]:
                best = (dist, row, target)
    return best


def herd_toward(ignore, target, radius, timeout=28.0):
    mgr = manager()
    end = time.monotonic() + timeout
    last = None
    locked = None
    while time.monotonic() < end:
        rows = sample(ignore)
        nearby = [r for r in rows if math.hypot(r["x"] - target["x"], r["y"] - target["y"]) < 900.0]
        pool = nearby or rows
        if locked is not None:
            match = [r for r in pool if r["i"] == locked]
            row = match[0] if match else min(pool, key=lambda r: math.hypot(r["x"] - target["x"], r["y"] - target["y"]))
        else:
            row = min(pool, key=lambda r: math.hypot(r["x"] - target["x"], r["y"] - target["y"]))
            locked = row["i"]
        dist = math.hypot(row["x"] - target["x"], row["y"] - target["y"])
        last = (dist, row)
        look_at(row["x"], row["y"], row["z"])
        G["herd_rows"] = rows
        if dist <= radius:
            mgr.set_virtual_disturbance(False, ue.Vector(0, 0, 0), ue.Vector(0, 0, 0))
            return last
        dx = row["x"] - target["x"]
        dy = row["y"] - target["y"]
        length = math.hypot(dx, dy) or 1.0
        threat = ue.Vector(row["x"] + dx / length * 170.0, row["y"] + dy / length * 170.0, row["z"])
        # LandWildlife ignores disturbances slower than 40 cm/s.
        vel = ue.Vector(-dx / length * 80.0, -dy / length * 80.0, 0.0)
        mgr.set_virtual_disturbance(True, threat, vel)
        yield
    mgr.set_virtual_disturbance(False, ue.Vector(0, 0, 0), ue.Vector(0, 0, 0))
    return last


def snap_walkable(x, y):
    mgr = manager()
    if mgr.is_walkable(ue.Vector(x, y, 0.0)):
        return x, y
    for radius in range(50, 301, 50):
        for dx, dy in ((radius, 0), (-radius, 0), (0, radius), (0, -radius), (radius, radius), (radius, -radius), (-radius, radius), (-radius, -radius)):
            nx, ny = x + dx, y + dy
            if mgr.is_walkable(ue.Vector(nx, ny, 0.0)):
                return nx, ny
    return None


def walkable_targets(targets):
    kept = []
    for target in targets:
        snapped = snap_walkable(target["x"], target["y"])
        if not snapped:
            continue
        row = dict(target)
        row["x"], row["y"] = snapped
        kept.append(row)
    return kept


def run():
    yield from setup()
    ignore = ignore_soft()
    targets = discover_targets()
    targets = {k: walkable_targets(v) for k, v in targets.items()}
    materials = swapped_materials()
    report = {
        "walkable_cells": int(manager().get_stats().walkable_cells),
        "foliage": foliage_stats(),
        "targets": {k: len(v) for k, v in targets.items()},
        "materials": materials,
        "frames": [],
        "captures": {},
        "events": [],
    }
    note("targets " + json.dumps(report["targets"]))
    note("materials " + json.dumps(materials[:8]))
    seen = {"grass": False, "plant": False, "bush": False, "multi": False, "stationary": False}
    recover_view = None
    end = time.monotonic() + 16.0
    while time.monotonic() < end:
        rows = sample(ignore)
        stats = foliage_stats()
        report["frames"].append({"t": round(time.monotonic() - G["t0"], 3), "animals": rows, "foliage": stats})
        for kind, radius in (("grass", 90.0), ("plant", 110.0), ("bush", 140.0)):
            hit = nearest_target(rows, targets[kind], radius)
            if hit and not seen[kind]:
                dist, row, target = hit
                look_at_veg(row, target)
                yield from wait(0.08)
                yield from shot("react_" + kind)
                report["captures"][kind] = {
                    "row": row,
                    "target": target,
                    "dist": round(dist, 2),
                    "foliage": foliage_stats(),
                }
                seen[kind] = True
                recover_view = (row["x"], row["y"], row["z"])
                note("captured %s dist=%.1f lift=%s" % (kind, dist, row.get("lift")))
        if not seen["multi"]:
            for target in targets["grass"] + targets["bush"] + targets["plant"]:
                close = [r for r in rows if math.hypot(r["x"] - target["x"], r["y"] - target["y"]) < 160.0]
                if len(close) >= 2:
                    look_at_veg(close[0], target)
                    yield from wait(0.08)
                    yield from shot("react_multi")
                    report["captures"]["multi"] = {
                        "close": len(close),
                        "target": target,
                        "rows": close,
                        "foliage": foliage_stats(),
                    }
                    seen["multi"] = True
                    note("captured multi close=%d" % len(close))
                    break
        if not seen["stationary"]:
            paused = [r for r in rows if r["speed"] < 4.0]
            hit = nearest_target(paused, targets["grass"] + targets["plant"] + targets["bush"], 160.0)
            if hit:
                dist, row, target = hit
                look_at_veg(row, target)
                yield from wait(0.08)
                yield from shot("react_stationary")
                report["captures"]["stationary"] = {
                    "row": row,
                    "target": target,
                    "dist": round(dist, 2),
                    "foliage": foliage_stats(),
                }
                seen["stationary"] = True
                note("captured stationary dist=%.1f" % dist)
        if all(seen.values()):
            break
        # Keep a nearby view so habitats do not sleep between captures.
        if rows:
            look_at(rows[0]["x"], rows[0]["y"], rows[0]["z"])
        yield

    # Natural wander stayed on open sand. Herd crabs through remaining vegetation.
    herd_plan = (("grass", 90.0), ("plant", 120.0), ("bush", 150.0))
    rows = sample(ignore)
    for kind, radius in herd_plan:
        if seen[kind] or not targets[kind]:
            continue
        nearby = [t for t in targets[kind] if any(math.hypot(r["x"] - t["x"], r["y"] - t["y"]) < 900.0 for r in rows)]
        pair = closest_pair(rows, nearby or targets[kind])
        if not pair:
            continue
        _dist, _row, target = pair
        note("herd %s toward %s" % (kind, json.dumps(target)))
        result = yield from herd_toward(ignore, target, radius, timeout=50.0)
        rows = sample(ignore)
        report["frames"].append({"t": round(time.monotonic() - G["t0"], 3), "animals": rows, "foliage": foliage_stats(), "herd": kind})
        hit = nearest_target(rows, targets[kind], radius + 20.0)
        if hit:
            dist, row, target = hit
            look_at_veg(row, target)
            yield from wait(0.08)
            yield from shot("react_" + kind)
            report["captures"][kind] = {
                "row": row,
                "target": target,
                "dist": round(dist, 2),
                "foliage": foliage_stats(),
                "herded": True,
            }
            seen[kind] = True
            recover_view = (target["x"], target["y"], row["z"])
            note("captured %s dist=%.1f lift=%s herded" % (kind, dist, row.get("lift")))
        elif result:
            note("herd %s closest %.1f" % (kind, result[0]))

    if not seen["multi"]:
        grass_target = None
        if report["captures"].get("grass"):
            grass_target = report["captures"]["grass"]["target"]
        elif targets["grass"]:
            grass_target = closest_pair(sample(ignore), targets["grass"])[2]
        if grass_target:
            note("herd multi toward grass")
            yield from herd_toward(ignore, grass_target, 90.0, timeout=18.0)
            # Push a second nearby crab toward the same patch.
            rows = sample(ignore)
            others = [r for r in rows if math.hypot(r["x"] - grass_target["x"], r["y"] - grass_target["y"]) > 90.0]
            if others:
                second = min(others, key=lambda r: math.hypot(r["x"] - grass_target["x"], r["y"] - grass_target["y"]))
                end = time.monotonic() + 16.0
                while time.monotonic() < end:
                    rows = sample(ignore)
                    close = [r for r in rows if math.hypot(r["x"] - grass_target["x"], r["y"] - grass_target["y"]) < 160.0]
                    look_at(grass_target["x"], grass_target["y"], rows[0]["z"])
                    if len(close) >= 2:
                        yield from shot("react_multi")
                        report["captures"]["multi"] = {"close": len(close), "target": grass_target, "rows": close, "foliage": foliage_stats(), "herded": True}
                        seen["multi"] = True
                        note("captured multi close=%d" % len(close))
                        break
                    dx = second["x"] - grass_target["x"]
                    dy = second["y"] - grass_target["y"]
                    length = math.hypot(dx, dy) or 1.0
                    threat = ue.Vector(second["x"] + dx / length * 170.0, second["y"] + dy / length * 170.0, second["z"])
                    vel = ue.Vector(-dx / length * 80.0, -dy / length * 80.0, 0.0)
                    manager().set_virtual_disturbance(True, threat, vel)
                    second = min(rows, key=lambda r: math.hypot(r["x"] - grass_target["x"], r["y"] - grass_target["y"]) if r["i"] == second["i"] else 1.0e12)
                    yield
                manager().set_virtual_disturbance(False, ue.Vector(0, 0, 0), ue.Vector(0, 0, 0))

    if not seen["stationary"]:
        end = time.monotonic() + 12.0
        while time.monotonic() < end:
            rows = sample(ignore)
            paused = [r for r in rows if r["speed"] < 4.0]
            hit = nearest_target(paused, targets["grass"] + targets["plant"] + targets["bush"], 180.0)
            if hit:
                dist, row, target = hit
                look_at_veg(row, target)
                yield from wait(0.08)
                yield from shot("react_stationary")
                report["captures"]["stationary"] = {"row": row, "target": target, "dist": round(dist, 2), "foliage": foliage_stats()}
                seen["stationary"] = True
                note("captured stationary dist=%.1f" % dist)
                break
            if rows:
                look_at(rows[0]["x"], rows[0]["y"], rows[0]["z"])
            yield

    manager().set_virtual_disturbance(False, ue.Vector(0, 0, 0), ue.Vector(0, 0, 0))

    if recover_view is None and report["frames"]:
        last = report["frames"][-1]["animals"][0]
        recover_view = (last["x"], last["y"], last["z"])
    if recover_view:
        look_at(recover_view[0], recover_view[1], recover_view[2], pull=140.0)
        yield from shot("react_bent")
        # Move crabs off the patch, then wait for the material to settle.
        leave = time.monotonic() + 10.0
        while time.monotonic() < leave:
            rows = sample(ignore)
            close = [r for r in rows if math.hypot(r["x"] - recover_view[0], r["y"] - recover_view[1]) < 180.0]
            if not close:
                break
            row = close[0]
            dx = row["x"] - recover_view[0]
            dy = row["y"] - recover_view[1]
            length = math.hypot(dx, dy) or 1.0
            threat = ue.Vector(recover_view[0], recover_view[1], row["z"])
            vel = ue.Vector(dx / length * 80.0, dy / length * 80.0, 0.0)
            manager().set_virtual_disturbance(True, threat, vel)
            look_at(recover_view[0], recover_view[1], recover_view[2], pull=140.0)
            yield
        manager().set_virtual_disturbance(False, ue.Vector(0, 0, 0), ue.Vector(0, 0, 0))
        yield from wait(1.6)
        look_at(recover_view[0], recover_view[1], recover_view[2], pull=140.0)
        yield from shot("react_recover")
        report["captures"]["recover"] = foliage_stats()
        note("recover " + json.dumps(report["captures"]["recover"]))
        note("stats_time " + str(round(float(manager().get_stats().time), 3)))

    lifts = []
    ground_err = []
    veg_visits = {"grass": 0, "plant": 0, "bush": 0}
    for frame in report["frames"]:
        for row in frame["animals"]:
            if row.get("lift") is not None:
                lifts.append(row["lift"])
            if row.get("z_minus_ground") is not None:
                ground_err.append(row["z_minus_ground"])
            for kind, radius in (("grass", 90.0), ("plant", 110.0), ("bush", 140.0)):
                if nearest_target([row], targets[kind], radius):
                    veg_visits[kind] += 1
    report["lift"] = {
        "n": len(lifts),
        "min": None if not lifts else round(min(lifts), 3),
        "max": None if not lifts else round(max(lifts), 3),
        "mean_abs": None if not lifts else round(sum(abs(v) for v in lifts) / len(lifts), 3),
        "over_4cm": sum(1 for v in lifts if v > 4.0),
    }
    report["ground"] = {
        "n": len(ground_err),
        "max_abs": None if not ground_err else round(max(abs(v) for v in ground_err), 3),
    }
    report["seen"] = seen
    report["veg_visits"] = veg_visits
    ms = [f["foliage"].get("interaction_ms") for f in report["frames"] if f["foliage"].get("interaction_ms") is not None]
    report["interaction_ms"] = {
        "n": len(ms),
        "max": None if not ms else round(max(ms), 4),
        "mean": None if not ms else round(sum(ms) / len(ms), 4),
    }
    (SAVED / "foliage_capture.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    note("lift " + json.dumps(report["lift"]))
    note("seen " + json.dumps(seen))
    note("visits " + json.dumps(veg_visits))
    note("interaction " + json.dumps(report["interaction_ms"]))
    note("foliage capture done")


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / "foliage_capture.txt").write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.log("LIFE17 capture done")
    cmd("quit")


def tick(_dt):
    try:
        if time.monotonic() - G["t0"] > 600:
            raise TimeoutError("foliage capture timed out")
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

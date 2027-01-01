"""Measure Prototype 17 grass instance height against the landscape. Runtime only. Does not save maps."""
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
CAPTURE = os.environ.get("LIFE17_CAPTURE", "1") != "0"
notes = []
G = {}
PLACEMENTS = [
    ("WestSand", -2600.0, 1400.0, 620.0),
    ("MidSand", -1800.0, 1600.0, 640.0),
    ("EastSand", -1000.0, 1800.0, 560.0),
    ("RockyShore", -3000.0, 1900.0, 520.0),
    ("TideLine", -2000.0, 2200.0, 540.0),
]
KNOWN = [
    {"name": "tuft_west", "mesh": "SM_Grass_Tuft", "x": -2698.4, "y": 1025.1},
    {"name": "meadow_west", "mesh": "SM_Grass_MeadowB", "x": -2616.4, "y": 820.4},
    {"name": "meadow_mid", "mesh": "SM_Grass_MeadowB", "x": -1713.6, "y": 1005.4},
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


def percentile(values, q):
    if not values:
        return None
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    pos = (len(ordered) - 1) * q
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return ordered[lo]
    t = pos - lo
    return ordered[lo] * (1.0 - t) + ordered[hi] * t


def stats(values):
    if not values:
        return None
    return {
        "n": len(values),
        "mean": round(sum(values) / len(values), 3),
        "median": round(percentile(values, 0.5), 3),
        "p10": round(percentile(values, 0.1), 3),
        "p90": round(percentile(values, 0.9), 3),
        "min": round(min(values), 3),
        "max": round(max(values), 3),
    }


def in_habitat(x, y):
    for name, cx, cy, radius in PLACEMENTS:
        if (x - cx) ** 2 + (y - cy) ** 2 <= radius ** 2:
            return name
    return None


def hit_info(hit):
    if not hit:
        return None, None, None
    actor = None
    actor_name = None
    try:
        t = hit.to_tuple()
        z = float(t[4].z)
        actor = t[9] if len(t) > 9 else None
    except Exception:
        try:
            z = float(hit.impact_point.z)
        except Exception:
            return None, None, None
        try:
            actor = hit.get_actor()
        except Exception:
            actor = None
    if actor:
        try:
            actor_name = actor.get_class().get_name()
        except Exception:
            actor_name = str(actor)
    return z, actor_name, actor


def raw_trace(x, y, ignore, z_hint=200.0):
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


def landscape_ignore():
    ignore = []
    land = set()
    for cls_name in ("Landscape", "LandscapeProxy", "LandscapeStreamingProxy"):
        cls = getattr(ue, cls_name, None)
        if cls is None:
            continue
        try:
            land.update(actors(cls))
        except Exception:
            pass
    try:
        for actor in actors(ue.Actor):
            if actor not in land:
                ignore.append(actor)
    except Exception:
        ignore.extend(actors(ue.InstancedFoliageActor))
        ignore.extend(actors(ue.StaticMeshActor))
    return ignore


def trace(x, y, ignore, z_hint=200.0):
    z, actor_name, _actor = raw_trace(x, y, ignore, z_hint)
    if z is None:
        return None, None
    return z, actor_name


def transform_point(xf, local):
    try:
        return ue.MathLibrary.transform_location(xf, local)
    except Exception:
        pass
    try:
        return xf.transform_position(local)
    except Exception:
        pass
    loc = xf.translation
    scale = xf.scale3d
    return ue.Vector(loc.x + local.x * scale.x, loc.y + local.y * scale.y, loc.z + local.z * scale.z)


def mesh_info(mesh):
    bounds = mesh.get_bounds()
    origin = bounds.origin
    extent = bounds.box_extent
    return {
        "origin": [round(float(origin.x), 3), round(float(origin.y), 3), round(float(origin.z), 3)],
        "extent": [round(float(extent.x), 3), round(float(extent.y), 3), round(float(extent.z), 3)],
        "min_z": round(float(origin.z - extent.z), 3),
        "max_z": round(float(origin.z + extent.z), 3),
        "min": ue.Vector(origin.x - extent.x, origin.y - extent.y, origin.z - extent.z),
        "max": ue.Vector(origin.x + extent.x, origin.y + extent.y, origin.z + extent.z),
    }


def aabb_min_z(xf, info):
    lowest = 1.0e9
    mn, mx = info["min"], info["max"]
    for x in (mn.x, mx.x):
        for y in (mn.y, mx.y):
            for z in (mn.z, mx.z):
                wp = transform_point(xf, ue.Vector(x, y, z))
                lowest = min(lowest, float(wp.z))
    return lowest


def hide_crabs():
    try:
        for rig in actors(ue.CrabStrideRig):
            rig.set_actor_hidden_in_game(True)
    except Exception:
        pass
    for actor in actors(ue.LandWildlifeManager):
        actor.set_actor_hidden_in_game(True)
    for actor in actors(ue.SkeletalMeshActor):
        actor.set_actor_hidden_in_game(True)


def camera_by_label(label):
    for actor in actors(ue.CameraActor):
        if actor.get_actor_label() == label:
            return actor
    return None


def frame(spec):
    eye = ue.Vector(*spec["eye"])
    look = ue.Vector(*spec["look"])
    rot = ue.MathLibrary.find_look_at_rotation(eye, look)
    G["cam"].set_actor_location_and_rotation(eye, rot, False, True)
    G["cam"].camera_component.set_field_of_view(spec["fov"])
    pc = ue.GameplayStatics.get_player_controller(world(), 0)
    pc.set_view_target_with_blend(G["cam"], 0)


def shot(name):
    path = SAVED / "captures" / "grass_bury" / PHASE / (name + ".png")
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


def close_camera(name, x, y, land_z):
    return {
        "name": name,
        "x": round(float(x), 2),
        "y": round(float(y), 2),
        "land_z": round(float(land_z), 2),
        "eye": [round(float(x) + 78.0, 2), round(float(y) + 96.0, 2), round(float(land_z) + 34.0, 2)],
        "look": [round(float(x), 2), round(float(y), 2), round(float(land_z) + 3.0, 2)],
        "fov": 40.0,
    }


def wide_camera(name, x, y, land_z):
    return {
        "name": name,
        "x": round(float(x), 2),
        "y": round(float(y), 2),
        "land_z": round(float(land_z), 2),
        "eye": [round(float(x) + 78.0, 2), round(float(y) + 270.0, 2), round(float(land_z) + 80.0, 2)],
        "look": [round(float(x), 2), round(float(y), 2), round(float(land_z) + 14.0, 2)],
        "fov": 46.0,
    }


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
    hide_crabs()
    cmd("r.SetRes 1600x900")
    cmd("r.ScreenPercentage 100")
    cmd("r.AntiAliasingMethod 4")
    yield from wait(3.0)
    note("setup grass bury " + PHASE)


def measure():
    foliage = list(actors(ue.InstancedFoliageActor))
    ignore = landscape_ignore()
    note("landscape ignore actors=%d" % len(ignore))
    meshes = {}
    rows = []
    worst = []
    known_hits = []
    habitat_origin = []
    island_origin = []
    habitat_burial = []
    island_burial = []
    open_shots = {}
    t0 = time.monotonic()
    for actor in foliage:
        for comp in actor.get_components_by_class(ue.InstancedStaticMeshComponent):
            mesh = comp.static_mesh
            name = mesh.get_name() if mesh else ""
            if "Grass" not in name:
                continue
            info = mesh_info(mesh)
            meshes[name] = {k: info[k] for k in ("origin", "extent", "min_z", "max_z")}
            n = int(comp.get_instance_count())
            origin_dz = []
            burial = []
            scale_z = []
            slope_extra = []
            misses = 0
            non_land = 0
            habitat_n = 0
            for i in range(n):
                xf = comp.get_instance_transform(i, True)
                loc = xf.translation
                land_z, actor_name = trace(float(loc.x), float(loc.y), ignore, float(loc.z))
                if land_z is None:
                    misses += 1
                    continue
                if actor_name and "Landscape" not in actor_name:
                    non_land += 1
                    continue
                dz = float(loc.z) - land_z
                root = transform_point(xf, ue.Vector(0.0, 0.0, info["min_z"]))
                bury = land_z - float(root.z)
                origin_dz.append(dz)
                burial.append(bury)
                scale_z.append(float(xf.scale3d.z))
                home = in_habitat(float(loc.x), float(loc.y))
                if home:
                    habitat_n += 1
                    habitat_origin.append(dz)
                    habitat_burial.append(bury)
                else:
                    island_origin.append(dz)
                    island_burial.append(bury)
                near = []
                for ox, oy in ((12.0, 0.0), (-12.0, 0.0), (0.0, 12.0), (0.0, -12.0)):
                    nz, nname = trace(float(loc.x) + ox, float(loc.y) + oy, ignore, land_z)
                    if nz is not None and nname and "Landscape" in nname:
                        near.append(nz)
                extra = 0.0
                if near:
                    extra = max(near) - land_z
                    slope_extra.append(extra)
                sample = {
                    "mesh": name,
                    "i": i,
                    "x": round(float(loc.x), 2),
                    "y": round(float(loc.y), 2),
                    "z": round(float(loc.z), 2),
                    "land_z": round(land_z, 2),
                    "origin_dz": round(dz, 3),
                    "root_z": round(float(root.z), 2),
                    "burial": round(bury, 3),
                    "scale_z": round(float(xf.scale3d.z), 3),
                    "home": home,
                    "hit": actor_name,
                    "slope_extra": round(extra, 3),
                }
                if len(worst) < 12 or bury > worst[-1]["burial"]:
                    worst.append(sample)
                    worst.sort(key=lambda r: r["burial"], reverse=True)
                    worst = worst[:12]
                for known in KNOWN:
                    if known["mesh"] == name and abs(float(loc.x) - known["x"]) < 1.5 and abs(float(loc.y) - known["y"]) < 1.5:
                        known_hits.append(dict(sample, name=known["name"]))
                if home and name not in open_shots:
                    open_shots[name] = sample
                elif name not in open_shots and extra < 4.0:
                    open_shots[name] = sample
            rows.append(
                {
                    "mesh": name,
                    "instances": n,
                    "traced": len(origin_dz),
                    "misses": misses,
                    "non_landscape_hits": non_land,
                    "habitat": habitat_n,
                    "mesh_min_z": info["min_z"],
                    "origin_dz": stats(origin_dz),
                    "burial": stats(burial),
                    "scale_z": stats(scale_z),
                    "slope_extra": stats(slope_extra),
                    "origin_below_2cm": sum(1 for v in origin_dz if v < -2.0),
                    "origin_below_4cm": sum(1 for v in origin_dz if v < -4.0),
                    "burial_over_6cm": sum(1 for v in burial if v > 6.0),
                    "burial_over_8cm": sum(1 for v in burial if v > 8.0),
                    "burial_over_10cm": sum(1 for v in burial if v > 10.0),
                }
            )
            note(
                "mesh %s n=%d traced=%d origin_dz_mean=%.2f burial_mean=%.2f min_z=%.2f"
                % (
                    name,
                    n,
                    len(origin_dz),
                    rows[-1]["origin_dz"]["mean"] if rows[-1]["origin_dz"] else 0.0,
                    rows[-1]["burial"]["mean"] if rows[-1]["burial"] else 0.0,
                    info["min_z"],
                )
            )
    note("measure seconds=%.1f" % (time.monotonic() - t0))
    cameras = []
    used = set()
    for hit in known_hits:
        cameras.append(close_camera(hit["name"], hit["x"], hit["y"], hit["land_z"]))
        used.add(hit["name"])
        if hit["name"] == "tuft_west":
            cameras.append(wide_camera("tuft_west_wide", hit["x"], hit["y"], hit["land_z"]))
    for known in KNOWN:
        if known["name"] in used:
            continue
        land_z, hit_name = trace(known["x"], known["y"], ignore, 200.0)
        if land_z is not None and hit_name and "Landscape" in hit_name:
            cameras.append(close_camera(known["name"], known["x"], known["y"], land_z))
    if worst:
        cameras.append(close_camera("worst_burial", worst[0]["x"], worst[0]["y"], worst[0]["land_z"]))
    for mesh_name, sample in open_shots.items():
        cameras.append(close_camera(mesh_name.replace("SM_Grass_", "").lower(), sample["x"], sample["y"], sample["land_z"]))
    return {
        "meshes": meshes,
        "by_mesh": rows,
        "habitat_origin_dz": stats(habitat_origin),
        "island_origin_dz": stats(island_origin),
        "habitat_burial": stats(habitat_burial),
        "island_burial": stats(island_burial),
        "known": known_hits,
        "worst": worst,
        "open_shots": open_shots,
        "cameras": cameras,
    }


def run():
    yield from setup()
    report = measure()
    out_name = "grass_bury.json" if PHASE == "before" else "grass_bury_%s.json" % PHASE
    (SAVED / out_name).write_text(json.dumps(report, indent=1), encoding="utf-8")
    camera_path = SAVED / "grass_bury_cameras.json"
    if PHASE == "before" or not camera_path.exists():
        camera_path.write_text(json.dumps(report["cameras"], indent=1), encoding="utf-8")
    else:
        report["cameras"] = json.loads(camera_path.read_text(encoding="utf-8"))
    note("wrote " + out_name)
    if CAPTURE:
        for spec in report["cameras"]:
            frame(spec)
            yield from wait(0.35)
            yield from shot(spec["name"])
            note("shot " + spec["name"])
    note("grass bury done")


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / ("grass_bury_%s.txt" % PHASE)).write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.log("LIFE17 capture done")
    cmd("quit")


def tick(_dt):
    try:
        if time.monotonic() - G["t0"] > 720:
            raise TimeoutError("grass bury diagnose timed out")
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

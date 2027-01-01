"""Measure Prototype 17 forest grass seating against landscape, roots and litter. Runtime only."""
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
P07_VIEWS = [
    ("trunk_roots", (-12.11, 6.44, 5.09), (-7.51, 1.85, 5.25), 65.0),
    ("root_ends", (-3.55, 10.26, 4.24), (-3.55, 7.06, 4.62), 60.0),
    ("roots_slope", (-14.78, -0.68, 7.08), (-8.5, 1.0, 5.04), 65.0),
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
        return None, None, None, None
    actor = None
    actor_name = None
    label = None
    try:
        t = hit.to_tuple()
        z = float(t[4].z)
        actor = t[9] if len(t) > 9 else None
    except Exception:
        try:
            z = float(hit.impact_point.z)
        except Exception:
            return None, None, None, None
        try:
            actor = hit.get_actor()
        except Exception:
            actor = None
    if actor:
        try:
            actor_name = actor.get_class().get_name()
        except Exception:
            actor_name = str(actor)
        try:
            label = actor.get_actor_label()
        except Exception:
            label = None
    return z, actor_name, label, actor


def raw_trace(x, y, ignore, z_hint=200.0, up=800.0, down=800.0):
    hit = ue.SystemLibrary.line_trace_single(
        world(),
        ue.Vector(x, y, z_hint + up),
        ue.Vector(x, y, z_hint - down),
        ue.TraceTypeQuery.TRACE_TYPE_QUERY1,
        True,
        ignore or [],
        ue.DrawDebugTrace.NONE,
        True,
    )
    return hit_info(hit)


def landscape_actors():
    land = set()
    for cls_name in ("Landscape", "LandscapeProxy", "LandscapeStreamingProxy"):
        cls = getattr(ue, cls_name, None)
        if cls is None:
            continue
        try:
            land.update(actors(cls))
        except Exception:
            pass
    return land


def landscape_ignore():
    land = landscape_actors()
    ignore = []
    for actor in actors(ue.Actor):
        if actor not in land:
            ignore.append(actor)
    return ignore


def tree_surface_ignore(tree_labels):
    land = landscape_actors()
    ignore = []
    for actor in actors(ue.Actor):
        if actor in land:
            continue
        try:
            label = actor.get_actor_label()
        except Exception:
            label = ""
        if label in tree_labels:
            continue
        ignore.append(actor)
    return ignore


def transform_point(xf, local):
    try:
        return ue.MathLibrary.transform_location(xf, local)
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
        "min_z": float(origin.z - extent.z),
        "max_z": float(origin.z + extent.z),
    }


def tree_actors():
    rows = []
    for actor in actors(ue.StaticMeshActor):
        try:
            mesh = actor.static_mesh_component.static_mesh
            name = mesh.get_name() if mesh else ""
        except Exception:
            name = ""
        label = actor.get_actor_label()
        blob = name + " " + label
        if not any(k in blob for k in ("Tree", "Palm", "Root")):
            continue
        loc = actor.get_actor_location()
        collision = None
        try:
            collision = str(actor.static_mesh_component.get_collision_enabled())
        except Exception:
            collision = None
        rows.append(
            {
                "label": label,
                "mesh": name,
                "x": float(loc.x),
                "y": float(loc.y),
                "z": float(loc.z),
                "collision": collision,
            }
        )
    return rows


def litter_points():
    pts = []
    for actor in actors(ue.InstancedFoliageActor):
        for comp in actor.get_components_by_class(ue.InstancedStaticMeshComponent):
            mesh = comp.static_mesh.get_name() if comp.static_mesh else ""
            if not any(k in mesh for k in ("Litter", "Moss", "Stones", "Plant_")):
                continue
            n = int(comp.get_instance_count())
            for i in range(n):
                loc = comp.get_instance_transform(i, True).translation
                pts.append((float(loc.x), float(loc.y), float(loc.z), mesh))
    return pts


def nearest_xy(points, x, y):
    best = None
    for item in points:
        dx = item[0] - x
        dy = item[1] - y
        dist = math.hypot(dx, dy)
        if best is None or dist < best[0]:
            best = (dist, item)
    return best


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
    path = SAVED / "captures" / "forest_grass" / PHASE / (name + ".png")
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


def close_camera(name, x, y, land_z, lift=48.0):
    return {
        "name": name,
        "eye": [round(float(x) + 78.0, 2), round(float(y) + 96.0, 2), round(float(land_z) + lift, 2)],
        "look": [round(float(x), 2), round(float(y), 2), round(float(land_z) + 4.0, 2)],
        "fov": 42.0,
    }


def down_camera(name, x, y, land_z):
    return {
        "name": name,
        "eye": [round(float(x) + 35.0, 2), round(float(y) + 55.0, 2), round(float(land_z) + 120.0, 2)],
        "look": [round(float(x), 2), round(float(y), 2), round(float(land_z) + 2.0, 2)],
        "fov": 50.0,
    }


def p07_camera(name, eye_m, look_m, fov, land_ignore):
    # Prototype 07 views.json is already Unreal-oriented metres: (x, -y, z).
    eye = [eye_m[0] * 100.0, eye_m[1] * 100.0, eye_m[2] * 100.0]
    look = [look_m[0] * 100.0, look_m[1] * 100.0, look_m[2] * 100.0]
    eye_land, _, _, _ = raw_trace(eye[0], eye[1], land_ignore, eye[2])
    look_land, _, _, _ = raw_trace(look[0], look[1], land_ignore, look[2])
    if eye_land is not None and eye[2] < eye_land + 20.0:
        eye[2] = eye_land + 80.0
    return {
        "name": name,
        "eye": [round(v, 2) for v in eye],
        "look": [round(v, 2) for v in look],
        "fov": fov,
        "eye_land": None if eye_land is None else round(eye_land, 2),
        "look_land": None if look_land is None else round(look_land, 2),
    }


def setup():
    yield from wait(2.0)
    pc = ue.GameplayStatics.get_player_controller(world(), 0)
    cams = actors(ue.CameraActor)
    if not cams:
        raise RuntimeError("no cameras")
    src = camera_by_label("Life_05_CloseCrab") or cams[0]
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
    note("setup forest grass " + PHASE)


def measure():
    land_ignore = landscape_ignore()
    trees = tree_actors()
    tree_labels = {t["label"] for t in trees}
    root_ignore = tree_surface_ignore(tree_labels)
    litter = litter_points()
    note("trees=%d litter=%d" % (len(trees), len(litter)))
    groups = {
        "beach": {"origin_dz": [], "burial": [], "visible": [], "scale_z": [], "root_lift": []},
        "forest": {"origin_dz": [], "burial": [], "visible": [], "scale_z": [], "root_lift": []},
        "near_tree": {"origin_dz": [], "burial": [], "visible": [], "scale_z": [], "root_lift": []},
        "near_litter": {"origin_dz": [], "burial": [], "visible": [], "scale_z": [], "root_lift": []},
        "short_forest": {"origin_dz": [], "burial": [], "visible": [], "scale_z": [], "root_lift": []},
    }
    by_mesh = {}
    samples = []
    near_tree_samples = []
    short_samples = []
    hero_samples = []
    tree_hits = 0
    complex_above = 0
    t0 = time.monotonic()
    for actor in actors(ue.InstancedFoliageActor):
        for comp in actor.get_components_by_class(ue.InstancedStaticMeshComponent):
            mesh = comp.static_mesh
            name = mesh.get_name() if mesh else ""
            if "Grass" not in name:
                continue
            info = mesh_info(mesh)
            n = int(comp.get_instance_count())
            mesh_rows = by_mesh.setdefault(
                name,
                {"mesh": name, "instances": n, "min_z": round(info["min_z"], 3), "max_z": round(info["max_z"], 3), "origin_dz": [], "burial": [], "visible": [], "scale_z": []},
            )
            step = 1 if n <= 2500 else max(1, n // 1200)
            for i in range(0, n, step):
                xf = comp.get_instance_transform(i, True)
                loc = xf.translation
                land_z, land_name, _, _ = raw_trace(float(loc.x), float(loc.y), land_ignore, float(loc.z))
                if land_z is None or not land_name or "Landscape" not in land_name:
                    continue
                vis_z, vis_name, vis_label, _ = raw_trace(
                    float(loc.x), float(loc.y), root_ignore, land_z, up=45.0, down=25.0
                )
                root = transform_point(xf, ue.Vector(0.0, 0.0, info["min_z"]))
                top = transform_point(xf, ue.Vector(0.0, 0.0, info["max_z"]))
                dz = float(loc.z) - land_z
                bury = land_z - float(root.z)
                visible = float(top.z) - land_z
                root_lift = 0.0
                if vis_z is not None and vis_label in tree_labels:
                    tree_hits += 1
                    root_lift = vis_z - land_z
                    if root_lift > 2.0:
                        complex_above += 1
                home = in_habitat(float(loc.x), float(loc.y))
                tree_near = nearest_xy([(t["x"], t["y"], t["z"], t["label"]) for t in trees], float(loc.x), float(loc.y))
                litter_near = nearest_xy(litter, float(loc.x), float(loc.y))
                forest = (not home) and land_z > 280.0
                keys = []
                if home:
                    keys.append("beach")
                if forest:
                    keys.append("forest")
                if tree_near and tree_near[0] < 350.0:
                    keys.append("near_tree")
                if litter_near and litter_near[0] < 45.0:
                    keys.append("near_litter")
                if forest and visible < 12.0:
                    keys.append("short_forest")
                for key in keys:
                    groups[key]["origin_dz"].append(dz)
                    groups[key]["burial"].append(bury)
                    groups[key]["visible"].append(visible)
                    groups[key]["scale_z"].append(float(xf.scale3d.z))
                    groups[key]["root_lift"].append(root_lift)
                mesh_rows["origin_dz"].append(dz)
                mesh_rows["burial"].append(bury)
                mesh_rows["visible"].append(visible)
                mesh_rows["scale_z"].append(float(xf.scale3d.z))
                sample = {
                    "mesh": name,
                    "x": round(float(loc.x), 1),
                    "y": round(float(loc.y), 1),
                    "z": round(float(loc.z), 2),
                    "land_z": round(land_z, 2),
                    "origin_dz": round(dz, 3),
                    "burial": round(bury, 3),
                    "visible": round(visible, 2),
                    "scale_z": round(float(xf.scale3d.z), 3),
                    "tree_dist": None if not tree_near else round(tree_near[0], 1),
                    "tree": None if not tree_near else tree_near[1][3],
                    "litter_dist": None if not litter_near else round(litter_near[0], 1),
                    "first_hit": vis_name,
                    "first_label": vis_label,
                    "root_lift": round(root_lift, 2),
                }
                if forest and len(samples) < 24:
                    samples.append(sample)
                if tree_near and tree_near[0] < 350.0:
                    near_tree_samples.append(sample)
                if forest and visible < 12.0:
                    short_samples.append(sample)
                if tree_near and tree_near[1][3] == "TreeHero_002" and tree_near[0] < 280.0:
                    hero_samples.append(sample)
    litter_dz = []
    litter_step = max(1, len(litter) // 200)
    for item in litter[::litter_step]:
        land_z, land_name, _, _ = raw_trace(item[0], item[1], land_ignore, item[2])
        if land_z is None or not land_name or "Landscape" not in land_name:
            continue
        litter_dz.append(item[2] - land_z)
    note("measure seconds=%.1f tree_hits=%d complex_above=%d" % (time.monotonic() - t0, tree_hits, complex_above))
    summary = {}
    for key, row in groups.items():
        summary[key] = {name: stats(vals) for name, vals in row.items()}
        if row["origin_dz"]:
            note(
                "%s n=%d origin_dz=%.2f burial=%.2f visible=%.2f root_lift=%.2f"
                % (
                    key,
                    len(row["origin_dz"]),
                    summary[key]["origin_dz"]["mean"],
                    summary[key]["burial"]["mean"],
                    summary[key]["visible"]["mean"],
                    summary[key]["root_lift"]["mean"],
                )
            )
    mesh_summary = []
    for name, row in by_mesh.items():
        mesh_summary.append(
            {
                "mesh": name,
                "instances": row["instances"],
                "min_z": row["min_z"],
                "max_z": row["max_z"],
                "origin_dz": stats(row["origin_dz"]),
                "burial": stats(row["burial"]),
                "visible": stats(row["visible"]),
                "scale_z": stats(row["scale_z"]),
            }
        )
    cameras = [p07_camera(name, eye, look, fov, land_ignore) for name, eye, look, fov in P07_VIEWS]
    cameras.append(
        {
            "name": "root_ends_close",
            "eye": [-355.0, 900.0, 510.0],
            "look": [-355.0, 706.0, 456.0],
            "fov": 50.0,
        }
    )
    open_hero = [s for s in hero_samples if s.get("root_lift", 0.0) <= 0.5 and s["land_z"] < 530.0]
    open_hero.sort(key=lambda s: s["tree_dist"])
    if open_hero:
        sample = open_hero[0]
        cameras.append(
            {
                "name": "hero_tuft",
                "eye": [round(sample["x"] - 86.0, 2), round(sample["y"] + 112.0, 2), round(sample["land_z"] + 36.0, 2)],
                "look": [sample["x"], sample["y"], round(sample["land_z"] + 3.0, 2)],
                "fov": 40.0,
            }
        )
        cameras.append(
            {
                "name": "hero_tuft_wide",
                "eye": [round(sample["x"] - 150.0, 2), round(sample["y"] + 190.0, 2), round(sample["land_z"] + 78.0, 2)],
                "look": [sample["x"], sample["y"], round(sample["land_z"] + 6.0, 2)],
                "fov": 48.0,
            }
        )
    near_root = [s for s in near_tree_samples if s.get("root_lift", 0.0) > 2.0]
    near_root.sort(key=lambda s: (0 if s.get("tree") == "TreeHero_002" else 1, -s.get("root_lift", 0.0), s["tree_dist"]))
    litter_samples = [s for s in hero_samples if s.get("litter_dist") is not None and s["litter_dist"] < 55.0 and s["land_z"] < 530.0]
    if litter_samples:
        sample = litter_samples[0]
        cameras.append(
            {
                "name": "forest_litter",
                "eye": [round(sample["x"] - 100.0, 2), round(sample["y"] + 130.0, 2), round(sample["land_z"] + 52.0, 2)],
                "look": [sample["x"], sample["y"], round(sample["land_z"] + 4.0, 2)],
                "fov": 44.0,
            }
        )
    note("litter_dz mean=%.2f" % ((sum(litter_dz) / len(litter_dz)) if litter_dz else 0.0))
    return {
        "trees": trees,
        "groups": summary,
        "by_mesh": mesh_summary,
        "samples": samples,
        "near_tree_samples": near_tree_samples[:40],
        "hero_samples": hero_samples[:40],
        "short_samples": short_samples[:20],
        "root_lift_samples": near_root[:20],
        "litter_origin_dz": stats(litter_dz),
        "tree_hits": tree_hits,
        "complex_above": complex_above,
        "cameras": cameras,
    }


def run():
    yield from setup()
    report = measure()
    out_name = "forest_grass.json" if PHASE == "before" else "forest_grass_%s.json" % PHASE
    (SAVED / out_name).write_text(json.dumps(report, indent=1), encoding="utf-8")
    camera_path = SAVED / "forest_grass_cameras.json"
    camera_path.write_text(json.dumps(report["cameras"], indent=1), encoding="utf-8")
    note("wrote " + out_name)
    if CAPTURE:
        for spec in report["cameras"]:
            frame(spec)
            yield from wait(0.4)
            yield from shot(spec["name"])
            note("shot " + spec["name"])
    note("forest grass done")


def finish():
    ue.unregister_slate_post_tick_callback(G["h"])
    (SAVED / ("forest_grass_%s.txt" % PHASE)).write_text("\n".join(notes) + "\n", encoding="utf-8")
    ue.EditorPythonScripting.set_keep_python_script_alive(False)
    ue.log("LIFE17 capture done")
    cmd("quit")


def tick(_dt):
    try:
        if time.monotonic() - G["t0"] > 720:
            raise TimeoutError("forest grass diagnose timed out")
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

"""Read-only provenance dump for Prototype 12.4 and 13 rock actors."""
import json
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype13_1"
MAPS = {
    "Prototype12_4": "/Game/IslandStyle/Prototype12_4/L_WaterPatternLab",
    "Prototype13": "/Game/IslandStyle/Prototype13/L_GroundLab",
    "Prototype13_Multi": "/Game/IslandStyle/Prototype13/L_GroundLab_Multi",
}
# Beach-approach and sailing-reef cameras look toward the lagoon from +Y.
# Foreground water is roughly y > 40 m, z near or below the waterline.
VIEWS = {
    "01_BeachApproach": dict(eye=[-16.0, 76.0, 5.0], target=[-16.0, 24.0, 3.5]),
    "08_SailingReef": dict(eye=[-14.0, 82.0, 5.5], target=[-22.0, 62.0, -1.0]),
}


def mesh_info(actor):
    meshes = []
    for comp in actor.get_components_by_class(ue.StaticMeshComponent):
        mesh = comp.get_editor_property("static_mesh")
        meshes.append(mesh.get_path_name() if mesh else None)
    for comp in actor.get_components_by_class(ue.InstancedStaticMeshComponent):
        mesh = comp.get_editor_property("static_mesh")
        meshes.append({
            "instanced": mesh.get_path_name() if mesh else None,
            "count": int(comp.get_instance_count()),
        })
    return meshes


def looks_like_rock(actor, meshes):
    label = actor.get_actor_label()
    cls = actor.get_class().get_name()
    blob = " ".join([label, cls] + [str(m) for m in meshes]).lower()
    keys = ("rock", "basalt", "stone", "boulder", "pebble", "rubble", "cliff", "uw_rock", "sm_rock")
    return any(k in blob for k in keys)


def dist_point_to_segment(p, a, b):
    ab = [b[i] - a[i] for i in range(3)]
    ap = [p[i] - a[i] for i in range(3)]
    denom = sum(v * v for v in ab) or 1.0
    t = max(0.0, min(1.0, sum(ap[i] * ab[i] for i in range(3)) / denom))
    closest = [a[i] + ab[i] * t for i in range(3)]
    d = sum((p[i] - closest[i]) ** 2 for i in range(3)) ** 0.5
    return d, t


def dump_map(path):
    check = ue.EditorLoadingAndSavingUtils.load_map(path)
    if not check:
        raise RuntimeError("load " + path)
    eas = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    actors = []
    rocks = []
    for actor in eas.get_all_level_actors():
        loc = actor.get_actor_location()
        rot = actor.get_actor_rotation()
        scale = actor.get_actor_scale3d()
        meshes = mesh_info(actor)
        row = dict(
            label=actor.get_actor_label(),
            name=actor.get_name(),
            cls=actor.get_class().get_name(),
            loc_m=[round(loc.x / 100.0, 3), round(loc.y / 100.0, 3), round(loc.z / 100.0, 3)],
            rot=[round(rot.pitch, 2), round(rot.yaw, 2), round(rot.roll, 2)],
            scale=[round(scale.x, 3), round(scale.y, 3), round(scale.z, 3)],
            hidden=bool(actor.is_hidden_ed()),
            meshes=meshes,
        )
        actors.append(row)
        if looks_like_rock(actor, meshes):
            rocks.append(row)
    cameras = [a for a in actors if a["cls"] == "CameraActor"]
    land = [a for a in eas.get_all_level_actors() if isinstance(a, ue.LandscapeProxy)]
    landscape = None
    if land:
        mat = land[0].get_editor_property("landscape_material")
        landscape = mat.get_path_name() if mat else None
    foreground = []
    for rock in rocks:
        p = rock["loc_m"]
        hits = {}
        for view_name, view in VIEWS.items():
            d, t = dist_point_to_segment(p, view["eye"], view["target"])
            hits[view_name] = dict(distance_m=round(d, 2), along=round(t, 3))
        near_view = min(hits[v]["distance_m"] for v in hits)
        in_water = p[2] < 2.5 and p[1] > 35.0
        if in_water or near_view < 18.0:
            foreground.append(dict(rock, views=hits, near_view_m=round(near_view, 2), in_water=in_water))
    foreground.sort(key=lambda r: (r["loc_m"][1], r["loc_m"][0]))
    return dict(
        world=path,
        actors=len(actors),
        landscape=landscape,
        cameras=[c["label"] for c in cameras],
        rock_count=len(rocks),
        rocks=rocks,
        foreground=foreground,
    )


def inspect():
    SAVED.mkdir(parents=True, exist_ok=True)
    report = {name: dump_map(path) for name, path in MAPS.items()}
    keys_124 = {(r["label"], tuple(r["loc_m"]), tuple(r["scale"])) for r in report["Prototype12_4"]["rocks"]}
    keys_13 = {(r["label"], tuple(r["loc_m"]), tuple(r["scale"])) for r in report["Prototype13"]["rocks"]}
    report["compare"] = dict(
        rocks_only_in_13=sorted(list(keys_13 - keys_124)),
        rocks_only_in_124=sorted(list(keys_124 - keys_13)),
        shared=len(keys_124 & keys_13),
        count_124=len(keys_124),
        count_13=len(keys_13),
    )
    (SAVED / "rock_provenance.json").write_text(json.dumps(report, indent=1, default=str))
    ue.log("GROUND13_1 provenance " + json.dumps(report["compare"], default=str))
    ue.log("GROUND13_1 foreground13 " + json.dumps([
        dict(label=r["label"], loc=r["loc_m"], mesh=r["meshes"], near=r["near_view_m"])
        for r in report["Prototype13"]["foreground"]
    ], default=str))


inspect()

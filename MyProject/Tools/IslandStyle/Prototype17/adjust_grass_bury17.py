"""Seat Prototype 17 grass origins on the live landscape. Saves only L_WildlifeLab."""
import json
from pathlib import Path

import unreal as ue

ROOT = "/Game/IslandStyle/Prototype17"
LEVEL = ROOT + "/L_WildlifeLab"
SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype17"
MIN_RAISE = 0.15


def check(ok, op):
    if not ok:
        raise RuntimeError("LIFE17: " + op)
    return ok


def actors():
    return ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors()


def hit_info(hit):
    if not hit:
        return None, None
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
            return None, None
        try:
            actor = hit.get_actor()
        except Exception:
            actor = None
    if actor:
        try:
            actor_name = actor.get_class().get_name()
        except Exception:
            actor_name = str(actor)
    return z, actor_name


def landscape_ignore(world_actors):
    ignore = []
    for actor in world_actors:
        name = actor.get_class().get_name()
        if "Landscape" not in name:
            ignore.append(actor)
    return ignore


def trace_landscape(world, x, y, z_hint, ignore):
    hit = ue.SystemLibrary.line_trace_single(
        world,
        ue.Vector(x, y, z_hint + 800.0),
        ue.Vector(x, y, z_hint - 800.0),
        ue.TraceTypeQuery.TRACE_TYPE_QUERY1,
        True,
        ignore,
        ue.DrawDebugTrace.NONE,
        True,
    )
    z, actor_name = hit_info(hit)
    if z is None or not actor_name or "Landscape" not in actor_name:
        return None
    return z


def make_transform(xf, z):
    loc = xf.translation
    rot = xf.rotation.rotator()
    scale = xf.scale3d
    return ue.Transform(ue.Vector(loc.x, loc.y, z), rot, scale)


def update_instance(comp, index, xf):
    try:
        return bool(comp.update_instance_transform(index, xf, True, False, True))
    except TypeError:
        return bool(comp.update_instance_transform(index, xf, True, True))


def build():
    les = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
    check(les.load_level(LEVEL), "load map")
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    check(world.get_path_name().startswith(ROOT), "unexpected world " + world.get_path_name())
    world_actors = actors()
    ignore = landscape_ignore(world_actors)
    report = {"meshes": [], "raised": 0, "kept": 0, "misses": 0, "failed": 0}
    for actor in world_actors:
        if not isinstance(actor, ue.InstancedFoliageActor):
            continue
        actor.modify()
        for comp in actor.get_components_by_class(ue.InstancedStaticMeshComponent):
            mesh = comp.static_mesh
            name = mesh.get_name() if mesh else ""
            if "Grass" not in name:
                continue
            comp.modify()
            n = int(comp.get_instance_count())
            raised = 0
            kept = 0
            misses = 0
            failed = 0
            lifts = []
            for i in range(n):
                xf = comp.get_instance_transform(i, True)
                loc = xf.translation
                land_z = trace_landscape(world, float(loc.x), float(loc.y), float(loc.z), ignore)
                if land_z is None:
                    misses += 1
                    continue
                lift = land_z - float(loc.z)
                if lift < MIN_RAISE:
                    kept += 1
                    continue
                new_xf = make_transform(xf, land_z)
                if not update_instance(comp, i, new_xf):
                    failed += 1
                    continue
                raised += 1
                lifts.append(lift)
            if n:
                last = comp.get_instance_transform(n - 1, True)
                update_instance(comp, n - 1, last)
            row = {
                "mesh": name,
                "instances": n,
                "raised": raised,
                "kept": kept,
                "misses": misses,
                "failed": failed,
                "lift_mean": round(sum(lifts) / len(lifts), 3) if lifts else 0.0,
                "lift_min": round(min(lifts), 3) if lifts else 0.0,
                "lift_max": round(max(lifts), 3) if lifts else 0.0,
            }
            report["meshes"].append(row)
            report["raised"] += raised
            report["kept"] += kept
            report["misses"] += misses
            report["failed"] += failed
            ue.log("LIFE17 grass seat %s raised=%d kept=%d miss=%d fail=%d" % (name, raised, kept, misses, failed))
    check(report["failed"] == 0, "instance updates failed")
    check(report["raised"] > 0, "no grass instances raised")
    check(ue.EditorLoadingAndSavingUtils.save_map(world, LEVEL), "save map")
    SAVED.mkdir(parents=True, exist_ok=True)
    (SAVED / "grass_bury_adjust.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    ue.log("LIFE17 grass bury adjust " + json.dumps(report))


build()

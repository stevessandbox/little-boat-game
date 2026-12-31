"""Read-only dump of Prototype 13.2 and AquaticLife before Prototype 14."""
import json
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype14"
MAP = "/Game/IslandStyle/Prototype13_2/L_GroundLab"
HYBRID = "/Game/IslandStyle/Prototype13_2/Materials/MI_Ground13_2_Hybrid"
COMBINED = "/Game/IslandStyle/Prototype13_2/Materials/MI_Ground13_2_Combined"


def stats(mat):
    s = ue.MaterialEditingLibrary.get_statistics(mat)
    return {
        "instructions": int(s.get_editor_property("num_pixel_shader_instructions")),
        "samplers": int(s.get_editor_property("num_samplers")),
        "vertex": int(s.get_editor_property("num_vertex_shader_instructions")),
    }


def load_map():
    les = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
    les.load_level(MAP)
    return ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()


def sample_ground(world, points):
    rows = []
    for x, y in points:
        hit = ue.SystemLibrary.line_trace_single(
            world,
            ue.Vector(x, y, 8000),
            ue.Vector(x, y, -4000),
            ue.TraceTypeQuery.TRACE_TYPE_QUERY1,
            True,
            [],
            ue.DrawDebugTrace.NONE,
            True,
        )
        row = {"xy_m": [round(x / 100, 2), round(y / 100, 2)], "hit": bool(hit)}
        if hit:
            row["z_m"] = round(hit.to_tuple()[4].z / 100, 3)
            row["normal_z"] = round(hit.to_tuple()[6].z, 3)
            actor = hit.to_tuple()[9]
            row["actor"] = actor.get_actor_label() if actor else None
        rows.append(row)
    return rows


def inspect():
    SAVED.mkdir(parents=True, exist_ok=True)
    world = load_map()
    eas = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    actors = eas.get_all_level_actors()
    land = next(a for a in actors if isinstance(a, ue.LandscapeProxy))
    water = next(a for a in actors if isinstance(a, ue.WaterBody))
    life = [a for a in actors if a.get_class().get_name() == "AquaticLifeManager"]
    rocks = []
    for a in actors:
        if not isinstance(a, ue.StaticMeshActor):
            continue
        label = a.get_actor_label()
        if any(k in label for k in ("Rock", "Boulder", "Pebble", "Cliff", "Submerged")):
            loc = a.get_actor_location()
            rocks.append({
                "label": label,
                "mesh": a.static_mesh_component.static_mesh.get_name() if a.static_mesh_component.static_mesh else None,
                "loc_m": [round(loc.x / 100, 2), round(loc.y / 100, 2), round(loc.z / 100, 2)],
            })
    hybrid = ue.load_asset(HYBRID)
    combined = ue.load_asset(COMBINED)
    beach = []
    for x in range(-3200, 400, 400):
        for y in range(800, 5200, 400):
            beach.append((x, y))
    report = {
        "map": MAP,
        "actors": len(actors),
        "landscape": land.get_editor_property("landscape_material").get_path_name(),
        "water": water.get_water_body_component().get_water_material().get_path_name(),
        "aquatic_managers": [a.get_actor_label() for a in life],
        "hybrid": {"path": hybrid.get_path_name(), "parent": hybrid.get_editor_property("parent").get_path_name(), "stats": stats(hybrid)},
        "combined": {"path": combined.get_path_name(), "parent": combined.get_editor_property("parent").get_path_name(), "stats": stats(combined)},
        "rocks": rocks,
        "ground_samples": sample_ground(world, beach),
        "aquatic_plugin": ue.load_class(None, "/Script/AquaticLife.AquaticLifeManager") is not None,
        "land_plugin_present": ue.load_class(None, "/Script/LandWildlife.LandWildlifeManager") is not None,
    }
    (SAVED / "inspect_before.json").write_text(json.dumps(report, indent=1))
    ue.log("LIFE14 inspect actors=%s landscape=%s rocks=%s samples=%s" % (
        report["actors"], report["landscape"], len(rocks), len(report["ground_samples"])))


inspect()

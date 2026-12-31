"""Read-only inspection of the saved Prototype 14 wildlife lab."""
import json
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype14_1"
MAP = "/Game/IslandStyle/Prototype14/L_WildlifeLab"
LIFE = "/Game/IslandStyle/Prototype14/LandWildlife"
PLACES = {
    "WestSand": (-2600.0, 1400.0),
    "MidSand": (-1800.0, 1600.0),
    "EastSand": (-1000.0, 1800.0),
    "RockyShore": (-3000.0, 1900.0),
    "TideLine": (-2000.0, 2200.0),
}


def vec(v):
    return [round(v.x, 2), round(v.y, 2), round(v.z, 2)]


def load_map():
    les = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
    les.load_level(MAP)
    return ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()


def asset_info(path):
    a = ue.load_asset(path)
    if not a:
        return {"path": path, "loaded": False}
    info = {"path": a.get_path_name(), "loaded": True, "class": a.get_class().get_name()}
    if isinstance(a, ue.StaticMesh):
        bounds = a.get_bounding_box()
        info["bounds_min"] = vec(bounds.min)
        info["bounds_max"] = vec(bounds.max)
        info["materials"] = [str(m.material_slot_name) for m in a.static_materials]
        info["nanite"] = bool(a.get_editor_property("nanite_settings").get_editor_property("enabled"))
        try:
            info["lod0_verts"] = a.get_num_vertices(0)
            info["lod0_tris"] = a.get_num_triangles(0)
        except Exception as exc:
            info["mesh_query_error"] = str(exc)
    if isinstance(a, ue.MaterialInterface):
        stats = ue.MaterialEditingLibrary.get_statistics(a)
        info["pixel"] = int(stats.get_editor_property("num_pixel_shader_instructions"))
        info["vertex"] = int(stats.get_editor_property("num_vertex_shader_instructions"))
        if isinstance(a, ue.Material):
            info["used_with_ism"] = bool(a.get_editor_property("used_with_instanced_static_meshes"))
        if isinstance(a, ue.MaterialInstanceConstant):
            parent = a.get_editor_property("parent")
            info["parent"] = parent.get_path_name() if parent else None
    return info


def dump_ism(mgr):
    rows = []
    comps = mgr.get_components_by_class(ue.InstancedStaticMeshComponent)
    for c in comps:
        mesh = c.static_mesh
        mats = []
        for i in range(c.get_num_materials()):
            m = c.get_material(i)
            mats.append(m.get_path_name() if m else None)
        instances = []
        for i in range(c.get_instance_count()):
            t = c.get_instance_transform(i, True)
            loc = t.translation
            scale = t.scale3d
            instances.append({
                "i": i,
                "loc": vec(loc),
                "scale": vec(scale),
                "rot": [round(t.rotation.rotator().pitch, 2), round(t.rotation.rotator().yaw, 2), round(t.rotation.rotator().roll, 2)],
            })
        rows.append({
            "name": c.get_name(),
            "registered": bool(c.is_registered()) if hasattr(c, "is_registered") else True,
            "visible": bool(c.is_visible()),
            "hidden_in_game": bool(c.get_editor_property("hidden_in_game")),
            "mesh": mesh.get_path_name() if mesh else None,
            "materials": mats,
            "instance_count": c.get_instance_count(),
            "custom_data_floats": int(c.get_editor_property("num_custom_data_floats")),
            "cull_start": int(c.get_editor_property("instance_start_cull_distance")),
            "cull_end": int(c.get_editor_property("instance_end_cull_distance")),
            "collision": str(c.get_collision_enabled()),
            "world_location": vec(c.get_world_location()),
            "absolute_location": bool(c.get_editor_property("absolute_location")),
            "instances": instances,
        })
    return rows


def inspect():
    SAVED.mkdir(parents=True, exist_ok=True)
    world = load_map()
    eas = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    actors = eas.get_all_level_actors()
    land = next(a for a in actors if isinstance(a, ue.LandscapeProxy))
    water = next(a for a in actors if isinstance(a, ue.WaterBody))
    managers = [a for a in actors if a.get_class().get_name() == "LandWildlifeManager"]
    aquatic = [a.get_actor_label() for a in actors if a.get_class().get_name() == "AquaticLifeManager"]
    cameras = []
    for a in actors:
        if isinstance(a, ue.CameraActor) and a.get_actor_label().startswith("Life_"):
            loc = a.get_actor_location()
            rot = a.get_actor_rotation()
            cameras.append({
                "label": a.get_actor_label(),
                "loc": vec(loc),
                "rot": [round(rot.pitch, 2), round(rot.yaw, 2), round(rot.roll, 2)],
                "fov": float(a.camera_component.field_of_view),
            })
    pop = ue.load_asset(LIFE + "/Regions/ShelteredIsle/DA_Population_BeachCrabs")
    placements = []
    if pop:
        for p in pop.get_editor_property("placements"):
            c = p.get_editor_property("center")
            placements.append({
                "label": str(p.get_editor_property("label")),
                "center": vec(c),
                "radius": float(p.get_editor_property("radius")),
                "count": int(p.get_editor_property("count")),
                "variant": int(p.get_editor_property("variant")),
                "species": p.get_editor_property("species").get_path_name() if p.get_editor_property("species") else None,
            })
    mgr_rows = []
    for mgr in managers:
        animals = []
        for i in range(mgr.get_animal_count()):
            a = mgr.get_animal(i)
            animals.append({
                "i": a.index,
                "place": str(a.placement),
                "state": str(a.state),
                "loc": vec(a.location),
            })
        nearest = {}
        for label, (x, y) in PLACES.items():
            best = None
            for animal in animals:
                dx = animal["loc"][0] - x
                dy = animal["loc"][1] - y
                d = (dx * dx + dy * dy) ** 0.5
                if best is None or d < best:
                    best = d
            nearest[label] = None if best is None else round(best, 1)
        cam_near = []
        for cam in cameras:
            best = None
            who = None
            for animal in animals:
                dx = animal["loc"][0] - cam["loc"][0]
                dy = animal["loc"][1] - cam["loc"][1]
                dz = animal["loc"][2] - cam["loc"][2]
                d = (dx * dx + dy * dy + dz * dz) ** 0.5
                if best is None or d < best:
                    best, who = d, animal["i"]
            cam_near.append({"camera": cam["label"], "nearest_animal": who, "distance_cm": None if best is None else round(best, 1)})
        st = mgr.get_stats()
        mgr_rows.append({
            "label": mgr.get_actor_label(),
            "loc": vec(mgr.get_actor_location()),
            "population": mgr.get_editor_property("population").get_path_name() if mgr.get_editor_property("population") else None,
            "stats": {
                "animals": st.animals, "batches": st.batches, "shelters": st.shelters,
                "walkable": st.walkable_cells, "disturbances": st.disturbances,
            },
            "animals": animals,
            "nearest_to_placement_cm": nearest,
            "camera_nearest": cam_near,
            "ism": dump_ism(mgr),
        })
    report = {
        "map": MAP,
        "actors": len(actors),
        "landscape": land.get_editor_property("landscape_material").get_path_name(),
        "water": water.get_water_body_component().get_water_material().get_path_name(),
        "aquatic": aquatic,
        "land_plugin": ue.load_class(None, "/Script/LandWildlife.LandWildlifeManager") is not None,
        "managers": mgr_rows,
        "cameras": cameras,
        "placements": placements,
        "assets": {
            "mesh": asset_info(LIFE + "/Meshes/SM_Crab_Beach"),
            "master": asset_info(LIFE + "/Materials/M_Crab"),
            "coral": asset_info(LIFE + "/Materials/MI_Crab_Coral"),
            "sand": asset_info(LIFE + "/Materials/MI_Crab_Sand"),
            "rock": asset_info(LIFE + "/Materials/MI_Crab_Rock"),
            "species": asset_info(LIFE + "/Species/DA_Crab_Beach"),
            "habitat": asset_info(LIFE + "/Habitats/DA_Habitat_Beach"),
            "population": asset_info(LIFE + "/Regions/ShelteredIsle/DA_Population_BeachCrabs"),
        },
    }
    (SAVED / "inspect_map.json").write_text(json.dumps(report, indent=1, default=str))
    ue.log("LIFE141 inspect managers=%s cameras=%s animals=%s" % (
        len(managers), len(cameras), mgr_rows[0]["stats"]["animals"] if mgr_rows else 0))


inspect()

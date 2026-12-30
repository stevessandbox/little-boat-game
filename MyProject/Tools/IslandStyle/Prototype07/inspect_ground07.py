"""Read-only inspection of the Prototype 06 map: terrain heights, trees, roots and foliage."""
import json
import os
import struct
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype07"
TAG = os.environ.get("GROUND07_TAG", "before")
MAP = {"before": "/Game/IslandStyle/Prototype06/L_ShelteredIsle_GroundPolish",
       "after": "/Game/IslandStyle/Prototype07/L_ShelteredIsle_GroundIntegration"}[TAG]
MEL = ue.MaterialEditingLibrary
sub = ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)


def stats(mat):
    s = MEL.get_statistics(mat)
    return {k: s.get_editor_property(k) for k in ("num_pixel_shader_instructions", "num_vertex_shader_instructions", "num_pixel_texture_samples")}


def main():
    if not ue.EditorLoadingAndSavingUtils.load_map(MAP):
        raise RuntimeError("load " + MAP)
    out = dict(map=MAP, trees=[], foliage=[], counts={})
    actors = ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors()
    out["actors"] = len(actors)
    for a in actors:
        if isinstance(a, ue.Landscape):
            ls = ue.get_editor_subsystem(ue.LandscapeEditorSubsystem)
            m = a.get_editor_property("landscape_material")
            loc, sc, res = a.get_actor_location(), a.get_actor_scale3d(), ls.get_landscape_resolution(a)
            out["landscape"] = dict(material=m.get_path_name(), loc=[loc.x, loc.y, loc.z], scale=sc.x, res=[res.x, res.y], stats=stats(m))
            if TAG == "before":
                h = list(ls.get_heightmap_data(a, "Layer"))
                (SAVED / "heights.bin").write_bytes(struct.pack(f"{len(h)}f", *h))
        elif isinstance(a, ue.InstancedFoliageActor):
            for c in a.get_components_by_class(ue.InstancedStaticMeshComponent):
                out["foliage"].append(dict(cls=c.get_class().get_name(), mesh=c.static_mesh.get_path_name(), n=c.get_instance_count(),
                                           cull=c.get_editor_property("instance_end_cull_distance"),
                                           wpo=c.get_editor_property("evaluate_world_position_offset"),
                                           wpo_off=c.get_editor_property("world_position_offset_disable_distance"),
                                           collision=str(c.get_collision_enabled())))
        elif isinstance(a, ue.StaticMeshActor):
            c = a.static_mesh_component
            sm = c.static_mesh
            n = sm.get_name()
            out["counts"][n] = out["counts"].get(n, 0) + 1
            if any(k in n for k in ("Tree", "Root", "Palm")):
                l, r = a.get_actor_location(), a.get_actor_rotation()
                out["trees"].append(dict(label=a.get_actor_label(), mesh=sm.get_path_name(), loc=[l.x, l.y, l.z], rot=[r.pitch, r.yaw, r.roll],
                                         s=a.get_actor_scale3d().x, collision=str(c.get_collision_enabled()),
                                         simple=sub.get_simple_collision_count(sm), mat=c.get_material(0).get_path_name()))
    out["density_scaling"] = {}
    for root in ("Prototype06", "Prototype07"):
        d = f"/Game/IslandStyle/{root}/FoliageTypes"
        if ue.EditorAssetLibrary.does_directory_exist(d):
            for p in ue.EditorAssetLibrary.list_assets(d, recursive=True):
                out["density_scaling"][p] = ue.load_asset(p).get_editor_property("enable_density_scaling")
    out["grass_stats"] = stats(ue.load_asset("/Game/IslandStyle/Prototype06/Materials/MI_Grass06_Meadow"))
    (SAVED / f"inspect_{TAG}.json").write_text(json.dumps(out, indent=1))
    ue.log("Ground07 inspected " + MAP)


main()

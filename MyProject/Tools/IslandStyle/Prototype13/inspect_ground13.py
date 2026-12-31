"""Read-only dump of the current 12.4 island ground setup."""
import json
from pathlib import Path

import unreal as ue

LEVEL = "/Game/IslandStyle/Prototype12_4/L_WaterPatternLab"
SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype13"
EAL = ue.EditorAssetLibrary
MEL = ue.MaterialEditingLibrary


def stats(mat):
    try:
        s = MEL.get_statistics(mat)
        return {
            "instructions": int(s.get_editor_property("num_pixel_shader_instructions")),
            "samplers": int(s.get_editor_property("num_samplers")),
            "vertex": int(s.get_editor_property("num_vertex_shader_instructions")),
        }
    except Exception as err:
        return {"error": str(err)}


def inspect():
    SAVED.mkdir(parents=True, exist_ok=True)
    check = ue.EditorLoadingAndSavingUtils.load_map(LEVEL)
    if not check:
        raise RuntimeError("load " + LEVEL)
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    eas = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    land = [a for a in eas.get_all_level_actors() if isinstance(a, ue.LandscapeProxy)][0]
    mat = land.get_editor_property("landscape_material")
    body = [a for a in eas.get_all_level_actors() if isinstance(a, ue.WaterBodyOcean)][0]
    water = body.get_water_body_component().get_water_material()
    coral = 0
    organic = 0
    for actor in eas.get_all_level_actors():
        for comp in actor.get_components_by_class(ue.InstancedStaticMeshComponent):
            for i in range(comp.get_num_materials()):
                slot = comp.get_material(i)
                if slot and "MI_UW_Coral_" in slot.get_path_name():
                    coral += 1
                    if "_Organic" in slot.get_path_name():
                        organic += 1
    parent = mat.get_base_material() if hasattr(mat, "get_base_material") else mat
    report = dict(
        world=world.get_path_name(),
        actors=len(eas.get_all_level_actors()),
        landscape=mat.get_path_name() if mat else None,
        landscape_parent=parent.get_path_name() if parent else None,
        landscape_stats=stats(parent or mat),
        water=water.get_path_name() if water else None,
        coral_slots=coral,
        organic_slots=organic,
        cameras=[a.get_actor_label() for a in eas.get_all_level_actors() if isinstance(a, ue.CameraActor)],
        ground07=EAL.does_asset_exist("/Game/IslandStyle/Prototype07/Materials/M_Ground07"),
        ground07_mi=EAL.does_asset_exist("/Game/IslandStyle/Prototype07/Materials/MI_Ground07_Island"),
    )
    (SAVED / "inspect_before.json").write_text(json.dumps(report, indent=1))
    ue.log("GROUND13 inspect " + json.dumps(report))


inspect()

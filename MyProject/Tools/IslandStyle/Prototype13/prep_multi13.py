"""Save an isolated Multi-sample map copy. Does not change L_GroundLab."""
import unreal as ue

ROOT = "/Game/IslandStyle/Prototype13"
SRC = ROOT + "/L_GroundLab"
DEST = ROOT + "/L_GroundLab_Multi"
MAT = ROOT + "/Materials/MI_Ground13_Multi"


def check(r, op):
    if not r:
        raise RuntimeError("GROUND13: " + op)
    return r


def prep():
    les = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
    check(les.new_level_from_template(DEST, SRC), "copy multi map")
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    check(world.get_path_name().startswith(ROOT), "unexpected world " + world.get_path_name())
    eas = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    land = [a for a in eas.get_all_level_actors() if isinstance(a, ue.LandscapeProxy)][0]
    mi = check(ue.load_asset(MAT), "missing multi instance")
    land.modify()
    land.set_editor_property("landscape_material", mi)
    land.set_editor_property("use_dynamic_material_instance", True)
    check(ue.EditorLoadingAndSavingUtils.save_map(world, DEST), "save multi map")
    ue.log("GROUND13 multi map " + DEST)


prep()

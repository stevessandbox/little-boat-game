"""Hide or restore v08.7 test boats for a performance comparison. Isolated map only."""
import os

import unreal as ue

MAP_PATH = "/Game/WaterLab_v087NativeWaterReview/L_WaterLab_v087NativeWaterReview"
HIDE = os.environ.get("WATERLAB_HIDE_BOATS", "1") == "1"


def main():
    if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
        raise RuntimeError("Could not load " + MAP_PATH)
    for actor in ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors():
        if not actor.get_actor_label().startswith("Boat |"):
            continue
        actor.set_actor_hidden_in_game(HIDE)
        actor.set_actor_enable_collision(not HIDE)
        mesh = actor.static_mesh_component
        if mesh:
            mesh.set_simulate_physics(not HIDE)
            mesh.set_visibility(not HIDE, True)
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    if not ue.EditorLoadingAndSavingUtils.save_map(world, MAP_PATH):
        raise RuntimeError("Could not save boat visibility")
    ue.log("Native boats hidden" if HIDE else "Native boats restored")


main()

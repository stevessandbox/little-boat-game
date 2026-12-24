import unreal

MAP_PATH = "/Game/SailorPrototype/L_SailorPrototype"
unreal.EditorLoadingAndSavingUtils.load_map(MAP_PATH)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for actor in actors.get_all_level_actors():
    label = actor.get_actor_label()
    if "light" in label.lower() or label in ("Front", "Back", "Sailor | Prototype", "Sailor | Studio"):
        unreal.log("%s loc=%s rot=%s" % (label, actor.get_actor_location(), actor.get_actor_rotation()))
        if isinstance(actor, unreal.DirectionalLight):
            component = actor.get_component_by_class(unreal.DirectionalLightComponent)
            unreal.log("  intensity=%s" % component.get_editor_property("intensity"))

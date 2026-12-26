"""Retune the isolated v08.7 test boat pontoons for the scaled hull. Does not touch protected maps."""
import unreal as ue

MAP_PATH = "/Game/WaterLab_v087NativeWaterReview/L_WaterLab_v087NativeWaterReview"
BP_PATH = "/Game/WaterLab_v087NativeWaterReview/BP_NativeTestBoat"

# Spawn above CollisionHeightOffset so BeginOverlap fires on entry.
# Offset 180 keeps the volume above wave crests without a 4 m drop.
SPAWNS = {
    "Boat | Ocean": (-4200.0, -16200.0, 230.0),
    "Boat | Lake": (600.0, 4400.0, 250.0),
    "Boat | Inlet": (200.0, -10800.0, 90.0),
}


def configure_pontoons(buoyancy):
    data = buoyancy.get_editor_property("buoyancy_data")
    pontoons = []
    # Actor scale is (4.0, 1.4, 0.5) on a 100 cm cube, so these local offsets
    # become about +/-160 x, +/-50 y and -12 z in world centimetres.
    # Fully submerged force on the previous 22-24 cm radii was 61504 against
    # weight 78400, so the radii are increased until the hull can float.
    stations = (
        (40.0, 36.0, -24.0, 34.0),
        (40.0, -36.0, -24.0, 34.0),
        (14.0, 40.0, -26.0, 36.0),
        (14.0, -40.0, -26.0, 36.0),
        (-14.0, 40.0, -26.0, 36.0),
        (-14.0, -40.0, -26.0, 36.0),
        (-40.0, 36.0, -24.0, 34.0),
        (-40.0, -36.0, -24.0, 34.0),
    )
    for x, y, z, radius in stations:
        pontoon = ue.SphericalPontoon()
        pontoon.set_editor_property("relative_location", ue.Vector(x, y, z))
        pontoon.set_editor_property("radius", radius)
        pontoons.append(pontoon)
    data.set_editor_property("pontoons", pontoons)
    data.set_editor_property("buoyancy_coefficient", 1.4)
    data.set_editor_property("buoyancy_damp", 800.0)
    data.set_editor_property("buoyancy_damp2", 1.0)
    buoyancy.set_editor_property("buoyancy_data", data)


def configure_mesh(mesh):
    mesh.set_collision_profile_name("PhysicsActor")
    mesh.set_collision_object_type(ue.CollisionChannel.ECC_PHYSICS_BODY)
    mesh.set_collision_enabled(ue.CollisionEnabled.QUERY_AND_PHYSICS)
    mesh.set_editor_property("generate_overlap_events", True)
    mesh.set_simulate_physics(True)
    mesh.set_enable_gravity(True)
    mesh.set_mass_override_in_kg(ue.Name("None"), 80.0, True)
    mesh.set_linear_damping(0.25)
    mesh.set_angular_damping(1.6)


def find_buoyancy(blueprint):
    subsystem = ue.get_engine_subsystem(ue.SubobjectDataSubsystem)
    for handle in subsystem.k2_gather_subobject_data_for_blueprint(blueprint):
        data = subsystem.k2_find_subobject_data_from_handle(handle)
        obj = ue.SubobjectDataBlueprintFunctionLibrary.get_object_for_blueprint(data, blueprint)
        if obj and obj.get_class().get_name() == "BuoyancyComponent":
            return obj
    return None


def main():
    blueprint = ue.load_asset(BP_PATH)
    if blueprint is None:
        raise RuntimeError("Missing " + BP_PATH)
    generated = blueprint.generated_class()
    defaults = ue.get_default_object(generated)
    configure_mesh(defaults.static_mesh_component)
    buoyancy = find_buoyancy(blueprint)
    if buoyancy is None:
        raise RuntimeError("Boat blueprint has no buoyancy component")
    configure_pontoons(buoyancy)
    ue.BlueprintEditorLibrary.compile_blueprint(blueprint)
    defaults = ue.get_default_object(blueprint.generated_class())
    configure_mesh(defaults.static_mesh_component)
    buoyancy = find_buoyancy(blueprint)
    if buoyancy is None:
        raise RuntimeError("Boat blueprint lost buoyancy after compile")
    configure_pontoons(buoyancy)
    ue.BlueprintEditorLibrary.compile_blueprint(blueprint)
    defaults = ue.get_default_object(blueprint.generated_class())
    configure_mesh(defaults.static_mesh_component)
    ue.EditorAssetLibrary.save_asset(BP_PATH)

    if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
        raise RuntimeError("Could not load " + MAP_PATH)
    for actor in ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors():
        if not hasattr(actor, "get_water_body_component"):
            continue
        try:
            comp = actor.get_water_body_component()
        except Exception:
            continue
        if comp is not None:
            comp.set_editor_property("collision_height_offset", 180.0)
    for actor in ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors():
        label = actor.get_actor_label()
        if label not in SPAWNS:
            continue
        configure_mesh(actor.static_mesh_component)
        x, y, z = SPAWNS[label]
        actor.set_actor_location(ue.Vector(x, y, z), False, False)
        actor.set_actor_rotation(ue.Rotator(roll=0.0, pitch=0.0, yaw=actor.get_actor_rotation().yaw), False)
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    if not ue.EditorLoadingAndSavingUtils.save_dirty_packages(True, True):
        raise RuntimeError("Could not save boat packages")
    if not ue.EditorLoadingAndSavingUtils.save_map(world, MAP_PATH):
        raise RuntimeError("Could not save boat map")
    ue.log("Native test boat retuned")


main()

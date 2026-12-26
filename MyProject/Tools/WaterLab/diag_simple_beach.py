"""v08.2 beach diagnostics. Loads v08.1, never saves maps or assets."""
from pathlib import Path
import json
import sys

import unreal as ue

sys.path.insert(0, str(Path(__file__).parent))
import capture_living_coast as capture

MAP = "/Game/WaterLab_v081SimpleBeach/L_WaterLab_v081SimpleBeach"
PROTECTED = (
    "/Game/WaterLab_v07Terrain",
    "/Game/WaterLab_v08LivingCoast",
    "/Game/WaterLab_v081SimpleBeach",
)
TIMES = (0.00, 0.50, 1.00, 1.50, 2.00, 2.50)
VIEWS = ("BeachClose", "BeachOverhead")
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v082BeachDiagnostics"


def fail_if_saving():
    # Capture must not write Content. This is a guard, not a save path.
    for root in PROTECTED:
        if not ue.EditorAssetLibrary.does_directory_exist(root):
            raise RuntimeError("Missing protected folder " + root)


def actors():
    return list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())


def cameras_by_label(world_actors):
    found = {actor.get_actor_label(): actor for actor in world_actors if isinstance(actor, ue.CameraActor)}
    spawned = capture.ensure_extra_cameras(ue.get_editor_subsystem(ue.EditorActorSubsystem), found)
    return found, spawned


def lagoon_of(world_actors):
    return next(actor for actor in world_actors if isinstance(actor, ue.LagoonSurface))


def water_mid(lagoon):
    component = lagoon.get_component_by_class(ue.StaticMeshComponent)
    return capture.ensure_mid(component), component


def set_scalar(mid, name, value):
    try:
        mid.set_scalar_parameter_value(name, float(value))
        return True
    except Exception:
        return False


def dump_material(material):
    if material is None:
        return None
    parent = capture.material_parent_name(material)
    scalars = {}
    vectors = {}
    for name in (
        "RippleStrength", "FineRippleStrength", "RippleSpeed", "ShallowLight",
        "CrestFoamIntensity", "CrestFoamThreshold", "CrestHighlight", "FaceTone",
        "SurfaceSeconds", "Specular", "Roughness", "PhaseG", "ContactAmount",
        "WashReachCm", "Irregularity",
    ):
        value = capture.scalar_or_none(material, name)
        if value is not None:
            scalars[name] = value
    for name in ("Swell", "Secondary", "CrossWave", "Chop", "WaveShape", "BaseWaterColour",
                 "WaterExtinction"):
        value = capture.vector_or_none(material, name)
        if value is not None:
            vectors[name] = value
    expressions = []
    source = material
    if hasattr(material, "get_material"):
        parent_mat = material.get_material()
        if parent_mat:
            source = parent_mat
    try:
        for expr in ue.MaterialEditingLibrary.get_material_expressions(source):
            expressions.append(expr.get_class().get_name())
    except Exception as error:
        expressions = ["unavailable: " + str(error)]
    return {
        "name": material.get_name(),
        "parent": parent,
        "class": material.get_class().get_name(),
        "scalars": scalars,
        "vectors": vectors,
        "expression_classes": expressions,
    }


def inspect(world_actors):
    lagoon = lagoon_of(world_actors)
    water_component = lagoon.get_component_by_class(ue.StaticMeshComponent)
    rows = []
    for actor in world_actors:
        entry = {
            "label": actor.get_actor_label(),
            "class": actor.get_class().get_name(),
        }
        if isinstance(actor, ue.StaticMeshActor):
            component = actor.static_mesh_component
            mesh = component.static_mesh
            material = component.get_material(0)
            entry["mesh"] = mesh.get_name() if mesh else None
            entry["material"] = dump_material(material)
        rows.append(entry)
    living = []
    for actor in world_actors:
        if isinstance(actor, ue.LivingShore):
            shore = actor.get_editor_property("shore_material")
            rock = actor.get_editor_property("rock_material")
            water = actor.get_editor_property("water")
            living.append({
                "label": actor.get_actor_label(),
                "shore_material": shore.get_name() if shore else None,
                "rock_material": rock.get_name() if rock else None,
                "water": water.get_actor_label() if water else None,
            })
    payload = {
        "map": MAP,
        "lagoon": {
            "label": lagoon.get_actor_label(),
            "wave_variation": float(lagoon.get_editor_property("wave_variation")),
            "horizontal_ratio": float(lagoon.get_editor_property("horizontal_ratio")),
            "amplitude_scale": float(lagoon.get_editor_property("amplitude_scale")),
            "shape": str(lagoon.get_editor_property("shape")),
            "water_mesh": water_component.static_mesh.get_name() if water_component.static_mesh else None,
            "water_material": dump_material(water_component.get_material(0)),
        },
        "living_shore": living,
        "actors": rows,
        "has_beach_swash": any(actor.get_class().get_name() == "BeachSwash" for actor in world_actors),
        "has_shallow_wash": any(actor.get_class().get_name() == "ShallowWash" for actor in world_actors),
    }
    path = OUT / "inspect.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    ue.log(f"Wrote {path}")
    return payload


def publish_variant(world_actors, seconds, variation, amplitude_scale=1.0, horizontal=True,
                    surface_seconds=None, ripple_strength=None, shallow_light=None,
                    hide_water=False):
    packed, omega, ratio = capture.pack_waves(seconds, variation)
    if amplitude_scale != 1.0:
        for item in packed:
            item[2] *= amplitude_scale
        if amplitude_scale == 0.0:
            ratio = 0.0
    if not horizontal:
        ratio = 0.0
    lagoon = lagoon_of(world_actors)
    origin = lagoon.get_actor_location()
    yaw = lagoon.get_actor_rotation().yaw
    lagoon.set_editor_property("freeze", True)
    lagoon.set_editor_property("simulation_seconds", float(seconds))
    mid, component = water_mid(lagoon)
    clock = seconds if surface_seconds is None else surface_seconds
    capture.set_waves(mid, packed, omega, ratio, origin, yaw, clock)
    if ripple_strength is not None:
        set_scalar(mid, "RippleStrength", ripple_strength)
        set_scalar(mid, "FineRippleStrength", 0.0 if ripple_strength == 0.0 else 0.62)
    if shallow_light is not None:
        set_scalar(mid, "ShallowLight", shallow_light)
    component.set_visibility(not hide_water, True)
    for actor in world_actors:
        if not isinstance(actor, ue.StaticMeshActor):
            continue
        mesh_component = actor.static_mesh_component
        material = mesh_component.get_material(0)
        if not capture.is_contact(material):
            continue
        contact_mid = capture.ensure_mid(mesh_component)
        capture.set_waves(contact_mid, packed, omega, ratio, origin, yaw, clock)
        contact_mid.set_scalar_parameter_value("ContactAmount", 1.0)
    return packed, omega, ratio


def restore_water(world_actors):
    lagoon = lagoon_of(world_actors)
    mid, component = water_mid(lagoon)
    component.set_visibility(True, True)
    set_scalar(mid, "RippleStrength", 0.055)
    set_scalar(mid, "FineRippleStrength", 0.62)
    set_scalar(mid, "ShallowLight", 0.14)
    set_scalar(mid, "RippleSpeed", 0.7)


def capture_views(world, cameras, folder, seconds, suffix):
    for view in VIEWS:
        camera = cameras.get(view)
        if camera is None:
            raise RuntimeError("Missing camera " + view)
        path = folder / f"{view}_t{seconds:.2f}_{suffix}.png"
        capture.capture_view(world, camera, path)
        ue.log(f"Wrote {path}")


def run_sequence(world, world_actors, cameras, name, times, suffix, **publish_kwargs):
    folder = OUT / name
    folder.mkdir(parents=True, exist_ok=True)
    variation = capture.lagoon_variation(world_actors)
    for seconds in times:
        publish_variant(world_actors, seconds, variation, **publish_kwargs)
        capture_views(world, cameras, folder, seconds, suffix)
    restore_water(world_actors)


def main():
    fail_if_saving()
    OUT.mkdir(parents=True, exist_ok=True)
    if not ue.EditorLoadingAndSavingUtils.load_map(MAP):
        raise RuntimeError("Could not load " + MAP)
    world_actors = actors()
    cameras, spawned = cameras_by_label(world_actors)
    world = ue.EditorLevelLibrary.get_editor_world()
    inspect(world_actors)

    run_sequence(world, world_actors, cameras, "01_normal", TIMES, "normal")

    folder = OUT / "02_frozen"
    folder.mkdir(parents=True, exist_ok=True)
    variation = capture.lagoon_variation(world_actors)
    publish_variant(world_actors, 1.00, variation)
    for index in range(3):
        capture_views(world, cameras, folder, 1.00, f"frozen{index}")

    run_sequence(world, world_actors, cameras, "03_displacement_off", TIMES, "flat",
                 amplitude_scale=0.0)
    run_sequence(world, world_actors, cameras, "04_horizontal_off", TIMES, "nohoriz",
                 horizontal=False)
    run_sequence(world, world_actors, cameras, "05_ripples_off", TIMES, "noripple",
                 ripple_strength=0.0)
    run_sequence(world, world_actors, cameras, "06_shallow_light_off", TIMES, "nolight",
                 shallow_light=0.0)
    run_sequence(world, world_actors, cameras, "07_surface_seconds_frozen", TIMES, "noseconds",
                 surface_seconds=0.0)
    run_sequence(world, world_actors, cameras, "08_water_hidden", (0.00, 2.50), "nowater",
                 hide_water=True)

    # Depth captures at two times, normal waves, for water/terrain comparison.
    depth_folder = OUT / "09_depth"
    depth_folder.mkdir(parents=True, exist_ok=True)
    for seconds in (0.00, 2.50):
        publish_variant(world_actors, seconds, variation)
        for view in VIEWS:
            camera = cameras[view]
            location = camera.get_actor_location()
            rotation = camera.get_actor_rotation()
            actors_api = ue.get_editor_subsystem(ue.EditorActorSubsystem)
            shot = actors_api.spawn_actor_from_class(ue.SceneCapture2D, location, rotation)
            shot.set_actor_location_and_rotation(location, rotation, False, True)
            component = shot.capture_component2d
            component.set_world_location_and_rotation(location, rotation, False, True)
            target = ue.RenderingLibrary.create_render_target2d(
                world, 1280, 720, ue.TextureRenderTargetFormat.RTF_RGBA16F)
            component.set_editor_property("texture_target", target)
            component.set_editor_property("fov_angle", camera.camera_component.field_of_view)
            component.set_editor_property("capture_source", ue.SceneCaptureSource.SCS_SCENE_DEPTH)
            component.set_editor_property(
                "primitive_render_mode", ue.SceneCapturePrimitiveRenderMode.PRM_RENDER_SCENE_PRIMITIVES)
            for _ in range(4):
                component.capture_scene()
            path = depth_folder / f"{view}_t{seconds:.2f}_depth.hdr"
            ue.RenderingLibrary.export_render_target(world, target, str(path.parent), path.name)
            actors_api.destroy_actor(shot)
            ue.log(f"Wrote {path}")

    restore_water(world_actors)
    for camera in spawned:
        ue.get_editor_subsystem(ue.EditorActorSubsystem).destroy_actor(camera)
    ue.log(f"Beach diagnostics written to {OUT}")


if __name__ == "__main__":
    main()

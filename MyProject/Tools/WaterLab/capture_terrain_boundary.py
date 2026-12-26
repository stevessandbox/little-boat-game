"""Capture v08.4 terrain-boundary experiments. Does not save the loaded map."""
from pathlib import Path
import json
import sys

import unreal as ue

sys.path.insert(0, str(Path(__file__).parent))
import capture_living_coast as capture

MAP = "/Game/WaterLab_v084TerrainBoundary/L_WaterLab_v084TerrainBoundary"
HEIGHT = "/Game/WaterLab_v084TerrainBoundary/T_ShelfHeight"
STILL_TIMES = (0.00, 1.50, 2.50)
MOTION_TIMES = tuple(round(i * 0.25, 2) for i in range(13))
STILL_VIEWS = (
    "BeachClose", "CurveShore", "BeachOverhead", "SteepClose", "RockWaterline",
    "InletClose", "Overhead", "LakeClose", "CloseShore", "SteepContact",
    "GrazingWaterline",
)
MOTION_VIEWS = ("BeachClose", "CurveShore", "InletClose", "RockWaterline", "CloseShore")
HIDE_VIEWS = ("BeachClose", "CloseShore", "GrazingWaterline", "InletClose", "RockWaterline")


def command_value(name, default=""):
    return capture.command_value(name, default)


def apply_state(world_actors, seconds, clip, hide_water):
    packed, omega, ratio = capture.pack_waves(seconds, 0.55)
    lagoon = next(actor for actor in world_actors if isinstance(actor, ue.LagoonSurface))
    origin = lagoon.get_actor_location()
    yaw = lagoon.get_actor_rotation().yaw
    lagoon.set_editor_property("freeze", True)
    lagoon.set_editor_property("simulation_seconds", float(seconds))
    water = lagoon.get_component_by_class(ue.StaticMeshComponent)
    water.set_visibility(not hide_water, True)
    mid = capture.ensure_mid(water)
    capture.set_waves(mid, packed, omega, ratio, origin, yaw, seconds)
    rest = ue.EditorAssetLibrary.load_asset(HEIGHT)
    if rest:
        try:
            mid.set_texture_parameter_value("RestHeight", rest)
        except Exception:
            pass
    try:
        mid.set_scalar_parameter_value("TerrainClip", float(clip))
        mid.set_scalar_parameter_value("ClipBiasCm", 0.0)
        mid.set_scalar_parameter_value("DebugForce", 0.0)
    except Exception:
        pass
    for actor in world_actors:
        if not isinstance(actor, ue.StaticMeshActor):
            continue
        component = actor.static_mesh_component
        material = component.get_material(0)
        if not capture.is_contact(material):
            continue
        contact = capture.ensure_mid(component)
        capture.set_waves(contact, packed, omega, ratio, origin, yaw, seconds)
        contact.set_scalar_parameter_value("ContactAmount", 1.0)
    return packed, omega, ratio


def main():
    pass_name = command_value("BoundaryPass", "baseline")
    motion = capture.command_flag("BoundaryMotion")
    hidden = capture.command_flag("BoundaryHidden")
    clip = 0.0 if pass_name in ("baseline", "clipoff") else 1.0
    folder = "WaterLab_v084TerrainBoundary/" + pass_name
    if motion:
        folder += "_motion"
    if hidden:
        folder = "WaterLab_v084TerrainBoundary/" + pass_name + "_hidden"
    output = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / folder
    output.mkdir(parents=True, exist_ok=True)
    if not ue.EditorLoadingAndSavingUtils.load_map(MAP):
        raise RuntimeError("Could not load " + MAP)
    actors_api = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    actors = list(actors_api.get_all_level_actors())
    cameras = {actor.get_actor_label(): actor for actor in actors if isinstance(actor, ue.CameraActor)}
    world = ue.EditorLevelLibrary.get_editor_world()
    payload = {
        "map": MAP,
        "pass": pass_name,
        "terrain_clip": clip,
        "hidden": hidden,
        "wave_variation": 0.55,
        "horizontal_ratio": 1.30,
    }
    (output / "parameters.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    if hidden:
        times = (2.50,)
        views = HIDE_VIEWS
        suffix = "nowater"
    elif motion:
        times = MOTION_TIMES
        views = MOTION_VIEWS
        suffix = "motion"
    else:
        times = STILL_TIMES
        views = STILL_VIEWS
        suffix = "contact"
    for seconds in times:
        apply_state(actors, seconds, clip, hidden)
        for view in views:
            camera = cameras.get(view)
            if camera is None:
                raise RuntimeError("Missing camera " + view)
            path = output / f"{view}_t{seconds:.2f}_{suffix}.png"
            capture.capture_view(world, camera, path)
            ue.log(f"Wrote {path}")
    water = next(actor for actor in actors if isinstance(actor, ue.LagoonSurface))
    water.get_component_by_class(ue.StaticMeshComponent).set_visibility(True, True)
    ue.log(f"Terrain boundary captures written to {output}")


if __name__ == "__main__":
    main()

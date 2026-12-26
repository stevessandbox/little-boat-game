"""Capture v08.3 shallow-wave experiments. Does not save the loaded map."""
from pathlib import Path
import json
import sys

import unreal as ue

sys.path.insert(0, str(Path(__file__).parent))
import capture_living_coast as capture

MAP = "/Game/WaterLab_v083ShallowWaves/L_WaterLab_v083ShallowWaves"
STILL_TIMES = (0.00, 1.00, 1.50, 2.50)
MOTION_TIMES = tuple(round(i * 0.25, 2) for i in range(13))
STILL_VIEWS = (
    "BeachClose", "CurveShore", "BeachOverhead", "InletClose",
    "RockWaterline", "Overhead", "SteepClose", "LakeClose", "Gameplay",
)
MOTION_VIEWS = ("BeachClose", "CurveShore", "InletClose", "RockWaterline")
EXPERIMENTS = {
    "A_baseline": dict(vertical=0.0, horizontal=0.0, runup=0.0),
    "B_vertical": dict(vertical=1.0, horizontal=0.0, runup=0.0),
    "C_horizontal": dict(vertical=0.0, horizontal=1.0, runup=0.0),
    "D_combined": dict(vertical=0.85, horizontal=0.70, runup=0.0),
    "E_runup": dict(vertical=0.0, horizontal=0.0, runup=1.0),
}


def command_value(name, default=""):
    return capture.command_value(name, default)


def apply_experiment(world_actors, seconds, experiment):
    packed, omega, ratio = capture.pack_waves(seconds, 0.55)
    lagoon = next(actor for actor in world_actors if isinstance(actor, ue.LagoonSurface))
    origin = lagoon.get_actor_location()
    yaw = lagoon.get_actor_rotation().yaw
    lagoon.set_editor_property("freeze", True)
    lagoon.set_editor_property("simulation_seconds", float(seconds))
    lagoon.set_editor_property("vertical_shoal", float(experiment["vertical"]))
    lagoon.set_editor_property("horizontal_shoal", float(experiment["horizontal"]))
    lagoon.set_editor_property("shoal_depth_cm", float(experiment.get("depth", 100.0)))
    water = lagoon.get_component_by_class(ue.StaticMeshComponent)
    mid = capture.ensure_mid(water)
    capture.set_waves(mid, packed, omega, ratio, origin, yaw, seconds)
    rest = ue.EditorAssetLibrary.load_asset("/Game/WaterLab_v083ShallowWaves/T_ShelfHeight")
    if rest:
        mid.set_texture_parameter_value("RestHeight", rest)
    mid.set_scalar_parameter_value("VerticalShoal", float(experiment["vertical"]))
    mid.set_scalar_parameter_value("HorizontalShoal", float(experiment["horizontal"]))
    mid.set_scalar_parameter_value("ShoalDepthCm", float(experiment.get("depth", 100.0)))
    mid.set_scalar_parameter_value("RunupVisual", float(experiment["runup"]))
    for actor in world_actors:
        if not isinstance(actor, ue.StaticMeshActor):
            continue
        component = actor.static_mesh_component
        material = component.get_material(0)
        if not capture.is_contact(material):
            continue
        contact = capture.ensure_mid(component)
        capture.set_waves(contact, packed, omega, ratio, origin, yaw, seconds)
        if rest:
            contact.set_texture_parameter_value("RestHeight", rest)
        contact.set_scalar_parameter_value("ContactAmount", 1.0)
        contact.set_scalar_parameter_value("VerticalShoal", float(experiment["vertical"]))
        contact.set_scalar_parameter_value("HorizontalShoal", float(experiment["horizontal"]))
        contact.set_scalar_parameter_value("ShoalDepthCm", float(experiment.get("depth", 100.0)))
    return packed, omega, ratio


def main():
    experiment_name = command_value("ShallowExperiment", "A_baseline")
    motion = capture.command_flag("ShallowMotion")
    if experiment_name not in EXPERIMENTS:
        raise RuntimeError("Unknown experiment " + experiment_name)
    experiment = EXPERIMENTS[experiment_name]
    folder = "WaterLab_v083ShallowWaves/" + experiment_name + ("_motion" if motion else "")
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
        "experiment": experiment_name,
        "vertical_shoal": experiment["vertical"],
        "horizontal_shoal": experiment["horizontal"],
        "runup_visual": experiment["runup"],
        "shoal_depth_cm": 100.0,
        "wave_variation": 0.55,
    }
    (output / "parameters.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    times = MOTION_TIMES if motion else STILL_TIMES
    views = MOTION_VIEWS if motion else STILL_VIEWS
    suffix = "motion" if motion else "contact"
    for seconds in times:
        apply_experiment(actors, seconds, experiment)
        for view in views:
            camera = cameras.get(view)
            if camera is None:
                raise RuntimeError("Missing camera " + view)
            path = output / f"{view}_t{seconds:.2f}_{suffix}.png"
            capture.capture_view(world, camera, path)
            ue.log(f"Wrote {path}")
    ue.log(f"Shallow wave captures written to {output}")


if __name__ == "__main__":
    main()

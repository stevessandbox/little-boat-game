"""Probe whether shoal scalars change one BeachOverhead capture. Does not save."""
from pathlib import Path
import sys
import unreal as ue

sys.path.insert(0, str(Path(__file__).parent))
import capture_living_coast as capture
import capture_shallow_waves as shallow

MAP = shallow.MAP
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v083ShallowWaves" / "probe"
OUT.mkdir(parents=True, exist_ok=True)

if not ue.EditorLoadingAndSavingUtils.load_map(MAP):
    raise RuntimeError("Could not load " + MAP)
actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
cameras = {a.get_actor_label(): a for a in actors if isinstance(a, ue.CameraActor)}
world = ue.EditorLevelLibrary.get_editor_world()
lagoon = next(a for a in actors if isinstance(a, ue.LagoonSurface))
component = lagoon.get_component_by_class(ue.StaticMeshComponent)

for name, experiment in (("A", shallow.EXPERIMENTS["A_baseline"]), ("B", shallow.EXPERIMENTS["B_vertical"])):
    shallow.apply_experiment(actors, 1.50, experiment)
    mid = component.get_material(0)
    values = {}
    for scalar in ("VerticalShoal", "HorizontalShoal", "ShoalDepthCm", "RunupVisual"):
        try:
            values[scalar] = float(mid.get_scalar_parameter_value(scalar))
        except Exception as error:
            values[scalar] = str(error)
    ue.log(f"Probe {name} material={mid.get_class().get_name()} {values}")
    capture.capture_view(world, cameras["BeachOverhead"], OUT / f"BeachOverhead_{name}.png")
    capture.capture_view(world, cameras["BeachClose"], OUT / f"BeachClose_{name}.png")

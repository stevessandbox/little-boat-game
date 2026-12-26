"""Compare MID versus parent-material shoaling. Does not save."""
from pathlib import Path
import sys
import unreal as ue

sys.path.insert(0, str(Path(__file__).parent))
import capture_living_coast as capture
import capture_shallow_waves as shallow

MAP = shallow.MAP
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v083ShallowWaves" / "probe_parent"
OUT.mkdir(parents=True, exist_ok=True)

if not ue.EditorLoadingAndSavingUtils.load_map(MAP):
    raise RuntimeError("Could not load " + MAP)

actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
cameras = {a.get_actor_label(): a for a in actors if isinstance(a, ue.CameraActor)}
world = ue.EditorLevelLibrary.get_editor_world()
lagoon = next(a for a in actors if isinstance(a, ue.LagoonSurface))
component = lagoon.get_component_by_class(ue.StaticMeshComponent)

shallow.apply_experiment(actors, 1.50, shallow.EXPERIMENTS["B_vertical"])
mid = component.get_material(0)
try:
    tex = mid.get_texture_parameter_value("RestHeight")
    ue.log(f"MID RestHeight={tex}")
except Exception as error:
    ue.log(f"MID RestHeight unavailable: {error}")
capture.capture_view(world, cameras["BeachClose"], OUT / "BeachClose_MID_B.png")

mat = ue.EditorAssetLibrary.load_asset("/Game/WaterLab_v083ShallowWaves/M_Water")
for expr in ue.MaterialEditingLibrary.get_material_expressions(mat):
    if expr.get_class().get_name() == "MaterialExpressionScalarParameter" and str(expr.get_editor_property("parameter_name")) == "VerticalShoal":
        expr.set_editor_property("default_value", 1.0)
        ue.log("Set parent VerticalShoal default to 1")
errors = ue.MaterialEditingLibrary.recompile_material(mat)
if errors:
    raise RuntimeError("recompile: " + "\n".join(errors))
component.set_material(0, mat)
packed, omega, ratio = capture.pack_waves(1.50, 0.55)
# Parent material cannot take instance parameters; packed waves stay at defaults unless MID is used.
# Re-apply waves through a fresh MID after parent default change.
mid = component.create_dynamic_material_instance(0, mat)
shallow.apply_experiment(actors, 1.50, shallow.EXPERIMENTS["B_vertical"])
try:
    ue.log(f"Fresh MID RestHeight={mid.get_texture_parameter_value('RestHeight')}")
    ue.log(f"Fresh MID VerticalShoal={mid.get_scalar_parameter_value('VerticalShoal')}")
except Exception as error:
    ue.log(f"Fresh MID query failed: {error}")
capture.capture_view(world, cameras["BeachOverhead"], OUT / "BeachOverhead_parentB.png")
capture.capture_view(world, cameras["BeachClose"], OUT / "BeachClose_parentB.png")
ue.log("Wrote parent shoal probes")

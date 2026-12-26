"""Force rest height to 0 and recapture. Does not save assets or the map."""
from pathlib import Path
import sys
import unreal as ue

sys.path.insert(0, str(Path(__file__).parent))
import capture_living_coast as capture
import capture_shallow_waves as shallow

MAP = shallow.MAP
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v083ShallowWaves" / "probe_flat"
OUT.mkdir(parents=True, exist_ok=True)

if not ue.EditorLoadingAndSavingUtils.load_map(MAP):
    raise RuntimeError("Could not load " + MAP)

mat = ue.EditorAssetLibrary.load_asset("/Game/WaterLab_v083ShallowWaves/M_Water")
changed = 0
for expr in ue.MaterialEditingLibrary.get_material_expressions(mat):
    if expr.get_class().get_name() != "MaterialExpressionCustom":
        continue
    desc = str(expr.get_editor_property("description"))
    code = str(expr.get_editor_property("code"))
    ue.log(f"Custom {desc}: TerrainZ={'TerrainZ' in code} Shoal={'VerticalShoal' in code} Sample={'SampleLevel' in code}")
    if desc == "Decode rest height cm":
        expr.set_editor_property("code", "return 0.0;")
        changed += 1
if changed != 1:
    raise RuntimeError(f"Expected one decode node, found {changed}")
errors = ue.MaterialEditingLibrary.recompile_material(mat)
if errors:
    raise RuntimeError("recompile: " + "\n".join(errors))

actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
cameras = {a.get_actor_label(): a for a in actors if isinstance(a, ue.CameraActor)}
world = ue.EditorLevelLibrary.get_editor_world()
shallow.apply_experiment(actors, 1.50, shallow.EXPERIMENTS["B_vertical"])
capture.capture_view(world, cameras["BeachClose"], OUT / "BeachClose_B_forced0.png")
capture.capture_view(world, cameras["BeachOverhead"], OUT / "BeachOverhead_B_forced0.png")
ue.log("Wrote forced-flat captures")

"""Visualise decoded rest height on the isolated water mesh. Does not save the map."""
from pathlib import Path
import sys
import unreal as ue

sys.path.insert(0, str(Path(__file__).parent))
import build_lab as lab
import capture_living_coast as capture
from build_lab import check, connect, materials, node

MAP = "/Game/WaterLab_v083ShallowWaves/L_WaterLab_v083ShallowWaves"
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v083ShallowWaves" / "debug_height"
OUT.mkdir(parents=True, exist_ok=True)

if not ue.EditorLoadingAndSavingUtils.load_map(MAP):
    raise RuntimeError("Could not load " + MAP)

texture = ue.EditorAssetLibrary.load_asset("/Game/WaterLab_v083ShallowWaves/T_ShelfHeight")
water_mi = ue.EditorAssetLibrary.load_asset("/Game/WaterLab_v083ShallowWaves/MI_Lagoon")
mat_water = ue.EditorAssetLibrary.load_asset("/Game/WaterLab_v083ShallowWaves/M_Water")
try:
    bound = materials.get_material_instance_texture_parameter_value(water_mi, "RestHeight")
    ue.log(f"MI RestHeight={bound}")
except Exception as error:
    ue.log(f"MI RestHeight unavailable: {error}")
for expr in materials.get_material_expressions(mat_water):
    if expr.get_class().get_name() == "MaterialExpressionCustom" and str(expr.get_editor_property("description")) == "Decode rest height cm":
        ue.log("Decode inputs: " + ", ".join(materials.get_material_expression_input_names(expr)))
        ue.log("Decode code: " + str(expr.get_editor_property("code")).replace("\n", " | "))

lab.ROOT = "/Game/WaterLab_v083ShallowWaves"
if ue.EditorAssetLibrary.does_asset_exist(lab.ROOT + "/M_DebugHeight"):
    ue.EditorAssetLibrary.delete_asset(lab.ROOT + "/M_DebugHeight")
mat = lab.new_asset("M_DebugHeight", ue.Material, ue.MaterialFactoryNew())
grid = node(mat, ue.MaterialExpressionPreSkinnedPosition, -800, 0)
rest = node(mat, ue.MaterialExpressionTextureObjectParameter, -800, 180,
            parameter_name="RestHeight", texture=texture,
            sampler_type=ue.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE)
decode = node(mat, ue.MaterialExpressionCustom, -480, 40, description="Debug rest height",
              output_type=ue.CustomMaterialOutputType.CMOT_FLOAT3, code="""
float2 UV = GridPosition.xy / 10000.0 + 0.5;
float Encoded = RestHeight.SampleLevel(RestHeightSampler, UV, 0).r;
float TerrainZ = Encoded * 1200.0 - 800.0;
float Depth = max(-TerrainZ, 0.0);
float Shoal = saturate(Depth / 100.0);
return float3(Encoded, 1.0 - Shoal, saturate(0.5 + TerrainZ / 400.0));
""")
materials.add_custom_input(decode, "GridPosition")
materials.add_custom_input(decode, "RestHeight")
connect(grid, decode, "GridPosition")
connect(rest, decode, "RestHeight")
interp = node(mat, ue.MaterialExpressionVertexInterpolator, -220, 40)
connect(decode, interp, materials.get_material_expression_input_names(interp)[0])
lab.finish(mat, interp, ue.MaterialProperty.MP_BASE_COLOR)

actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
cameras = {a.get_actor_label(): a for a in actors if isinstance(a, ue.CameraActor)}
world = ue.EditorLevelLibrary.get_editor_world()
lagoon = next(a for a in actors if isinstance(a, ue.LagoonSurface))
component = lagoon.get_component_by_class(ue.StaticMeshComponent)
component.set_material(0, mat)
ue.log("Water material now " + component.get_material(0).get_name())
capture.capture_view(world, cameras["Overhead"], OUT / "Overhead_height.png")
capture.capture_view(world, cameras["BeachOverhead"], OUT / "BeachOverhead_height.png")
ue.log(f"Wrote debug height captures to {OUT}")

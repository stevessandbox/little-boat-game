"""Inspect the rebuilt v08.4 clip material. Does not save."""
from pathlib import Path
import json
import unreal as ue

OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v084TerrainBoundary"
MAP = "/Game/WaterLab_v084TerrainBoundary/L_WaterLab_v084TerrainBoundary"

if not ue.EditorLoadingAndSavingUtils.load_map(MAP):
    raise RuntimeError("Could not load " + MAP)

mat = ue.EditorAssetLibrary.load_asset("/Game/WaterLab_v084TerrainBoundary/M_Water")
mi = ue.EditorAssetLibrary.load_asset("/Game/WaterLab_v084TerrainBoundary/MI_Lagoon")
actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
lagoon = next(a for a in actors if isinstance(a, ue.LagoonSurface))
component = lagoon.get_component_by_class(ue.StaticMeshComponent)
mid = component.create_dynamic_material_instance(0, component.get_material(0))

payload = {
    "blend_mode": str(mat.get_editor_property("blend_mode")),
    "opacity_mask_clip_value": float(mat.get_editor_property("opacity_mask_clip_value")),
    "expressions": [],
    "mi_scalars": {},
    "mi_textures": {},
    "mid_set": {},
}
for expr in ue.MaterialEditingLibrary.get_material_expressions(mat):
    row = {"class": expr.get_class().get_name()}
    for prop in ("parameter_name", "description"):
        try:
            value = expr.get_editor_property(prop)
        except Exception:
            continue
        if value:
            row[prop] = str(value)
    payload["expressions"].append(row)

for name in ("TerrainClip", "ClipBiasCm"):
    try:
        payload["mi_scalars"][name] = float(
            ue.MaterialEditingLibrary.get_material_instance_scalar_parameter_value(mi, name))
    except Exception as error:
        payload["mi_scalars"][name] = str(error)
try:
    tex = ue.MaterialEditingLibrary.get_material_instance_texture_parameter_value(mi, "RestHeight")
    payload["mi_textures"]["RestHeight"] = None if tex is None else tex.get_path_name()
except Exception as error:
    payload["mi_textures"]["RestHeight"] = str(error)

try:
    mid.set_scalar_parameter_value("ClipBiasCm", -40.0)
    payload["mid_set"]["ClipBiasCm"] = float(mid.get_scalar_parameter_value("ClipBiasCm"))
except Exception as error:
    payload["mid_set"]["ClipBiasCm"] = str(error)
try:
    mid.set_scalar_parameter_value("TerrainClip", 1.0)
    payload["mid_set"]["TerrainClip"] = float(mid.get_scalar_parameter_value("TerrainClip"))
except Exception as error:
    payload["mid_set"]["TerrainClip"] = str(error)
try:
    rest = ue.EditorAssetLibrary.load_asset("/Game/WaterLab_v084TerrainBoundary/T_ShelfHeight")
    mid.set_texture_parameter_value("RestHeight", rest)
    got = mid.get_texture_parameter_value("RestHeight")
    payload["mid_set"]["RestHeight"] = None if got is None else got.get_path_name()
except Exception as error:
    payload["mid_set"]["RestHeight"] = str(error)

try:
    payload["opacity_mask_connected"] = bool(
        ue.MaterialEditingLibrary.get_material_property_input_node(mat, ue.MaterialProperty.MP_OPACITY_MASK))
except Exception as error:
    payload["opacity_mask_connected"] = str(error)

path = OUT / "clip_inspect.json"
path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
ue.log("Wrote " + str(path))

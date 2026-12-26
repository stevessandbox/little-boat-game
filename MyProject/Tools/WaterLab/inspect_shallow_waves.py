"""Inspect v08.3 shoal material parameters and height texture. Does not save."""
from pathlib import Path
import json
import unreal as ue

MAP = "/Game/WaterLab_v083ShallowWaves/L_WaterLab_v083ShallowWaves"
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v083ShallowWaves"

if not ue.EditorLoadingAndSavingUtils.load_map(MAP):
    raise RuntimeError("Could not load " + MAP)

texture = ue.EditorAssetLibrary.load_asset("/Game/WaterLab_v083ShallowWaves/T_ShelfHeight")
water = ue.EditorAssetLibrary.load_asset("/Game/WaterLab_v083ShallowWaves/MI_Lagoon")
mat = ue.EditorAssetLibrary.load_asset("/Game/WaterLab_v083ShallowWaves/M_Water")
actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
lagoon = next(a for a in actors if isinstance(a, ue.LagoonSurface))
component = lagoon.get_component_by_class(ue.StaticMeshComponent)
mid = component.create_dynamic_material_instance(0, component.get_material(0))
mid.set_scalar_parameter_value("VerticalShoal", 1.0)
mid.set_scalar_parameter_value("HorizontalShoal", 0.7)
mid.set_scalar_parameter_value("ShoalDepthCm", 100.0)
mid.set_scalar_parameter_value("RunupVisual", 1.0)

def scalar(obj, name):
    try:
        return float(ue.MaterialEditingLibrary.get_material_instance_scalar_parameter_value(obj, name))
    except Exception as error:
        return "unavailable: " + str(error)

def texture_info(tex):
    if tex is None:
        return None
    info = {"name": tex.get_name(), "class": tex.get_class().get_name()}
    for prop in ("srgb", "compression_settings", "mip_gen_settings"):
        try:
            info[prop] = str(tex.get_editor_property(prop))
        except Exception as error:
            info[prop] = str(error)
    try:
        info["size_x"] = int(tex.blueprint_get_size_x())
        info["size_y"] = int(tex.blueprint_get_size_y())
    except Exception as error:
        info["size"] = str(error)
    return info

payload = {
    "texture": texture_info(texture),
    "mi_scalars": {name: scalar(water, name) for name in
                   ("VerticalShoal", "HorizontalShoal", "ShoalDepthCm", "RunupVisual", "RippleStrength")},
    "mid_scalars": {name: scalar(mid, name) for name in
                    ("VerticalShoal", "HorizontalShoal", "ShoalDepthCm", "RunupVisual")},
    "lagoon": {
        "vertical_shoal": float(lagoon.get_editor_property("vertical_shoal")),
        "horizontal_shoal": float(lagoon.get_editor_property("horizontal_shoal")),
        "shoal_depth_cm": float(lagoon.get_editor_property("shoal_depth_cm")),
        "rest_height_n": int(lagoon.get_editor_property("rest_height_n")),
        "rest_height_count": len(lagoon.get_editor_property("rest_height_cm")),
        "rest_height_sample": [float(v) for v in list(lagoon.get_editor_property("rest_height_cm"))[:4]],
    },
    "parent_expressions": [],
}
try:
    payload["mi_texture"] = str(ue.MaterialEditingLibrary.get_material_instance_texture_parameter_value(water, "RestHeight"))
except Exception as error:
    payload["mi_texture"] = str(error)
try:
    for expr in ue.MaterialEditingLibrary.get_material_expressions(mat):
        payload["parent_expressions"].append(expr.get_class().get_name())
except Exception as error:
    payload["parent_expressions"] = [str(error)]

path = OUT / "inspect.json"
path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
ue.log("Wrote " + str(path))

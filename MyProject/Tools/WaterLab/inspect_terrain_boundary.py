"""Inspect live v08.1 and v08.3 water/terrain clipping inputs. Does not save."""
from pathlib import Path
import json
import unreal as ue

OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v084TerrainBoundary"
OUT.mkdir(parents=True, exist_ok=True)


def material_info(path):
    mat = ue.EditorAssetLibrary.load_asset(path)
    if mat is None:
        return {"path": path, "missing": True}
    info = {"path": path, "class": mat.get_class().get_name()}
    for prop in (
        "blend_mode", "shading_model", "two_sided", "opacity_mask_clip_value",
        "material_domain", "use_material_attributes",
    ):
        try:
            info[prop] = str(mat.get_editor_property(prop))
        except Exception as error:
            info[prop] = "unavailable: " + str(error)
    try:
        info["expressions"] = [
            expr.get_class().get_name()
            for expr in ue.MaterialEditingLibrary.get_material_expressions(mat)
        ]
    except Exception as error:
        info["expressions"] = "unavailable: " + str(error)
    return info


def mesh_info(path):
    mesh = ue.EditorAssetLibrary.load_asset(path)
    if mesh is None:
        return {"path": path, "missing": True}
    info = {"path": path}
    try:
        info["collision"] = str(mesh.get_editor_property("body_setup"))
    except Exception as error:
        info["collision"] = str(error)
    try:
        bounds = mesh.get_bounding_box()
        info["bounds"] = str(bounds)
    except Exception as error:
        info["bounds"] = str(error)
    return info


payload = {
    "v081_water": material_info("/Game/WaterLab_v081SimpleBeach/M_Water"),
    "v081_coast": material_info("/Game/WaterLab_v081SimpleBeach/M_Coast"),
    "v081_rock": material_info("/Game/WaterLab_v081SimpleBeach/M_ContactRock"),
    "v083_water": material_info("/Game/WaterLab_v083ShallowWaves/M_Water"),
    "v083_height": None,
    "v081_shelf": mesh_info("/Game/WaterLab_v081SimpleBeach/SM_Shelf"),
    "v081_water_grid": mesh_info("/Game/WaterLab_v081SimpleBeach/SM_WaterGrid_25"),
}
tex = ue.EditorAssetLibrary.load_asset("/Game/WaterLab_v083ShallowWaves/T_ShelfHeight")
if tex:
    payload["v083_height"] = {
        "size_x": int(tex.blueprint_get_size_x()),
        "size_y": int(tex.blueprint_get_size_y()),
        "srgb": str(tex.get_editor_property("srgb")),
        "compression": str(tex.get_editor_property("compression_settings")),
    }
path = OUT / "inspect.json"
path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
ue.log("Wrote " + str(path))

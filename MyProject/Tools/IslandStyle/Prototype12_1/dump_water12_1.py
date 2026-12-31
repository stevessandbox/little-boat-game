"""Dump Prototype 12 water, refraction, normals and Gerstner wave settings."""
import json
from pathlib import Path

import unreal as ue

MAP = "/Game/IslandStyle/Prototype12/L_ShelteredIsle_ReefLook"
SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype12_1"
SAVED.mkdir(parents=True, exist_ok=True)
MEL = ue.MaterialEditingLibrary
KEYS = (
    "Refraction", "Refraction Far", "Multiply Refraction", "Depth for Min Refraction",
    "Default Near Normal Strength", "Default Distant Normal Strength", "Default Distant Normal StrengthB",
    "Default Near Water Scale", "Default Distant Water Scale", "Water Roughness", "Water Specular",
    "Water Fresnel Roughness", "Water Fresnel Specular",
)


def params(mat):
    if not mat:
        return None
    values = {"path": mat.get_path_name(), "parent": None, "scalars": {}, "vectors": {}, "switches": {}}
    parent = mat.get_editor_property("parent") if isinstance(mat, ue.MaterialInstance) else None
    values["parent"] = parent.get_path_name() if parent else None
    for n in MEL.get_scalar_parameter_names(mat):
        name = str(n)
        if name in KEYS or "Normal" in name or "Refract" in name or "Wave" in name or "Scale" in name:
            values["scalars"][name] = (
                MEL.get_material_instance_scalar_parameter_value(mat, n)
                if isinstance(mat, ue.MaterialInstance)
                else MEL.get_material_default_scalar_parameter_value(mat, n)
            )
    for n in MEL.get_vector_parameter_names(mat):
        name = str(n)
        if name in ("Water Albedo", "Scattering", "Absorption"):
            c = (
                MEL.get_material_instance_vector_parameter_value(mat, n)
                if isinstance(mat, ue.MaterialInstance)
                else MEL.get_material_default_vector_parameter_value(mat, n)
            )
            values["vectors"][name] = [round(c.r, 5), round(c.g, 5), round(c.b, 5), round(c.a, 5)]
    for n in MEL.get_static_switch_parameter_names(mat):
        name = str(n)
        values["switches"][name] = (
            MEL.get_material_instance_static_switch_parameter_value(mat, n)
            if isinstance(mat, ue.MaterialInstance)
            else MEL.get_material_default_static_switch_parameter_value(mat, n)
        )
    try:
        values["refraction_method"] = str(mat.get_editor_property("refraction_method") if not parent else parent.get_editor_property("refraction_method"))
    except Exception as err:
        values["refraction_method"] = str(err)
    return values


def wave_info(body):
    out = {}
    w = body.get_water_body_component()
    waves = w.get_water_waves()
    out["waves"] = waves.get_path_name() if waves else None
    asset = None
    try:
        asset = waves.get_editor_property("water_waves_asset") if waves else None
    except Exception as err:
        out["asset_error"] = str(err)
    if asset:
        out["asset"] = asset.get_path_name()
        src = asset.get_editor_property("water_waves")
        out["source"] = src.get_class().get_name() if src else None
        if src:
            for key in (
                "num_waves", "seed", "randomness", "min_wavelength", "max_wavelength",
                "min_amplitude", "max_amplitude", "wavelength_falloff", "amplitude_falloff",
                "wind_angle_deg", "direction_angular_spread_deg", "small_wave_steepness",
                "large_wave_steepness", "max_wave_height",
            ):
                try:
                    out[key] = src.get_editor_property(key)
                except Exception:
                    pass
            try:
                gerstner = src.get_editor_property("gerstner_waves")
                out["gerstner_count"] = len(gerstner)
                out["gerstner"] = []
                for g in gerstner:
                    row = {}
                    for key in ("wavelength", "amplitude", "steepness", "direction"):
                        try:
                            val = g.get_editor_property(key)
                            row[key] = [val.x, val.y] if hasattr(val, "x") else val
                        except Exception:
                            pass
                    out["gerstner"].append(row)
            except Exception as err:
                out["gerstner_error"] = str(err)
    return out


def dump():
    check = ue.EditorLoadingAndSavingUtils.load_map(MAP)
    if not check:
        raise RuntimeError("load " + MAP)
    eas = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    body = [a for a in eas.get_all_level_actors() if isinstance(a, ue.WaterBodyOcean)][0]
    w = body.get_water_body_component()
    parent = ue.load_asset("/Water/Materials/WaterSurface/Water_Material.Water_Material")
    out = {
        "ocean": params(w.get_water_material()),
        "lod": params(w.get_editor_property("water_static_mesh_material")),
        "parent": params(parent),
        "waves": wave_info(body),
    }
    try:
        out["parent_refraction_method"] = str(parent.get_editor_property("refraction_method"))
    except Exception as err:
        out["parent_refraction_method"] = str(err)
    (SAVED / "water_dump.json").write_text(json.dumps(out, indent=1, default=str))
    ue.log("UW121 dumped water")


dump()

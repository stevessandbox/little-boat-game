"""Apply a named material variant on the isolated v08.8 water instances only."""
from pathlib import Path
import os

import unreal as ue

ROOT = "/Game/WaterLab_v088NativeWaterArt"
VARIANT = os.environ.get("WATERLAB_ART_VARIANT", "B")
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v088NativeWaterArt" / f"tune_variant_{VARIANT}.txt"

MATERIALS = (
    "MI_Water_Ocean_Art",
    "MI_Water_Lake_Art",
    "MI_Water_River_Art",
    "MI_Water_Ocean_LOD_Art",
    "MI_Water_Lake_LOD_Art",
    "MI_Water_River_LOD_Art",
    "MI_Water_River_To_Ocean_Art",
    "MI_Water_River_To_Lake_Art",
    "MI_Water_FarMesh_Art",
)

VARIANTS = {
    "A": {
        "vectors": {
            "Water Albedo": (0.38, 0.58, 0.64, 0.42),
            "Scattering": (0.16, 0.70, 0.78, 0.52),
            "Absorption": (22.0, 78.0, 210.0, 6.5),
        },
        "scalars": {
            "Water Roughness": 0.075,
            "Water Specular": 0.155,
            "Water Fresnel Roughness": 0.145,
            "Water Fresnel Specular": 0.155,
            "Default Near Normal Strength": 0.17,
            "Default Distant Normal Strength": 0.20,
            "Default Distant Normal StrengthB": 0.16,
            "Refraction": 1.08,
            "Foam Opacity": 0.42,
            "Foam Boost": 0.48,
            "FoamContrast": 0.65,
        },
    },
    "B": {
        "vectors": {
            "Water Albedo": (0.62, 0.78, 0.80, 0.46),
            "Scattering": (0.28, 0.92, 0.95, 0.46),
            "Absorption": (14.0, 120.0, 300.0, 7.2),
        },
        "scalars": {
            "Water Roughness": 0.055,
            "Water Specular": 0.18,
            "Water Fresnel Roughness": 0.12,
            "Water Fresnel Specular": 0.18,
            "Default Near Normal Strength": 0.20,
            "Default Distant Normal Strength": 0.24,
            "Default Distant Normal StrengthB": 0.18,
            "Refraction": 1.10,
            "Foam Opacity": 0.50,
            "Foam Boost": 0.55,
            "FoamContrast": 0.75,
        },
    },
}


def apply(material, config):
    for name, value in config["scalars"].items():
        ue.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(material, name, float(value))
    for name, rgba in config["vectors"].items():
        ue.MaterialEditingLibrary.set_material_instance_vector_parameter_value(
            material, name, ue.LinearColor(rgba[0], rgba[1], rgba[2], rgba[3])
        )
    ue.MaterialEditingLibrary.update_material_instance(material)
    ue.EditorAssetLibrary.save_asset(material.get_path_name())


def main():
    if VARIANT not in VARIANTS:
        raise RuntimeError("Unknown variant " + VARIANT)
    config = VARIANTS[VARIANT]
    lines = ["variant=" + VARIANT]
    for name in MATERIALS:
        path = f"{ROOT}/{name}.{name}"
        material = ue.load_asset(path)
        if material is None:
            raise RuntimeError("Missing " + path)
        apply(material, config)
        albedo = ue.MaterialEditingLibrary.get_material_instance_vector_parameter_value(material, "Water Albedo")
        lines.append(f"{name} albedo={albedo}")
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    ue.log("Native water art dump written to " + str(OUT))


main()

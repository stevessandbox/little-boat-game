"""Dump native ocean material instance parameters."""
from pathlib import Path

import unreal as ue


OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW01" / "matparams.txt"
LINES = []
PATHS = (
    "/Water/Materials/WaterSurface/Water_Material_Ocean",
    "/Water/Materials/WaterSurface/Water_Material_Ocean_LOD",
    "/Water/Materials/WaterSurface/Water_Material_Inst",
    "/Water/Materials/WaterSurface/Water_Material",
)


def log(text):
    LINES.append(str(text))
    ue.log(str(text))


registry = ue.AssetRegistryHelpers.get_asset_registry()
registry.scan_paths_synchronous(["/Water"], True)
lib = ue.MaterialEditingLibrary

for path in PATHS:
    asset = ue.load_object(None, f"{path}.{path.rsplit('/', 1)[-1]}")
    log(f"asset {path}={asset} class={asset.get_class().get_name() if asset else None}")
    if asset is None:
        continue
    try:
        parent = asset.get_editor_property("parent")
        log(f"  parent={parent}")
    except Exception as exc:
        log(f"  parent failed: {exc}")
    for getter, kind in (
        ("get_scalar_parameter_names", "scalar"),
        ("get_vector_parameter_names", "vector"),
        ("get_texture_parameter_names", "texture"),
        ("get_static_switch_parameter_names", "switch"),
    ):
        method = getattr(lib, getter, None)
        if method is None:
            log(f"  missing {getter}")
            continue
        try:
            names = method(asset)
        except Exception as exc:
            log(f"  {kind} names failed: {exc}")
            continue
        log(f"  {kind} count={len(names)}")
        for name in names:
            value = None
            try:
                if kind == "scalar":
                    value = lib.get_material_instance_scalar_parameter_value(asset, name)
                elif kind == "vector":
                    value = lib.get_material_instance_vector_parameter_value(asset, name)
                elif kind == "texture":
                    value = lib.get_material_instance_texture_parameter_value(asset, name)
                elif kind == "switch":
                    value = lib.get_material_instance_static_switch_parameter_value(asset, name)
            except Exception as exc:
                value = f"read failed: {exc}"
            log(f"    {name}={value}")

OUT.write_text("\n".join(LINES) + "\n", encoding="utf-8")
ue.log("Wrote " + str(OUT))

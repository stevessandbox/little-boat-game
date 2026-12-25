"""Dump native ocean material usage for NW01."""
from pathlib import Path

import unreal as ue


OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW01" / "diag_nw01_material.txt"
PATHS = (
    "/Water/Materials/WaterSurface/Water_Material_Ocean.Water_Material_Ocean",
    "/Water/Materials/WaterSurface/Water_Material.Water_Material",
    "/Water/Materials/WaterSurface/Water_FarMesh.Water_FarMesh",
    "/Water/Materials/WaterSurface/LODs/Water_Material_Ocean_LOD.Water_Material_Ocean_LOD",
    "/Water/Materials/WaterInfo/DrawWaterInfo.DrawWaterInfo",
)


def log(lines, text):
    lines.append(str(text))
    ue.log(str(text))


def main():
    lines = []
    registry = ue.AssetRegistryHelpers.get_asset_registry()
    registry.scan_paths_synchronous(["/Water"], True)
    for path in PATHS:
        asset = ue.load_object(None, path)
        log(lines, f"{path} -> {asset}")
        if not asset:
            continue
        for name in (
            "material_domain", "blend_mode", "shading_model", "use_material_attributes",
            "b_used_with_water", "used_with_water",
        ):
            try:
                log(lines, f"  {name}={asset.get_editor_property(name)}")
            except Exception as exc:
                log(lines, f"  {name} failed: {exc}")
        parent = None
        try:
            parent = asset.get_editor_property("parent")
        except Exception:
            parent = None
        if parent:
            log(lines, f"  parent={parent}")
            for name in ("material_domain", "blend_mode", "shading_model", "b_used_with_water", "used_with_water"):
                try:
                    log(lines, f"  parent.{name}={parent.get_editor_property(name)}")
                except Exception as exc:
                    log(lines, f"  parent.{name} failed: {exc}")
        try:
            log(lines, f"  usage_water={asset.check_material_usage(ue.MaterialUsage.MATUSAGE_WATER)}")
        except Exception as exc:
            log(lines, f"  usage_water failed: {exc}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    ue.log("Wrote " + str(OUT))
    ue.SystemLibrary.quit_editor()


if __name__ == "__main__":
    main()

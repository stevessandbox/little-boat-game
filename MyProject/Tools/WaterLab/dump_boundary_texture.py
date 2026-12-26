"""Dump v08.4 height texture settings. Does not save."""
from pathlib import Path
import json
import unreal as ue

OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v084TerrainBoundary"
texture = ue.EditorAssetLibrary.load_asset("/Game/WaterLab_v084TerrainBoundary/T_ShelfHeight")
info = {}
for prop in ("srgb", "compression_settings", "mip_gen_settings", "filter", "never_stream"):
    try:
        info[prop] = str(texture.get_editor_property(prop))
    except Exception as error:
        info[prop] = str(error)
info["size"] = [int(texture.blueprint_get_size_x()), int(texture.blueprint_get_size_y())]
exported = OUT / "T_ShelfHeight_exported.png"
task = ue.AssetExportTask()
task.object = texture
task.filename = str(exported)
task.automated = True
task.replace_identical = True
task.prompt = False
info["export"] = bool(ue.Exporter.run_asset_export_task(task))
path = OUT / "texture_dump.json"
path.write_text(json.dumps(info, indent=2), encoding="utf-8")
ue.log("Wrote " + str(path))

"""Dump imported shelf-height texture and sample-node settings. Does not save."""
from pathlib import Path
import json
import unreal as ue

OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "WaterLab_v083ShallowWaves"
OUT.mkdir(parents=True, exist_ok=True)
texture = ue.EditorAssetLibrary.load_asset("/Game/WaterLab_v083ShallowWaves/T_ShelfHeight")
mat = ue.EditorAssetLibrary.load_asset("/Game/WaterLab_v083ShallowWaves/M_Water")
info = {"texture": {}, "samples": []}
for prop in ("srgb", "compression_settings", "mip_gen_settings", "filter",
             "compression_none", "lod_group", "never_stream"):
    try:
        info["texture"][prop] = str(texture.get_editor_property(prop))
    except Exception as error:
        info["texture"][prop] = str(error)
try:
    info["texture"]["size"] = [int(texture.blueprint_get_size_x()), int(texture.blueprint_get_size_y())]
except Exception as error:
    info["texture"]["size"] = str(error)
try:
    source = texture.get_editor_property("source")
    info["texture"]["source"] = str(source)
except Exception as error:
    info["texture"]["source"] = str(error)

exported = OUT / "T_ShelfHeight_exported.png"
task = ue.AssetExportTask()
task.object = texture
task.filename = str(exported)
task.automated = True
task.replace_identical = True
task.prompt = False
try:
    info["export"] = bool(ue.Exporter.run_asset_export_task(task))
except Exception as error:
    info["export"] = str(error)

for expr in ue.MaterialEditingLibrary.get_material_expressions(mat):
    name = expr.get_class().get_name()
    if "Texture" in name or name == "MaterialExpressionCustom":
        row = {"class": name}
        for prop in ("parameter_name", "sampler_type", "mip_value_mode", "const_mip_value",
                     "desc", "description", "code"):
            try:
                row[prop] = str(expr.get_editor_property(prop))[:240]
            except Exception:
                pass
        info["samples"].append(row)

path = OUT / "texture_dump.json"
path.write_text(json.dumps(info, indent=2), encoding="utf-8")
ue.log("Wrote " + str(path))

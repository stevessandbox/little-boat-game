"""Recompile and save the isolated v08.3 water material. Never writes reference maps."""
import unreal as ue

ROOT = "/Game/WaterLab_v083ShallowWaves"
PROTECTED = (
    "/Game/WaterLab_v07Terrain",
    "/Game/WaterLab_v08LivingCoast",
    "/Game/WaterLab_v081SimpleBeach",
)
for path in PROTECTED:
    if not ue.EditorAssetLibrary.does_directory_exist(path):
        raise RuntimeError("Missing protected folder " + path)

mat = ue.EditorAssetLibrary.load_asset(ROOT + "/M_Water")
mi = ue.EditorAssetLibrary.load_asset(ROOT + "/MI_Lagoon")
rock = ue.EditorAssetLibrary.load_asset(ROOT + "/M_ContactRock")
rock_mi = ue.EditorAssetLibrary.load_asset(ROOT + "/MI_ContactRock")
if not all((mat, mi, rock, rock_mi)):
    raise RuntimeError("Missing isolated water or rock assets")

for asset in (mat, rock):
    errors = ue.MaterialEditingLibrary.recompile_material(asset)
    if errors:
        raise RuntimeError(asset.get_name() + ": " + "\n".join(errors))
    ue.MaterialEditingLibrary.update_material_instance(mi if asset == mat else rock_mi)
    if not ue.EditorAssetLibrary.save_asset(asset.get_path_name()):
        raise RuntimeError("Could not save " + asset.get_name())
if not ue.EditorAssetLibrary.save_asset(ROOT + "/MI_Lagoon"):
    raise RuntimeError("Could not save MI_Lagoon")
if not ue.EditorAssetLibrary.save_asset(ROOT + "/MI_ContactRock"):
    raise RuntimeError("Could not save MI_ContactRock")
if ue.EditorAssetLibrary.does_asset_exist(ROOT + "/M_DebugHeight"):
    ue.EditorAssetLibrary.delete_asset(ROOT + "/M_DebugHeight")
ue.log("Recompiled and saved isolated v08.3 water materials")

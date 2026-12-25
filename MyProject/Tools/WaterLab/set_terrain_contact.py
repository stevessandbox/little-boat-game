"""Set ContactAmount on the isolated terrain-contact instances. Does not touch protected maps."""
import unreal as ue

ROOT = "/Game/WaterLab_v07Terrain"
hide = ue.SystemLibrary.get_command_line().find("TerrainHide") >= 0
amount = 0.0 if hide else 1.0
for name in ("MI_ContactSand", "MI_ContactRock"):
    mi = ue.EditorAssetLibrary.load_asset(f"{ROOT}/{name}")
    if not mi:
        raise RuntimeError("Missing " + name)
    ue.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi, "ContactAmount", amount)
    ue.EditorAssetLibrary.save_asset(f"{ROOT}/{name}", False)
    ue.log(f"{name} ContactAmount={amount:.1f}")

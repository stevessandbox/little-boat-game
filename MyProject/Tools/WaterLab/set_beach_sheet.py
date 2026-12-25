"""Set sheet and contact amounts on the isolated beach prototype. Does not touch protected maps."""
import unreal as ue

ROOT = "/Game/WaterLab_v08Beach"
hide = ue.SystemLibrary.get_command_line().find("BeachHide") >= 0
amount = 0.0 if hide else 1.0
for name, param in (("MI_BeachSheet", "SheetAmount"),
                    ("MI_ContactSand", "ContactAmount"),
                    ("MI_ContactRock", "ContactAmount")):
    mi = ue.EditorAssetLibrary.load_asset(f"{ROOT}/{name}")
    if not mi:
        raise RuntimeError("Missing " + name)
    ue.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi, param, amount)
    ue.EditorAssetLibrary.save_asset(f"{ROOT}/{name}", False)
    ue.log(f"{name} {param}={amount:.1f}")

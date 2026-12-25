"""Set sheet and wetness amounts on the isolated swash prototype. Does not touch protected maps."""
import unreal as ue

ROOT = "/Game/WaterLab_v09Swash"
hide_sheet = ue.SystemLibrary.get_command_line().find("SwashHideSheet") >= 0
hide_wet = ue.SystemLibrary.get_command_line().find("SwashHideWet") >= 0
hide_both = ue.SystemLibrary.get_command_line().find("SwashHide") >= 0
sheet = 0.0 if hide_sheet or hide_both else 1.0
wet = 0.0 if hide_wet or hide_both else 1.0
for name, param, amount in (("MI_SwashSheet", "SheetAmount", sheet),
                            ("MI_SwashSand", "WetAmount", wet)):
    mi = ue.EditorAssetLibrary.load_asset(f"{ROOT}/{name}")
    if not mi:
        raise RuntimeError("Missing " + name)
    ue.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi, param, amount)
    ue.EditorAssetLibrary.save_asset(f"{ROOT}/{name}", False)
    ue.log(f"{name} {param}={amount:.1f}")

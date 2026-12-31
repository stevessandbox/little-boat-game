"""Read-only inspection of the Prototype 08 map: rocks, water and available APIs."""
import json
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype09"
MAP = "/Game/IslandStyle/Prototype08/L_ShelteredIsle_RootIntegration"
MEL = ue.MaterialEditingLibrary


def prop(o, k):
    try:
        v = o.get_editor_property(k)
        return v.get_path_name() if isinstance(v, ue.Object) else str(v)
    except Exception as e:
        return "ERR " + str(e)[:80]


def main():
    assert ue.EditorLoadingAndSavingUtils.load_map(MAP)
    out = dict(rocks=[], classes={})
    for a in ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors():
        c = a.get_class().get_name()
        out["classes"][c] = out["classes"].get(c, 0) + 1
        if isinstance(a, ue.StaticMeshActor):
            sm = a.static_mesh_component.static_mesh
            if "/Rocks/" in sm.get_path_name():
                l, r = a.get_actor_location(), a.get_actor_rotation()
                out["rocks"].append(dict(label=a.get_actor_label(), mesh=sm.get_path_name(), folder=str(a.get_folder_path()),
                                         loc=[l.x, l.y, l.z], rot=[r.pitch, r.yaw, r.roll], s=a.get_actor_scale3d().x))
        elif isinstance(a, ue.WaterBody):
            w = a.get_water_body_component()
            out["water"] = {k: prop(w, k) for k in ("water_material", "underwater_post_process_material", "underwater_post_process_settings",
                                                     "target_wave_mask_depth", "max_wave_height_offset", "affects_landscape")}
            wv = w.get_water_waves()
            out["water"]["waves"] = prop(wv, "water_waves_asset")
            try:
                out["water"]["max_wave"] = w.get_max_wave_height()
            except Exception as e:
                out["water"]["max_wave"] = str(e)
            m = w.get_editor_property("water_material")
            out["water_scalars"] = {str(n): MEL.get_material_instance_scalar_parameter_value(m, n) for n in MEL.get_scalar_parameter_names(m)}
        elif "Rowboat" in c:
            l = a.get_actor_location()
            out["boat"] = [l.x, l.y, l.z]
    out["api"] = {k: hasattr(ue, k) for k in ("NiagaraExternalEditUtilities", "NiagaraStatelessEmitter", "NiagaraSystemFactoryNew",
                                               "ObjectIterator", "MaterialExpressionCustomPrimitiveData", "SubobjectDataSubsystem")}
    out["api"]["ext"] = [n for n in dir(ue) if "Niagara" in n and ("Ext" in n or "Toolset" in n or "Edit" in n)]
    sysa = ue.load_asset("/Niagara/DefaultAssets/Templates/Systems/FountainLightweight")
    probe = {}
    for o in ue.ObjectIterator(ue.NiagaraStatelessEmitter):
        if o.get_path_name().startswith(sysa.get_path_name()):
            probe["path"] = o.get_path_name()
            probe["state"] = o.get_editor_property("emitter_state").export_text()
            probe["spawn"] = [s.export_text() for s in o.get_editor_property("spawn_infos")]
            probe["mods"] = {}
            for m in o.get_editor_property("modules"):
                d = {}
                for k in dir(m):
                    if k.startswith("_"):
                        continue
                    try:
                        v = m.get_editor_property(k)
                        d[k] = v.export_text() if hasattr(v, "export_text") else str(v)
                    except Exception:
                        pass
                d["module_enabled"] = prop(m, "module_enabled")
                probe["mods"][m.get_class().get_name()] = d
            probe["rend"] = [r.get_class().get_name() + " " + prop(r, "material") for r in o.get_editor_property("renderer_properties")]
    out["niagara"] = probe
    (SAVED / "inspect.json").write_text(json.dumps(out, indent=1))
    ue.log(f"UW09 inspected {len(out['rocks'])} rocks")


main()

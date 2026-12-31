"""Read crab mesh bounds and extreme vertices. Does not save assets."""
import json
from pathlib import Path

import unreal as ue

SAVED = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "IslandStyle" / "Prototype14_4"
MESH = "/Game/IslandStyle/Prototype14_3/LandWildlife/Meshes/SM_Crab_Beach.SM_Crab_Beach"


def vertex_id(i):
    try:
        return ue.VertexID(i)
    except Exception:
        vid = ue.VertexID()
        for name in ("id", "id_value", "value"):
            try:
                vid.set_editor_property(name, i)
                return vid
            except Exception:
                pass
        return i


def main():
    SAVED.mkdir(parents=True, exist_ok=True)
    mesh = ue.load_asset(MESH)
    bounds = mesh.get_bounds()
    report = dict(
        origin=[bounds.origin.x, bounds.origin.y, bounds.origin.z],
        extent=[bounds.box_extent.x, bounds.box_extent.y, bounds.box_extent.z],
        verts=mesh.get_static_mesh_description(0).get_vertex_count(),
    )
    desc = mesh.get_static_mesh_description(0)
    xs, ys, zs = [], [], []
    low = []
    errors = []
    for i in range(desc.get_vertex_count()):
        p = None
        for candidate in (vertex_id(i), i):
            try:
                p = desc.get_vertex_position(candidate)
                break
            except Exception as exc:
                errors.append(str(exc))
        if p is None:
            continue
        xs.append(p.x); ys.append(p.y); zs.append(p.z)
        if abs(p.y) > 12.0 and p.z < 3.0:
            low.append([round(p.x, 2), round(p.y, 2), round(p.z, 2)])
    if xs:
        report["min"] = [min(xs), min(ys), min(zs)]
        report["max"] = [max(xs), max(ys), max(zs)]
        low.sort(key=lambda v: (-abs(v[1]), v[0]))
        report["low_wide"] = low[:30]
    else:
        report["vertex_error"] = errors[:3]
        report["methods"] = [m for m in dir(desc) if "vert" in m.lower() or "pos" in m.lower()]
    (SAVED / "mesh_inspect.json").write_text(json.dumps(report, indent=1))
    ue.log("LIFE144 mesh " + json.dumps(report))


main()

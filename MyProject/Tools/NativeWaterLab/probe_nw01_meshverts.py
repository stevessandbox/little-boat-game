"""Dump water-info mesh vertex positions from the mesh description."""
from pathlib import Path

import unreal as ue


MAP_PATH = "/Game/NativeWaterLab/L_NW01_Ocean"
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW01" / "meshverts.txt"
LINES = []


def log(text):
    LINES.append(str(text))
    ue.log(str(text))


if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("Could not load " + MAP_PATH)

actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
ocean = next(a for a in actors if isinstance(a, ue.WaterBodyOcean))
info = next(c for c in ocean.get_components_by_class(ue.StaticMeshComponent) if c.get_name() == "WaterInfoMeshComponent")
mesh = info.static_mesh
desc = mesh.get_static_mesh_description(0)
log(f"desc methods={[n for n in dir(desc) if 'vert' in n.lower() or 'pos' in n.lower()]}")
log(f"vertex_count={desc.get_vertex_count()}")

positions = []
# Try several VertexID constructions.
for i in range(desc.get_vertex_count()):
    pos = None
    errors = []
    for maker in (
        lambda i=i: desc.get_vertex_position(i),
        lambda i=i: desc.get_vertex_position(ue.VertexID(i)),
        lambda i=i: desc.get_vertex_position(ue.VertexID(id_value=i)),
    ):
        try:
            pos = maker()
            break
        except Exception as exc:
            errors.append(str(exc))
    if pos is None:
        log("vertex read failed: " + " | ".join(errors[:3]))
        break
    positions.append(pos)

if positions:
    xs = [p.x for p in positions]
    ys = [p.y for p in positions]
    log(f"vert x=[{min(xs):.1f},{max(xs):.1f}] y=[{min(ys):.1f},{max(ys):.1f}]")
    inner = [p for p in positions if abs(p.x) < 20000.0 and abs(p.y) < 20000.0]
    log(f"inner_verts={len(inner)}")
    if inner:
        ixs = [p.x for p in inner]
        iys = [p.y for p in inner]
        log(f"inner x=[{min(ixs):.1f},{max(ixs):.1f}] y=[{min(iys):.1f},{max(iys):.1f}]")
        for p in inner:
            log(f"  {p.x:.1f},{p.y:.1f},{p.z:.1f}")

OUT.write_text("\n".join(LINES) + "\n", encoding="utf-8")
ue.log("Wrote " + str(OUT))

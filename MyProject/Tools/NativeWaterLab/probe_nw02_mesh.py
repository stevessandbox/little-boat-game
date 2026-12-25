"""Probe NW02 island mesh bounds and terrain heights. Does not save the map."""
from pathlib import Path

import unreal as ue


MAP_PATH = "/Game/NativeWaterLab/L_NW02_Shoreline"
OUT = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_saved_dir())) / "NativeWaterLab_NW02" / "probe_mesh.txt"
LINES = []


def log(text):
    LINES.append(str(text))
    ue.log(str(text))


if not ue.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("Could not load " + MAP_PATH)

actors = list(ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors())
world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
island = next(a for a in actors if a.get_actor_label() == "Island")
mesh = island.static_mesh_component.static_mesh
bounds = mesh.get_bounding_box()
log(f"mesh={mesh.get_path_name()}")
log(f"actor_scale={island.get_actor_scale3d()}")
log(f"bounds min=({bounds.min.x:.1f},{bounds.min.y:.1f},{bounds.min.z:.1f}) max=({bounds.max.x:.1f},{bounds.max.y:.1f},{bounds.max.z:.1f})")

desc = mesh.get_static_mesh_description(0)
log(f"vertex_count={desc.get_vertex_count()}")
samples = []
for i in range(desc.get_vertex_count()):
    pos = None
    for maker in (
        lambda i=i: desc.get_vertex_position(i),
        lambda i=i: desc.get_vertex_position(ue.VertexID(i)),
        lambda i=i: desc.get_vertex_position(ue.VertexID(id_value=i)),
    ):
        try:
            pos = maker()
            break
        except Exception:
            continue
    if pos is None:
        log("vertex read failed")
        break
    samples.append(pos)

if samples:
    zs = [p.z for p in samples]
    log(f"vert z=[{min(zs):.1f},{max(zs):.1f}]")
    for label, x, y in (
        ("origin", 0.0, 0.0),
        ("south waterline", 0.0, -4300.0),
        ("lowbeach cam", 0.0, -5150.0),
        ("shoreclose cam", 0.0, -4580.0),
        ("south offshore", 0.0, -6800.0),
        ("ridge cam", 0.0, 5700.0),
        ("rocks cam", -4900.0, -100.0),
        ("inlet cam", 5400.0, 0.0),
    ):
        nearest = min(samples, key=lambda p: (p.x - x) ** 2 + (p.y - y) ** 2)
        log(f"nearest {label} ({nearest.x:.1f},{nearest.y:.1f},{nearest.z:.1f})")

for actor in actors:
    if isinstance(actor, ue.CameraActor):
        loc = actor.get_actor_location()
        rot = actor.get_actor_rotation()
        start = ue.Vector(loc.x, loc.y, loc.z + 5000.0)
        end = ue.Vector(loc.x, loc.y, loc.z - 20000.0)
        hit = ue.SystemLibrary.line_trace_single(
            world, start, end, ue.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [],
            ue.DrawDebugTrace.NONE, True)
        log(f"camera {actor.get_actor_label()} loc=({loc.x:.1f},{loc.y:.1f},{loc.z:.1f}) rot=({rot.pitch:.1f},{rot.yaw:.1f}) hit={hit}")

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text("\n".join(LINES) + "\n", encoding="utf-8")
log("Wrote " + str(OUT))

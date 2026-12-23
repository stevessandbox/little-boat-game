"""Generate WaterLab v0.4 in a dedicated editor commandlet; never load or edit a reference map."""
from pathlib import Path
import sys

import unreal as ue

sys.path.insert(0, str(Path(__file__).parent))
import build_blue as blue
from build_lab import actors, assets, check

ROOT = "/Game/WaterLab_v04"
LEVEL = ROOT + "/L_WaterLab_v04"


def build():
    if assets.list_assets(ROOT, recursive=True):
        raise RuntimeError(f"Refusing to replace assets in {ROOT}. Use an isolated copy.")
    # Reuse the unmodified blue generator, including its optics, light and framing.
    # Redirect both paths before it creates any packages; this process exits after build.
    blue.ROOT, blue.LEVEL = ROOT, LEVEL
    blue.build()
    placed = actors.get_all_level_actors()
    water, = [a for a in placed if isinstance(a, ue.LagoonSurface)]
    proxy, = [a for a in placed if a.get_actor_label() == "Boat proxy"]
    mesh = proxy.static_mesh_component.get_editor_property("static_mesh")
    check(mesh.get_path_name().startswith(ROOT + "/SM_Boat."), "independent boat mesh")
    boat = check(actors.spawn_actor_from_class(
        ue.FloatingBoat, proxy.get_actor_location(), proxy.get_actor_rotation()), "floating boat")
    boat.set_actor_label("Boat | Moored sailboat")
    boat.set_actor_scale3d(proxy.get_actor_scale3d())
    boat.get_editor_property("visual").set_static_mesh(mesh)
    response = boat.get_editor_property("buoyancy")
    response.set_editor_property("water", water)
    check(len(response.get_editor_property("stations")) == 8, "hull stations")
    check(actors.destroy_actor(proxy), "remove static presentation")
    actors.select_nothing()
    check(ue.EditorLoadingAndSavingUtils.save_map(boat.get_world(), LEVEL), "save moored boat map")
    ue.log(f"Floating boat built: {LEVEL}")


if __name__ == "__main__":
    build()

# Island Style Prototype 07: ground integration

Builds `/Game/IslandStyle/Prototype07/L_ShelteredIsle_GroundIntegration` from a copy of Prototype 06. Output goes to `Saved/IslandStyle/Prototype07/`. The tools depend on the Prototype 03 and 06 tools and saved sources.

## Rebuild

```powershell
$blender = 'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe'
.\run_ground07.ps1 -Mode Inspect        # read-only: heights, trees, foliage
python -B diagnose_roots.py
python -B fit_trees.py
& $blender --background --python export_meshes.py
python -B layout_ground07.py
python -B make_views.py
.\run_ground07.ps1 -Mode Build          # replaces /Game/IslandStyle/Prototype07
.\run_ground07.ps1 -Mode Before
.\run_ground07.ps1 -Mode After
.\run_ground07.ps1 -Mode InspectAfter
python -B make_comparisons.py
```

## Fitting roots to terrain

`root_fit.py` is the reusable part. All fitting happens offline, so there is no runtime deformation.

1. Wrap a heightfield in `Terrain(heights, origin, step)`, or pass any `ground(x, y)` function.
2. Pick or edit shapes in `VARIANTS` (Buttress, Runner, Fork, Grip). Length and radius are multiples of the trunk radius.
3. Call `root_system(ground, centre, trunk_radius, headings, rng, blocked)` for a whole tree, or `grow(...)` for one root.
4. Call `tube(mesh, spine, radius, flare, ground=ground)` to build geometry that uses the Prototype 03 bark material.
5. Convert to the tree's local space and merge, as `fit_trees.py` does.

`/Game/IslandStyle/Prototype07/Roots/SM_Root07_*` are the same four shapes baked on flat ground for quick reuse. On uneven ground, regenerate them with `grow`.

Meshes in `Trees/` are fitted to one site each. Moving or rotating one of those trees requires rerunning `fit_trees.py`.

## Ground

`layout_ground07.py` keeps the Prototype 06 dressing and re-scatters grass. The red channel of `T_Floor07_Masks` is the blade coverage of the placed instances. In `MI_Ground07_Island`, `NearTurf` sets how much green shows between blades up close.

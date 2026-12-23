# Little Boat Game — engineering notes

Keep this document current with significant implementation changes. Update the
relevant sections, including verification and remaining limits. The
[research findings](ENVIRONMENT_RESEARCH_FINDINGS.md) describe goals, not a
list of shipped features.

## WaterLab: ownership and recovery

- **Approved v0.1:** `MyProject/Content/WaterLab/L_WaterLab.umap` and its
  nine sibling assets. Commit `8127033` contains the original packages and
  generator. Use a separate checkout of that revision for the old source.
  `MyProject/Saved/WaterLab/` holds the original local captures, not tracked
  by Git. The reference map, not those PNGs, is the portable baseline.
- **Working v0.2:** `MyProject/Content/WaterLab_v02/L_WaterLab_v02.umap`.
  Both versions have their own `M_Water`, `MI_Lagoon`, `M_Coast`, `SM_Shelf`,
  `SM_Rock`, `SM_Grass`, `SM_Pine`, `SM_Pier` and `SM_Boat`. The duplication
  prevents a material or mesh edit from silently changing both sides of a
  comparison. Check the package path, not just the asset name.
- **Source of truth:** [coast.py](../MyProject/Tools/WaterLab/coast.py) for
  geometry and placement, [build_lab.py](../MyProject/Tools/WaterLab/build_lab.py)
  for material graphs, lighting and level construction. Both are under
  `MyProject/Tools/WaterLab/`. The saved packages are generated deliverables;
  in-editor edits do not flow back to Python. Prototype overrides on the
  working instance, then encode approved defaults in source and regenerate.
- `build()` creates a blank map in a dedicated editor process, refuses a
  populated destination and saves dirty content packages. It cannot merge
  edits or roll back partial builds. Rebuild in an isolated project copy;
  never clear the baseline. Neither map replaces the project startup map.

## Engine and material contract

Tested on UE 5.9.0, Windows DX12/SM6, Substrate, Lumen and ray tracing enabled
in `MyProject/Config/DefaultEngine.ini`. Generation uses the engine's
**PythonScriptPlugin, GeometryScripting and EditorScriptingUtilities** plus
`-AllowCommandletRendering`; `-nullrhi` cannot compile these materials.
The saved scene does not run the generator. No external art, Python packages,
Water Body plugin, engine patches or new runtime plugins are required.

`build_lab.py::water_graph()` connects `MaterialExpressionSubstrateSingleLayerWaterBSDF`
to Front Material. Keep the parallel `MaterialExpressionSingleLayerWaterMaterialOutput`:
UE 5.9's `RayTracingMaterialHitShaders.usf` still calls the legacy getters.
Removing it previously caused SM6 compilation errors. Scattering is albedo ×
extinction, absorption is extinction minus scattering. Phase and the transmitted
light multiplier are shared between both paths. Check legacy pin order and
recompile on engine upgrades.

The non-colliding `/Engine/BasicShapes/Plane` at Z = 0 uses `MI_Lagoon`, a
`MaterialInstanceConstant` inheriting `M_Water`. One UV tile spans 100 m;
both custom expressions multiply UV by 100. Rescaling the plane without
adjusting this changes the apparent wavelength. The renderer uses actual
scene depth and exponential RGB attenuation, not a painted depth ramp.

### v0.2 controls (v0.1 values where changed)

- `WaterExtinction` (1/cm): `(0.0062, 0.0026, 0.0018)` → `(0.0058, 0.00235, 0.0018)`.
  Red and green attenuate more slowly to preserve colour in shallow objects.
- `WaterAlbedo`: `(0.035, 0.37, 0.78)` → `(0.045, 0.405, 0.78)`. Controls
  the fraction scattered, not a surface paint colour.
- `RippleStrength`: `0.063` → `0.068`. Scales tangent-space slopes. Four
  broad travelling components bend four finer ones. Crosswind and local
  strength variation break up parallel highlights. `fwidth` fades unresolved
  fine detail, not the whole surface. No vertex displacement.
- `RippleSpeed`: `0.7` unchanged. Multiplies material time for both surface
  and underwater variation. Zero fixes the phase; it does not pause at the
  current frame. `RippleStrength = 0` flattens normals only.
- `ShallowLight`: new, `0.16`. A warped three-wave pattern modulates
  `ColorScaleBehindWater` on the transmitted scene. Set to zero for a neutral
  multiplier. It fades visually as bottom visibility falls, not via an explicit
  depth mask. It is not projected caustics or a physical lighting simulation.
- `Specular = 0.26`, `Roughness = 0.09`, `PhaseG = 0` unchanged. Lumen's
  mirror water reflections make normal variation important for highlight shape.

## Geometry and lighting

`coast.scene()` returns `Mesh` buffers and placements in metres. `bake()`
converts to centimetres, reverses winding, builds a `DynamicMesh`, recomputes
normals/tangents and saves static meshes without collision. `M_Coast` reads
linear vertex colours, two-sided, roughness `0.83`. Seeds 4 (blades) and 29
(layout) preserve the original clusters. New shingle is sampled last.

- `height()` fades the winding coastline offshore over X = −17 to +1 m to
  reduce steep shadowed folds on the drop. `samples()` uses 20 cm spacing
  on X = −8…18 and Y = −10…20 m, 1 m elsewhere on each axis. The 100 m
  shelf has 45,305 vertices and 89,760 triangles, up from 40,401 and 80,000.
- `shelf()` bakes damp sand from −24 to +23 cm relative to sea level and
  broken pale patches centred 5 cm below it. No foam mesh or simulation.
  `contact_shade()` takes the strongest nearby plant/rock footprint, not a
  sum that blackens clusters. This is static colour, not a dynamic shadow:
  moving props or sea level requires regenerating the shelf.
- `rock()` shades bases darker; `grass()` spreads blades, buries roots and
  brightens tips. Four groups of seven small stones reuse `SM_Rock`. Total:
  214 placed generated meshes plus the plane. Individual actors, no instancing.
- `lighting()` changes sun yaw/pitch from −112°/−48° to −109°/−50° and
  source angle from 1° to 2.2° for softer shadows and shifted sparkles.
  Sun intensity 8, sky fill 3.2, exposure min/max 0.55, bias 0 and motion
  blur 0 are unchanged.

## Verification and limits

Use the [operational README](../MyProject/Tools/WaterLab/README.md) to build
and run [capture_lab.py](../MyProject/Tools/WaterLab/capture_lab.py).
Capture v0.2 and `-WaterLabBaseline` separately with `-WaterLabMotion`.
The script resolves `CameraActor` labels, waits for loading and 60 frames,
then requests 1600 × 900 PNGs with a two-second delay per shot. Check fresh
files and editor logs; a logged callback error may not change the process
exit code. The two extra frames are motion spot checks, not phase-locked tests.

Unchanged camera positions in metres, pitch/yaw and horizontal FOV:

- `Gameplay`: `(0, −21, 25)`, −46°/90°, 60°. Check boat contrast and glints.
- `Overhead`: `(0, 4, 43)`, −90°/90°, 68°. Check shore and depth markers.
- `Low`: `(−6, −13, 6.3)`, −23.2°/65°, 54°. Check pier reflections and banding.

The generator's vertex attributes, indices, grid bounds and repeatability
passed local checks. The five rock pivots match the analytic shelf within
1 mm at 0.5, 2, 4, 8 and 13 m. These are not top-of-rock depths. Grass
partners are offset one metre in Y and sample their own terrain height.

**v0.2 verification, 2026-12-23:** the UE 5.9 commandlet generated ten
packages with zero errors/warnings. A fresh editor loaded the map; all three
views and both later samples rendered for both versions. Git comparison
against `8127033` found no baseline package, `.uproject` or config changes.
The Low view showed less parallel striping; the overhead view still reveals
some repeating underwater light shapes. Ripple bands remain at grazing angles.

As a sparkle check, in the Gameplay crop `(470,505)` to `(920,850)` (pixel
coordinates, right/bottom exclusive), 0.60% of v0.1 pixels and 1.03% of
v0.2 pixels exceeded 240/255 grayscale, averaged over the two samples.
This is a local observation, not a speed metric or acceptance threshold.
It includes changes in sun position, bottom shading and unsynchronized phase.

The boat is a movable scale proxy. No sailing, buoyancy, wakes, tide,
infinite horizon or underwater camera system. No packaged build, sustained
frame-rate, alternate hardware or continuous-motion quality test is established.

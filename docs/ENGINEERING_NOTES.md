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
- **Approved v0.2:** `MyProject/Content/WaterLab_v02/L_WaterLab_v02.umap`
  and generation source at `423f898`. Do not regenerate over either baseline.
- **Working v0.3 Stage A:** `MyProject/Content/WaterLab_v03/L_WaterLab_v03.umap`.
  All versions have their own `M_Water`, `MI_Lagoon`, `M_Coast`, `SM_Shelf`,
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
  never clear the baseline. No lab replaces the project startup map.

## Engine and material contract

Tested on UE 5.9.0, Windows DX12/SM6, Substrate, Lumen and ray tracing enabled
in `MyProject/Config/DefaultEngine.ini`. Generation uses the engine's
**PythonScriptPlugin, GeometryScripting and EditorScriptingUtilities** plus
`-AllowCommandletRendering`; `-nullrhi` cannot compile these materials.
The saved scene does not run the generator. No external art, third-party
Python packages, Water Body plugin or engine patches are required.
v0.3 adds the project-local C++ plugin `MyProject/Plugins/WaterLabWaves`.
It is enabled by default; build the Editor target before opening on a fresh
checkout. Use VS 2022 C++ tools, Windows SDK and .NET Framework SDK. The
test host used MSVC 14.44, Windows SDK 10.0.26100.0 and a locally staged
Microsoft .NET Framework 4.6.2 SDK via `UE_SDKS_ROOT` (ignored
`MyProject/Saved/LabSDK`). This is a build prerequisite, not a game dependency.

`build_lab.py::water_graph()` connects `MaterialExpressionSubstrateSingleLayerWaterBSDF`
to Front Material. Keep the parallel `MaterialExpressionSingleLayerWaterMaterialOutput`:
UE 5.9's `RayTracingMaterialHitShaders.usf` still calls the legacy getters.
Removing it previously caused SM6 compilation errors. Scattering is albedo ×
extinction, absorption is extinction minus scattering. Phase and the transmitted
light multiplier are shared between both paths. Check legacy pin order and
recompile on engine upgrades.

v0.1–v0.2 used `/Engine/BasicShapes/Plane` at Z = 0. The replacement v0.3 grids
still use `MI_Lagoon`, a `MaterialInstanceConstant` inheriting `M_Water`.
One UV tile spans 100 m; both detail expressions multiply UV by 100. Rescaling without
adjusting this changes the apparent wavelength. The renderer uses actual
scene depth and exponential RGB attenuation, not a painted depth ramp.

### Visual controls retained from v0.2 (v0.1 values where changed)

- `WaterExtinction` (1/cm): `(0.0062, 0.0026, 0.0018)` → `(0.0058, 0.00235, 0.0018)`.
  Red and green attenuate more slowly to preserve colour in shallow objects.
- `WaterAlbedo`: `(0.035, 0.37, 0.78)` → `(0.045, 0.405, 0.78)`. Controls
  the fraction scattered, not a surface paint colour.
- `RippleStrength`: `0.063` → `0.068`. Scales tangent-space slopes. Four
  broad travelling components bend four finer ones. Crosswind and local
  strength variation break up parallel highlights. `fwidth` fades unresolved
  fine detail, not the whole surface. These visual waves never displace vertices.
- `RippleSpeed`: `0.7` unchanged. Multiplies material time for both surface
  and underwater variation. Zero fixes the phase; it does not pause at the
  current frame. `RippleStrength = 0` removes only the visual ripple slopes;
  the four physical wave slopes remain.
- `ShallowLight`: new, `0.16`. A warped three-wave pattern modulates
  `ColorScaleBehindWater` on the transmitted scene. Set to zero for a neutral
  multiplier. It fades visually as bottom visibility falls, not via an explicit
  depth mask. It is not projected caustics or a physical lighting simulation.
- `Specular = 0.26`, `Roughness = 0.09`, `PhaseG = 0` unchanged. Lumen's
  mirror water reflections make normal variation important for highlight shape.

## v0.3 Stage A: displaced surface

`MyProject/Plugins/WaterLabWaves/Source/WaterLabWaves/` owns the runtime implementation.
It uses Core, CoreUObject and Engine, plus RHI and RenderCore for diagnostics.
`ALabWaveSurface` (`Public/LabWaveSurface.h`, `Private/LabWaveSurface.cpp`)
owns one movable `UStaticMeshComponent` and an editable, Blueprint-copyable
`FLabWaveProfile`. A future preset can supply that struct; there is no weather
system. The four default slots below list **amplitude cm, wavelength m, period
s, direction degrees, initial phase degrees**:

- `Swell`: 11, 18, 3.4, 12, 0
- `Secondary`: 6, 11, 2.65, −32, 73
- `CrossWave`: 3.5, 6.5, 2.04, 68, 157
- `Chop`: 1.8, 3.8, 1.56, −58, 241

`Tick` advances `SimulationSeconds` once in `TG_PrePhysics`. `Publish()` packs
each vector as `(kx, ky, A, phase)` with `k = 2π/(100 × wavelength)` times
`(cos direction, sin direction)` from local +X toward +Y, `ω = 2π/period`,
`phase = (initial radians − ωt) mod 2π`. Minimum period 0.2 s and wavelength
1 m. `AmplitudeScale` scales nonnegative amplitudes together. Sum capped at
55 cm (default 22.3 cm). `bFreeze` holds simulation time, including detail.

Use an actor-local dynamic instance of `MI_Lagoon` instead of a global
collection: separate surfaces cannot overwrite each other's phase or profile.
CPU queries use exactly the float vectors sent to that instance. `SurfaceSeconds`
also drives the unchanged v0.2 ripples and transmitted light. No second GPU clock.
For local XY in cm, `θ = dot(k, XY) + phase`, `height = actorZ + Σ A sin θ`,
`gradient = Σ A cos θ × k`, `vertical speed = −Σ Aω cos θ` (cm per simulation
second). `SampleWaterSurface(worldLocation, sample)` returns world Z, the rotated
unit normal `normalize(−gradient.x, −gradient.y, 1)` and vertical speed. It
rejects locations outside the patch, not land within it. Schedule consumers
after this actor's tick. The contract is a horizontal unit-scale patch.

`coast.water_grid()` generates a 100 m square. `build_lab.bake_grid()` stores
`SM_WaterGrid_25` (401² vertices / 320,000 triangles) and `SM_WaterGrid_50`
(201² / 80,000). Both are loaded, one drawn. `wave_graph()` uses undeformed
local vertex positions, not half-precision UVs, for Z-only World Position
Offset. A vertex interpolator passes slopes to the ripple normal, preserving
small highlights without repeating physical wave evaluation per pixel.
Both meshes extend Z bounds by ±60 cm, material WPO limit 60 cm; ray-tracing
WPO evaluation is enabled on the component. No collision or CPU mesh updates.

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
  214 placed generated meshes plus the water surface. Individual actors, no instancing.
- `lighting()` changes sun yaw/pitch from −112°/−48° to −109°/−50° and
  source angle from 1° to 2.2° for softer shadows and shifted sparkles.
  Sun intensity 8, sky fill 3.2, exposure min/max 0.55, bias 0 and motion
  blur 0 are unchanged.

## Verification and limits

See the [operational README](../MyProject/Tools/WaterLab/README.md) for build
and `run_waves.ps1` commands. The older
[capture_lab.py](../MyProject/Tools/WaterLab/capture_lab.py) is for v0.1/v0.2.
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

### Stage A checks (UE 5.9.0, 2026-12-23)

Win64 Development Editor built successfully; the commandlet generated 12
packages with zero errors/warnings. Git comparison against `423f898` showed
no changes to prior content, startup configuration or `.uproject`.

`Private/LabRun.cpp` is opt-in via `-LabRun` in non-shipping builds. `Check`
uses an isolated square 513 px, 90° downward depth capture 50 m above the
water. Only the real water component is drawn. Pixel-centre rays and linear
GPU depth reconstruct world XYZ. Compare GPU Z to `SampleWaterSurface` at
that XY; never use collision or a second mesh formula as the reference.
An initial cold launch produced no water pixels. All modes now wait for a
complete depth grid (120 s timeout). The wrapper checks the explicit PASS
marker because the editor can return zero even on failed validation.

Both grids passed 3,969 points at each of 0, 0.83, 1.97, 3.61, 8.24 and
15.32 s, or 23,814 points each. Peak absolute errors: **0.0676 cm (25)**,
**0.2628 cm (50)**, below 2 cm. Runtime Z extents were ±60 cm. This measures
frozen-phase spatial agreement, not end-to-end latency or every custom
profile. Short steep waves can exceed this tolerance. Recheck after edits.
Enable `Show Probes` for cyan CPU surface centres and yellow normals.

`Saved/WaterLab_v03/{25,50}/` contains local Gameplay, Low, Overhead and
Probes PNGs (1600 × 900, t = 1.97 s). Both grids kept the bright glints,
visible vegetation and rock silhouettes. Differences were subtle, mainly
highlight shapes and reflections at low angles. No obvious holes, premature
culling or broken reflections in those views; not a full camera sweep.
Grazing reflections still reveal bands. `25/Gameplay.mp4` and `25/Low.mp4`
were verified as 150 frames each (720p, 30 fps, 5 s). These captures advance
the shared clock in fixed steps; they are not real-time benchmarks.

### Grid timing and choice

Windows 11, Ryzen 7 7700X, 31.14 GiB usable RAM, RTX 4080 16 GB (621.47).
UE `-game -RenderOffscreen`, DX12 SM6, Epic quality, Lumen and ray tracing,
Gameplay view, 1920 × 1080, 100% screen percentage, VSync and frame cap off.
Each fresh process used live waves, 300 warm-up and 900 measured frames,
no recording. Whole-frame wall interval (`FPlatformTime`) and GPU frame time
(`RHIGetGPUFrameCycles`), **mean / median / p95 in ms**, in run order:

- 25 cm: wall 4.713 / 4.687 / 5.199; GPU 4.440 / 4.436 / 4.496.
- 50 cm: wall 4.641 / 4.610 / 5.108; GPU 4.370 / 4.366 / 4.431.
- 50 cm: wall 5.000 / 4.862 / 6.309; GPU 4.469 / 4.415 / 4.702.
- 25 cm: wall 4.705 / 4.686 / 5.209; GPU 4.442 / 4.437 / 4.500.

Keep **25 cm** as the reference: roughly fourfold lower peak height error.
50 cm uses a quarter of the triangles, but its mean GPU advantage across
both runs (~0.02 ms) was smaller than run-to-run variation. These are scene
times, not isolated water costs. Retest on the intended hardware before
choosing a production resolution.

The stationary hull and baked wet sand deliberately do not track waves.
No buoyancy, boat movement, dynamic swash, sailing, wakes, tide, infinite
horizon or underwater camera. No packaged build or alternate GPU validation.

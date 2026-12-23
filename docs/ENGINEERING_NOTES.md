# Little Boat Game — engineering notes

Keep this document current with significant implementation changes. Update the
relevant sections, including verification and remaining limits. The
[research findings](ENVIRONMENT_RESEARCH_FINDINGS.md) describe goals, not a
list of shipped features. See the [water and world roadmap](WATER_AND_WORLD_IMPLEMENTATION_ROADMAP.md)
for proposed work and acceptance criteria.

## WaterLab: ownership and recovery

- **Approved v0.1:** `MyProject/Content/WaterLab/L_WaterLab.umap` and its
  nine sibling assets. Commit `8127033` contains the original packages and
  generator. Use a separate checkout of that revision for the old source.
  `MyProject/Saved/WaterLab/` holds the original local captures, not tracked
  by Git. The reference map, not those PNGs, is the portable baseline.
- **Approved v0.2:** `MyProject/Content/WaterLab_v02/L_WaterLab_v02.umap`
  and generation source at `423f898`. Do not regenerate over either baseline.
- **Reference v0.3 Stage A:** `MyProject/Content/WaterLab_v03/L_WaterLab_v03.umap`
  and original `WaterLabWaves` plugin at `8b23237`.
- **Reference v0.3.1:** `MyProject/Content/WaterLab_v031/L_WaterLab_v031.umap`
  and original lagoon plugin at `fc1d733`.
- **Reference v0.3.2:** `MyProject/Content/WaterLab_v032/L_WaterLab_v032.umap`
  at `2f4495e`, the last fixed-boat map.
- **Reference v0.4:** `MyProject/Content/WaterLab_v04/L_WaterLab_v04.umap`
  at `00cc366`, the last baked-shore boat map.
- **Working v0.5:** `MyProject/Content/WaterLab_v05/L_WaterLab_v05.umap`.
  All versions have their own `M_Water`, `MI_Lagoon`, `M_Coast`, `SM_Shelf`,
  `SM_Rock`, `SM_Grass`, `SM_Pine`, `SM_Pier` and `SM_Boat`. v0.5 also owns
  `M_Shore`, `MI_Shore`, `M_ShoreRock` and `MI_ShoreRock`. The duplication
  prevents a material or mesh edit from silently changing both sides of a
  comparison. Check the package path, not just the asset name.
- **Source of truth:** [coast.py](../MyProject/Tools/WaterLab/coast.py) for
  geometry and placement, [build_lab.py](../MyProject/Tools/WaterLab/build_lab.py)
  for v0.3, shared factories and lighting, and
  [build_lagoon.py](../MyProject/Tools/WaterLab/build_lagoon.py) for the v0.3.1
  graph, bounds, actor and cameras. [build_blue.py](../MyProject/Tools/WaterLab/build_blue.py)
  owns the v0.3.2 profile, graph and level. [build_float.py](../MyProject/Tools/WaterLab/build_float.py)
  calls that generator with new root and map paths in a dedicated process,
  then replaces the new `Boat proxy` and saves again. Require the final
  `Floating boat built:` message, not just the intermediate blue lagoon save.
  [build_shore.py](../MyProject/Tools/WaterLab/build_shore.py) owns the v0.5
  shoreline materials, living shelf, `ALivingShore` actor and Shore camera.
  These generators live under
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
v0.3 adds `MyProject/Plugins/WaterLabWaves`. v0.3.1 adds `WaterLabLagoon`,
which imports `FLabWaveProfile`, `FLabWave` and `FLabSurfaceSample` from
that plugin but does not load any reference map or use its water actor.
Both are enabled by default; build the Editor target before opening on a fresh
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
  v0.3.1 replaces the ripple function, not these optical defaults (see below).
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

## v0.3.1: selectable lagoon shapes

`MyProject/Plugins/WaterLabLagoon/Source/WaterLabLagoon/` contains
`Public/LagoonSurface.h` and `Private/LagoonSurface.cpp`. `ALagoonSurface`
owns the MID, clock and query implementation. No second actor drives this
patch. `ELagoonShape` changes shape without resetting time or changing the
profile. `bUseOriginalProfile` selects the original v0.3 defaults; use it
with Sinusoidal for the old geometry. The new defaults (cm, m, s, °, °)
are `Swell` (16, 14, 3, 12, 0), `Secondary` (9, 9, 2.4, −32, 73),
`CrossWave` (5, 5.6, 1.9, 68, 157), `Chop` (2.5, 3.7, 1.54, −58, 241).
The shorter, higher waves make the crest visible without a breaking lip.

`Publish()` uses the Stage A phase, coordinates and four packed vectors.
`WaveShape.rg` carries the **effective** horizontal ratio Q and harmonic h.
At rest point `u`, for each unit direction `d`, let `s = sin θ(u)` and
`c = cos θ(u)`. In local cm:

- `X = u + Σ Q A d c`, `Z = Σ A [s + h (2s² − 1)]`.
- Sinusoidal: Q = h = 0. Sharpened: Q = 0, `CrestHarmonic` h = 0.18
  (0–0.24); a second harmonic narrows peaks and broadens troughs.
  Gerstner (default): h = 0, `HorizontalRatio` Q = 1.65 before limits.
  Horizontal compression does not itself create an asymmetric breaking face.
- With `k` the wave vector and `B = Q A d`, `J = I − Σ s B kᵀ`.
  `g = J⁻ᵀ Σ k A c (1 + 4 h s)`. This is the slope in displaced XY;
  both CPU and vertex shader use it for `normalize(−g.x, −g.y, 1)`.
  `SampleWaterSurface()` solves `X(u) = target` by Newton iteration from
  target, up to six evaluations, residual ≤0.0001 cm. Reject failed solves
  and rest points outside the grid. Fixed-XY speed is
  `−Σ ω A c (1 + 4 h s) − g·Σ ω B s`, not the vertical particle speed.
- `AmplitudeScale` and `EffectiveRatio` enforce `Σ A(1+h) ≤ 55 cm`,
  `Q Σ A ≤ 55 cm` and `Σ Q A |k| ≤ 0.4`. The latter keeps J invertible.
  Horizontal and vertical Gerstner offsets are in quadrature, so the
  conservative vector bound is `Σ A max(1,Q)`. Both grids have 60 cm padding
  on **all axes** and a 60 cm material WPO limit. No dynamic collision.

`build_lagoon.py::water_graph()` composes `PHASE` into `DISPLACEMENT` and
`GRADIENT` at vertices. Interpolate slope and displaced XY in metres
(+50 m offset) so the same detail field crosses each shape. `RIPPLES`
uses two complementary groups of four bent travelling components and four
fine components, with independent phase bends, varying weights and per-wave
`fwidth` filtering. Keep `RippleStrength = 0.068`, `RippleSpeed = 0.7`,
`Roughness = 0.09`, `Specular = 0.26` and the v0.3 transmission settings.
Do not use the pixel ripple normal as a physical query.

## v0.3.2: blue lagoon

**Geometry first.** `build_blue.py::build()` serializes `PROFILE` on the new
`ALagoonSurface` only. The existing solver, three shapes, `SampleWaterSurface`,
packed vectors, grids, lighting and camera transforms are unchanged. Default
Gerstner Q = 1.30, scale = 1. Shorter wavelengths and two more closely aligned
primary directions steepen faces without a large increase in height. Different
periods and two oblique components produce intermittent reinforcement.
Values in cm, m, s, degrees, degrees:

- Swell (19, 10.8, 2.75, 14, 0); Secondary (10.5, 7.4, 2.23, −18, 73).
- CrossWave (5.5, 5.4, 1.86, 64, 157); Chop (2.5, 3.6, 1.51, −54, 241).

Sum of amplitudes 37.5 cm vs 32.5; maximum summed horizontal excursion
48.75 cm. `Σ Q A |k| ≈ 0.3995` is close to the no-fold budget. Raising Q
alone will mostly hit the clamp. Do not override the packed vectors via MI.

**Material.** `build_blue.py::water_graph()` uses v0.3.1's `DISPLACEMENT`,
`GRADIENT`, `TRANSMISSION` and travelling ripple packets. `ripple_code()`
replaces only the final normal blend, checking its source boundary. Recheck
after editing the reference shader. `WaterLab_v032/MI_Lagoon` exposes:

- `BaseWaterColour` linear (.031, .30, .75), `WaterExtinction` per cm
  (.006, .0026, .00175), `ShallowLight` .14. `FaceTone` .19 varies scattering
  by signed height and the physical slope along local (.88, .47).
- `RippleStrength` .055 scales both ripple bands; `FineRippleStrength` .62
  multiplies just the fine band. With `v = abs(cameraVectorWS.z)`, broad
  and fine multipliers rise from .28 and .11 to 1 over `smoothstep(.08,.80,v)`.
  Never scale down the physical slope. `RippleSpeed` .7 is unchanged.
- `Specular` .19 times a .64–1 grazing-to-overhead multiplier. `Roughness`
  remains .09 on clear water. Reflection brightness never drives foam.

**Crest vs foam.** `ACTIVITY` interpolates physical elevation Z (cm),
`C = Σ A |k| sin θ` and compression `D = 1 − det J` from the same phases.
`MASKS` computes `E = saturate(.65 C/.29 + .35 D/.36)` and
`lift = smoothstep(3,25,Z)`. The blue crest weight is
`lift × smoothstep(.08,.82,E)`. `CrestHighlight` .27 scales its blue-green
scattering contribution, not emission or white specular.

The separate foam gate is `lift × smoothstep(T,T+.13,E)` with
`CrestFoamThreshold` T = .78. A travelling fleck pattern breaks up only
that gate. `CrestFoamIntensity` defaults to **0**. When enabled it drives
Substrate `TopMaterialOpacity` for a pale layer, raises local roughness
toward .52 and reduces specular. This instantaneous mask estimates activity,
not a physical breaking threshold. It has no persistence, obstacle distance,
shoreline, wakes or buoyancy. Future contact foam needs a separate spatial
signal; ordinary highlights are not evidence of breaking.

## v0.4: moored boat

The level uses the v0.3.2 water profile, graph, geometry, lighting and
cameras without changes. Classes live in the existing `WaterLabLagoon`
module. `Public/FloatingBoat.h` and `Private/FloatingBoat.cpp` assemble
`AFloatingBoat`: a movable `Waterline` root, a non-colliding `BoatVisual`
child using this map's `SM_Boat` and a `UMooredBuoyancyComponent`. The
actor's own tick is only for diagnostics. The boat starts at XY (0,0),
yaw 150°, scale 1. The hull outline in `coast.boat()` spans X −2…2.45 m,
maximum beam 1.74 m. The origin represents the design waterline.

[MooredBuoyancyComponent.h](../MyProject/Plugins/WaterLabLagoon/Source/WaterLabLagoon/Public/MooredBuoyancyComponent.h)
exposes `FHullStation`, `FFloatResponse` and the Blueprint-spawnable
component. [MooredBuoyancyComponent.cpp](../MyProject/Plugins/WaterLabLagoon/Source/WaterLabLagoon/Private/MooredBuoyancyComponent.cpp)
does not inspect hull art, shader parameters or a particular level.
`BeginPlay` registers the assigned `Water` actor as a tick prerequisite.
`TickComponent` runs in `TG_PostPhysics` after the `TG_PrePhysics` publication.
No editor-only viewport motion, independent oscillators or mesh traces.

1. `FitWaterplane` projects local XY stations through owner scale and yaw
   only. Ignoring the previous tilt avoids pose feedback. X forward, Y
   starboard. Defaults `(x cm, ±y cm, weight per point)`:
   `(155, ±18, .50)`, `(75, ±58, .90)`, `(−48, ±68, 1)`, `(−145, ±44, .70)`.
   The narrower ends carry less weight. Nonpositive weights are skipped.
2. Query `ALagoonSurface::SampleWaterSurface` at each world XY. Fit the
   plane minimizing `Σ w (z − c − sx x − sy y)²` with weighted centred
   moments in hull axes. `c = meanZ − sx meanX − sy meanY` is evaluated
   at the pivot, not the station centroid. Missing water, failed queries
   or a degenerate fit set `bValidContact=false`, stop velocity and hold
   the last transform. At least three non-collinear supports are necessary.
3. Targets: `c + WaterlineOffsetCm` (default 0), `p = atan(sx)` and
   `r = −atan(sy cos p)` (positive UE roll lowers +Y). Convert to degrees,
   apply `PitchGain=.96`, `RollGain=.8` and limit each **target** to
   `±MaxTiltDegrees` (12°). `TargetHeightCm` and `TargetRotation` are not
   the lagged pose. Check `bValidContact` before reading them.
4. Each axis follows `x″ = ω²(target − x) − 2ζω x′`, `ω = 2π f`.
   Defaults `(FrequencyHz, DampingRatio)`: Heave `(1.55,.86)`, Pitch
   `(1.2,.92)`, Roll `(1.05,.93)`. Frequency controls responsiveness;
   more damping suppresses overshoot. Runtime limits: 0.1–4 Hz, ζ 0.2–1.5.
   Velocity is integrated before position. Interpolate targets over
   approximately 1/120 s or smaller steps, at most 12 per tick, using
   **wave clock differences**, capped at 0.1 s. First valid contact
   initializes directly, freeze holds pose, rewind clears velocity.
   A large seek is not a replay of the intervening history.
5. Set owner Z, pitch and roll while preserving current XY and yaw. This
   kinematic approximation deliberately has a single pose writer. Do not
   enable rigid-body simulation on that root. No physical mooring line,
   collision, grounding, displaced-volume model, wind, propulsion or wake.
   A valid fit is not proof of keel clearance or a dry deck.

## v0.5: living shoreline

The level keeps the v0.4 water profile, water graph, lighting, boat and
comparison cameras. `build_shore.py` writes a new `/Game/WaterLab_v05`
package set, calls `coast.scene(living=True)` and adds `M_Shore` /
`MI_Shore` on the sand shelf plus `M_ShoreRock` / `MI_ShoreRock` on rocks.
Grass, pines and the pier still use `M_Coast`. The generator does not load
or resave v0.4. Package independence still does not isolate later edits to
shared C++.

`ALagoonSurface::Publish()` now packs the four waves and then calls
`ApplyPublishedParameters()`. That helper copies `Swell`/`Secondary`/
`CrossWave`/`Chop` as `(kx, ky, A, wrappedPhase)`, `WaveShape.rg` as
effective Q and harmonic, `WaveOmega` as the four angular frequencies in
rad/s, `WaterOrigin` as actor XYZ plus yaw degrees, and `SurfaceSeconds`.
The water MID still consumes the same packed waves. Shore materials need
omega and origin so they can rewind phase and transform world XY without a
second clock.

[LivingShore.h](../MyProject/Plugins/WaterLabLagoon/Source/WaterLabLagoon/Public/LivingShore.h)
and [LivingShore.cpp](../MyProject/Plugins/WaterLabLagoon/Source/WaterLabLagoon/Private/LivingShore.cpp)
add `ALivingShore` (`Shore | Living shoreline`). It ticks in
`TG_PostPhysics` after the lagoon publication, including editor viewports.
`BeginPlay` registers the assigned `Water` actor as a tick prerequisite.
`BindMaterials()` finds static meshes whose slot 0 is `MI_Shore` or
`MI_ShoreRock` (or a MID of those parents) and creates per-component
dynamic instances. Each tick copies the published lagoon parameters onto
those MIDs. The actor does not own time, sample a private wave field or
write a wetness render target. `bShowWaterline` draws a cyan debug
polyline from CPU samples against a duplicated analytic shelf; that debug
path is not the material.

The shoreline Custom node in `build_shore.py` evaluates the same inverse
Gerstner mapping as `SampleWaterSurface`. World XY is transformed into
lagoon local space with `WaterOrigin`. For each history age the shader
iterates `u ← u − J⁻¹(X(u) − target)` up to six times, residual 1e-8 cm²,
then reconstructs height and fixed-XY vertical speed. Local depth is
`WaterOrigin.z + height − worldZ`, in centimetres. Pixels more than
`ShoreBandCm` (default 100 cm) above or below the water origin skip the
wave solve and return a dry or fully wet constant. That early-out keeps
the four inverse solves on the coastal band.

History ages default to 0, `HistoryAge1=0.5`, `HistoryAge2=1.5` and
`HistoryAge3=3.0` seconds. Rewinding uses `phase + ω × age` on the
already published wrapped phase. Wetness is
`max(cover(depth_now), cover(depth_age) × exp(−age / HistoryTau))` with
`cover = smoothstep(−2.5, 2.0, depth)` and `HistoryTau=2.4` s. A point
that was underwater 3 s ago retains `exp(−3/2.4) ≈ 0.29` of that past
cover. This is recent wave-history sampling, not a persistent buffer.
The 6 s films showed wet sand remaining after retreat, so a render-target
history was not added.

Foam uses current depth, vertical speed and a spatial breakup, not water
brightness. `Advancing = saturate(speed / 18 cm/s)`. A lip sits on the
exposed waterline (`smoothstep(−2.2, 0.3, depth)` fading by 5.2 cm). A
shallow wash occupies `FoamMinCm=3` to `FoamMaxCm=8`, with 1–2.5 cm
feathers. `Edge = max(lip, band)` is multiplied by a two-scale sine
breakup, `lerp(0.28, 1, Advancing)` and `FoamIntensity=0.58`. Sand lerps
from vertex colour toward `Dry × WetTint` `(0.46, 0.42, 0.36)` and then
toward `FoamColour` `(0.88, 0.91, 0.89)`. Rock uses a cooler wet tint
`(0.42, 0.46, 0.48)` and 0.72× foam. Roughness falls from `DryRoughness
0.83` to `WetRoughness 0.42` on sand and `0.38` on rock. Crest foam on
`M_Water` remains off. Ordinary sun glints are not treated as foam.

`coast.shelf(..., living=True)` keeps the dry sand/meadow vertex colours
and contact shade, and omits the v0.2–v0.4 baked damp band and pale
patches. The default `living=False` path is unchanged for earlier
generators. v0.5 adds a Shore camera at `(−1.8, −10.6, 2.9)` m, pitch
−17°, yaw 46°, FOV 46°. Gameplay, Overhead, Low and Crest stay at the
v0.4 poses.

Python remains an authoring tool. Runtime shoreline response is the
material plus `ALivingShore` publication. The generator refuses a
populated `WaterLab_v05` destination and does not overwrite authored
runtime assets in earlier folders.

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
  v0.5 passes `living=True` so the new shelf keeps dry vertex colours and
  lets `M_Shore` wet the sand from the shared wave field.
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
- v0.3.1 adds `Crest`: `(−11, −9, 1.28)`, −9°/38°, 48°. Compare the moving
  waterline against the hull (fixed through v0.3.2). The original three views are unchanged.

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

### Offshore diamond pattern — verified on `8b23237`

The repeated diagonal highlights come primarily from the **visual ripple
normals**, made conspicuous by water reflections. They are not evidence of
cracks in the displaced grid. This finding concerns the offshore Gameplay
pattern, not the pale `ShallowLight` loops visible on sand.

- `coast.water_grid()` shares vertices, uses continuous UVs in the source
  and splits every cell along the same diagonal. Wireframe confirms the
  regular grid. Doubling spacing did not double the visible pattern spacing.
  Similar diagonals were already visible on the v0.2 plane.
- Ran `-LabRun=Check` with isolated `-UserDir` paths, 1600 × 900, t = 1.97 s.
  Local diagnostics: `MyProject/Saved/StitchTests/<case>/Saved/WaterLab_v03/25/`.
  Compared Gameplay pixels `[1100:1570, 20:300]` (X, Y, end exclusive).
  Subtract mean grayscale, apply a 2D Hann window, retain spatial periods
  14–34 px by FFT, then compare filtered images. This band covers the
  observed repeats; it is not a general water quality metric.
- Against the 25 cm reference, correlation was 0.9988 on 50 cm, 0.9996
  with `r.AntiAliasingMethod 0` and 0.9998 with sky/captures only
  (`r.Water.SingleLayer.Reflection 2`). The pattern survived `AmplitudeScale = 0`
  with all six depth checks flat. Window-normalized RMS contrast in grayscale
  levels was 2.905 normally, 2.970 flat, 0.188 with only `RippleStrength = 0`
  on the transient MID and 0.211 with water reflections disabled (mode 0).
  Disabling ripples left the t = 1.97 s peak height error at 0.0676 cm.
- `WorldNormal` with ripples off: normal X/Y correlated 0.9955/0.9940
  with the analytical model over 8,400 Overhead pixels (X 1200–1499,
  Y 100–799, step 5). Reconstruct rays using the camera above, iterate
  Z against the wave equation, approximate the display decode as
  `2 × (RGB/255)^2.2 − 1`. With ripples on, the eight terms in `water_graph()`
  predicted the residual XY slopes with correlations 0.9905/0.9830
  (X 1100–1549, Y 60–839, step 2). This checks orientation and pattern,
  not float-buffer precision. Interpolated analytical normals are smooth
  by design, not the exact face normals of the rasterized triangles.

**Interpretation:** the four broad and four fine ripple directions share
warped coordinates, so intersecting wave trains can stay coherent over a
large area. Their nominal wavelengths are 0.92–2.20 m and 0.25–0.56 m
before warping. The fixed-phase tests do not isolate a single offending
pair or exclude shimmer in motion. Disabling reflections or reducing
ripple strength removes desired sparkles and is not a proposed fix.

### v0.3.1 verification (UE 5.9.0, 2026-12-23)

Win64 Development Editor compiled. The fresh generator produced 12 packages.
An in-place iteration temporarily removed the legacy output and emitted
shader warnings while rebuilding the graph. The finished material loaded
and passed both standalone checks. The retained builder only targets an
empty folder. Git comparison to `8b23237` found no earlier package, plugin,
generator, project or startup configuration changes.

`Private/LagoonRun.cpp` is opt-in, non-shipping (`-LagoonRun`).
`run_lagoon.ps1 -Mode Check` repeats the Stage A six-phase depth test
per mode and grid, 142,884 default samples. Peak absolute errors in cm,
**25 / 50 cm**: Sinusoidal **0.1310 / 0.5014**, Sharpened **0.2183 /
0.8604**, Gerstner **0.1310 / 0.5112**. At t = 1.97 s the original
fallback gave **0.0676 / 0.2628**; requesting scale 4 and Q 3 clamped
to Q 1 and gave **0.2144 / 0.8686**. Both runtime extents were
`(5060,5060,60)` cm. All below 2 cm; no guarantee for arbitrary profiles.

Central differences at nine points including X ±49.4 m checked fixed-XY
normals and speed, plus a rejection outside the patch. `inspect_lagoon.py`
uses desktop NumPy/Pillow, independent rest-point iteration and tangent
cross products. Across the six ripple-free WorldNormal views, the worst
95th-percentile angular difference was 0.574° (display approximation).
The 3,969-point depth comparison loop, excluding readback but including
unprojection and statistics, took ~1.0–1.4 ms for Gerstner versus
~0.35–0.48 ms for the vertical modes. It does not run in regular play.

For a ripple-only comparison, run Check with `set LagoonSurface
bUseOriginalProfile 1` appended to `-ExecCmds` and a separate `-UserDir`.
Compare Sinusoidal Gameplay to v0.3 at 1.97 s, 25 cm. In the offshore band
above, the ten strongest FFT bins held 11.69% of band power before and
5.66% after; RMS contrast 2.905 → 2.503. The bright-pixel fraction in
the earlier sparkle crop was 2.140% → 2.143%. With the **new** Gerstner
profile those values are 7.72%, 4.254 and 1.921%. The revised field
concentrates less power in a few frequencies; this single-phase comparison
does not prove that all diagonal repetition or temporal shimmer is gone.

`Film` produced synchronized Low and Crest clips for each mode (150 PNG
frames per view, 720p, 30 fps, five seconds) and two labelled comparisons.
Local artifacts live under `MyProject/Saved/WaterLab_v031/`. Grazing
reflections can still shimmer, and the hull and wet sand remain fixed.
No breaking, foam, buoyancy or swash. No packaged-build or alternate-hardware test.

**Timing:** same RTX 4080 / Ryzen 7 7700X and 1080p DX12 Gameplay settings
as Stage A, 300 warm-up + 900 measured frames per mode. Two passes per
grid, reversing grid order. Mean whole-frame GPU ms, first / second:

- 25 cm: Sinusoidal 7.915 / 8.856, Sharpened 7.383 / 9.411, Gerstner 8.191 / 8.211.
- 50 cm: Sinusoidal 7.609 / 9.402, Sharpened 7.621 / 9.693, Gerstner 10.303 / 9.531.

The v0.3 control rerun was 9.789 ms versus 4.441 ms historically. The
25 cm Gerstner GPU p95 was 17.042 / 15.103 ms. High variability prevents
a reliable cost ranking; all modes share a shader. Keep the 25 cm grid
for accuracy, not a claimed speed advantage.

### v0.3.2 verification (UE 5.9.0, 2026-12-23)

Fresh generation produced 12 packages, zero errors/warnings. `run_blue.ps1`
redirects `-UserDir` because `FLagoonRun` hardcodes the old output folder.
Both 25 and 50 cm runs passed the six-phase depth and derivative checks.
Peak absolute errors (25 / 50 cm), 23,814 points per grid per shape:
Sinusoidal 0.2005 / 0.8059 cm, Sharpened 0.3258 / 1.3217 cm, Gerstner
0.2006 / 0.8102 cm. The capped Gerstner stress case passed at 0.2824 /
1.1150 cm. These are held phases, not live latency or performance measurements.

`inspect_blue.py` compares 1600 × 900 Gerstner captures at t = 1.97 s,
25 cm, Windows DX12. v0.3.1 → v0.3.2:

- Offshore ripple-free WorldNormal tilt p98: 8.58° → 11.49° (8,400 pixels,
  approximate display decode). The change is present without detail normals.
- RMS grayscale residual after subtracting a 4 px Gaussian blur: Low
  20.67 → 10.20 and Crest 18.13 → 9.50 in fixed water crops. Overhead
  offshore mean RGB (0,102,140) → (0,87,138). Shallow rocks and plants
  remained visible. Gameplay bright-pixel fraction 1.921% → 1.733%.
- `Foam` forced intensity 1 in a disposable process. 0.428% of overhead
  pixels brightened by more than 15 grayscale levels. This is a diagnostic
  image difference, not a physical foam coverage measurement.
- `Film` and `inspect_blue.py --movies` produced matched Low and Crest
  movies (5 s, 150 frames each, 30 fps). A separate check across all raw
  720p frames used the same proportional crops and a 3.2 px blur. Mean
  per-frame detail RMS fell from 13.16 to 6.39 in Low and 13.12 to 4.30
  in Crest. The clips step simulation time; they are not timing tests.

These local comparisons do not prove absence of motion shimmer. Dark
reflected silhouettes and occasional strong glints remain near grazing
angles. The preview can form isolated fleck clusters; leave it off for
normal review. No new runtime dependency, packaged build or GPU cost test.

### v0.4 verification (UE 5.9.0, 2026-12-23)

Win64 Development Editor compiled. Commandlet generation produced 12 packages,
zero errors/warnings. No existing tracked content, plugin source, generation
script, `.uproject` or config changed relative to `2f4495e`. Same Windows
DX12 test host as above. `run_float.ps1` passed all four modes:

- **Depth:** `-LagoonRun=Check`, isolated `-UserDir`, 25 cm. Six held phases
  × 3,969 points per shape. Peak absolute cm: Sinusoidal 0.2005, Sharpened
  0.3258, Gerstner 0.2006; capped stress 0.2824. Below 2 cm. This checks
  water geometry, not spring lag or live presentation latency.
- **Check:** `Private/BoatRun.cpp` samples the actual actor and visual after
  the component in `TG_PostUpdateWork`, re-queries the stations and logs
  CSV. It changes wave inputs, not boat transforms. 4,717 rows across
  seven 10 s runs, each followed by 30 frozen ticks. Flat stayed level.
  At 60 Hz the default spanned −27.53…22.94 cm Z. Sheltered (0.4× amplitude,
  +35°, 0.5× frequency) spanned −11.36…11.22 cm. Beam (+90°) reached
  6.96° roll. Fast (1.3×, −50°, 1.5× frequency) reached 10.41° pitch.
  Frequency tests divide wave periods by the requested rate, not global
  time dilation. Comparing default 30 vs 120 Hz at matched times from 3–10 s
  gave peak deltas 0.01216 cm / 0.00377° / 0.00380° (Z/pitch/roll);
  60 vs 120 gave 0.00243 cm / 0.00076° / 0.00076°.
- **Live:** unmodified game clock, 1,368 rows over 10.001 s. Z
  −27.559…22.980 cm, pitch −7.491…7.394°, roll −5.390…5.409°.
  After 3 s peak per-frame changes were 1.005 cm / 0.202° / 0.137°
  or less. No recorded XY/yaw drift, detached visual or failed contact.
- **Film:** 3 s pre-roll per camera. Matched Crest, Low and Gameplay movies
  (180 frames each, 1280 × 720, 30 fps); four stills including Overhead
  at t=5 s. Crest frames 014 and 051 show the hull low and high against
  the pier. The close camera crops the sail; use Gameplay for the full rig.

[verify_float.py](../MyProject/Tools/WaterLab/verify_float.py) independently
fits logged heights with NumPy least squares (targets within 0.001 cm or
degrees). It checks transform bounds, speed, frozen frames, tracking versus
a static pose, acceleration from consecutive interval velocities after
settling, cross-rate agreement and matched movie poses. These are regression
limits for this fixture, not a general guarantee against jitter. The fit
uses the same surface API; the separate depth test checks that API against
rendered water. No endurance, multi-boat, severe hitch, collision, packaged
build or isolated buoyancy cost test.

### v0.5 verification (UE 5.9.0, 2026-12-23)

Win64 Development Editor compiled. Commandlet generation produced 16
packages. No existing tracked content, `.uproject` or config changed
relative to `00cc366`. Shared `LagoonSurface` now publishes omega and
origin; `BoatRun` accepts `-BoatRunDir` and still defaults to
`WaterLab_v04`. Same Windows DX12 host as the earlier benches: Ryzen 7
7700X, RTX 4080, Epic quality, Lumen and ray tracing.

`run_shore.ps1` passed Depth, Check, Cases, Film, Boat and Bench.
The open editor held MCP port 8000; the wrapper ignores those two bind
errors. `run_float.ps1` still treats them as failure, so the v0.4 Depth
and Check regressions were run with the same ignore filter.

- **Depth:** `-LagoonRun=Check` on v0.5, isolated `-UserDir`. 25 cm grid.
  Peak absolute cm matched the v0.4 control: Sinusoidal 0.2005, Sharpened
  0.3258, Gerstner 0.2006; original-profile Sinusoidal 0.0676; capped
  Gerstner 0.2824. v0.4 Depth on the shared C++ reproduced the same peaks.
- **Check:** `Private/ShoreRun.cpp` freezes the lagoon clock, steps 1/30 s
  and samples five Y transects from X=4.0 to 18.0 m. `verify_shore.py`
  finds the `waterZ − 100×coast.height` zero crossing. Mean waterline
  travel over 8 s: Flat 0.000 m, Reduced 1.349 m, Lagoon 3.562 m,
  Increased 4.744 m, Rotated 3.810 m, Fast 4.003 m. Amplitude widened the
  swash. Flat water did not move the shoreline.
- **Cases:** Shore and Overhead stills at t=0, 1.5 and 3.0 s for Flat,
  Lagoon, Reduced, Increased, Rotated (+35°) and Fast (1.5× frequency,
  −20°). Mean travel over those 3 s: Flat 0.000, Reduced 1.035, Lagoon
  3.005, Increased 3.577, Rotated 3.083, Fast 2.985 m. Flat stills keep a
  stationary wet contact. Reduced swash stays narrow. Increased water
  covers more of the near rocks. Rotated and Fast change the contact
  shape rather than sliding a uniform strip.
- **Film:** 120 warmup frames, then 180 frames / 6.000 s at 1280×720 and
  30 fps for Overhead, Low, Gameplay and Shore. Captures run from
  t=4.000 s to t=9.967 s so every camera shares the same clock. Mean film
  waterline travel 3.683 m; the four cameras shared the same logged
  crossings. Overhead_000 mean luminance 101.8 after the longer warmup.
  Shore_000 vs Shore_045 shows water leaving then covering the beach,
  with darker wet sand after retreat. Shore beach-crop frame deltas stayed small (mean 2.06, p95
  3.19). v0.4 Overhead still has the baked pale shelf (beach-crop pale
  fraction 0.0325); v0.5 Overhead_060 is 0.0120, from broken foam rather
  than a stationary stripe. Gameplay and Low keep the v0.4 water look,
  boat silhouette and sunlight glints.
- **Boat:** `-BoatRun=Check -BoatRunDir=WaterLab_v05`. `verify_float.py`
  passed. Default 60 Hz Z spanned −27.53…22.94 cm, matching the v0.4
  fixture. v0.4 Check on the shared module reproduced the same extrema
  and 30/60/120 Hz deltas.
- **Bench:** 1920×1080 Gameplay, live waves, 300 warmup + 900 measured
  frames, no recording. Mean / median / p95 ms, run order v0.5, v0.4
  Gerstner, v0.5: v0.5 wall 7.085/6.590/11.021 then 7.724/7.264/11.637;
  GPU 5.509/5.086/7.766 then 5.406/5.090/7.525. Same-session v0.4
  Gerstner wall 6.496/6.077/10.041; GPU 5.292/4.747/8.156. Whole-frame
  GPU median rose by about 0.34 ms. These are scene times, not an
  isolated shore-shader cost. Wall p95 remains noisy.

History sampling was sufficient for the reviewed drying interval, so no
wetness render target was introduced. Remaining limits: coverage older
than 3 s is forgotten; foam is a depth/speed mask, not a fluid solver;
rocks use the same intersection without obstacle-aware foam or
diffraction; the water mesh still occupies the terrain intersection as
before; grass, pines and the pier stay on `M_Coast`; the debug polyline
duplicates `coast.height()`; early-out uses origin Z ± `ShoreBandCm`
rather than a baked shore mask. No packaged build, Insights trace or
second GPU. Stop for review before the next milestone.

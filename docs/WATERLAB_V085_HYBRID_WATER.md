# WaterLab v08.5 — Hybrid Custom Water + Unreal Water

Date: 2026-12-26.

This is an isolated feasibility experiment. It asks whether the
preferred custom Gerstner lagoon can stay the visible water surface
while Unreal Engine 5.9 native Water supplies queries and buoyancy.
It does not replace the existing water system, promote a boat
architecture, or change the reference maps.

Open `/Game/WaterLab_v085HybridWater/L_WaterLab_v085HybridWater`.

The preferred live water reference remains
`/Game/WaterLab_v07Terrain/L_WaterLab_v07Terrain`.
Useful comparisons remain
`/Game/WaterLab_v081SimpleBeach/L_WaterLab_v081SimpleBeach` and
`/Game/WaterLab_v084TerrainBoundary/L_WaterLab_v084TerrainBoundary`.

`L_WaterLab_v07Terrain`, `L_WaterLab_v081SimpleBeach` and
`L_WaterLab_v084TerrainBoundary` were not modified. SHA-256 hashes
after investigation, prototype build, Play and documentation match
the pre-work baselines in
`MyProject/Saved/WaterLab_v085HybridWater/WaterLab_v07Terrain_hashes_before.txt`,
`WaterLab_v081SimpleBeach_hashes_before.txt` and
`WaterLab_v084TerrainBoundary_hashes_before.txt`.

## Pre-work review

Read:

- `docs/ENGINEERING_NOTES.md`
- `docs/WATER_AND_WORLD_IMPLEMENTATION_ROADMAP.md`
- `MyProject/Tools/WaterLab/README.md`
- `docs/WATER_EXPERIMENT_HISTORY.md`
- `docs/WATERLAB_V081_SIMPLE_BEACH.md`
- `docs/WATERLAB_V084_TERRAIN_BOUNDARY.md`

Then inspected the live lagoon, `SampleWaterSurface`, the existing
kinematic boat, and the installed UE 5.9 Water plugin source at
`D:\UnrealEngine\UE_5.9\Engine\Plugins\Experimental\Water`.

### Documentation and code discrepancies

These were recorded before isolation:

- `docs/ENGINEERING_NOTES.md` still lists retired maps and still
  presents `/Game/WaterLab_v08LivingCoast/L_WaterLab_v08LivingCoast`
  as an isolated shoreline refinement. The file body currently ends
  at v08.1. v08.4 is named in the header only.
- `docs/WATER_AND_WORLD_IMPLEMENTATION_ROADMAP.md` still points at
  retired maps, including `/Game/WaterLab_v08Beach/L_WaterLab_v08Beach`
  and the retired swash maps.
- `MyProject/Tools/WaterLab/README.md` still describes v07 sand
  contact scalars and still lists `WaterLab_v08LivingCoast` as a
  current comparison map.
- `docs/NW03_NEARSHORE_ARCHITECTURE_RESEARCH.md` records that the
  Experimental Buoyancy plugin is not enabled in
  `MyProject.uproject`. That remains true of the uproject. Play of
  this experiment still mounted `Engine plugin Buoyancy`. Native
  pontoon buoyancy used here lives in the Water plugin as
  `UBuoyancyComponent`, which is a different system from
  `UBuoyancySubsystem`.
- Live `ALagoonSurface::SampleWaterSurface` still returns a water
  height under land as well as over water. It rejects only points
  outside the 100 m patch.

Implemented on the live custom water, confirmed from code:

- One analytical Gerstner lagoon, four packed waves, Single Layer
  Water, `WaveVariation = 0.55`, horizontal ratio `1.30`.
- Inverse-mapped `SampleWaterSurface` used by the existing
  `AFloatingBoat` / `UMooredBuoyancyComponent` kinematic stations.
- Water plugin enabled. No project C++ boat module. The current
  boat is a plugin actor, not Chaos buoyancy.

Experimental, isolated here:

- Hidden native Water Body as a query and overlap proxy.
- `ULagoonWaterWaves` adapter that feeds the custom surface into
  native queries.
- Native `UBuoyancyComponent` on a crate and a simple boat.

Planned only, not started:

- Production boat handling, shoreline interaction forces, or
  promotion of this hybrid path into the main water architecture.

## Isolation

Created `/Game/WaterLab_v085HybridWater/` with a dedicated map,
copied lagoon materials and meshes, and a new `WaterLabHybrid`
plugin. Shared v07, v08.1 and v08.4 materials and maps were left
unchanged. Global rendering settings were left unchanged.

The generator is `MyProject/Tools/WaterLab/build_hybrid_water.py`.
Play is `MyProject/Tools/WaterLab/run_hybrid_water.ps1`. The
generator refuses a populated `WaterLab_v085HybridWater` folder and
never writes the protected reference folders.

## 1. What Unreal's native Water system can actually provide

Investigated against the UE 5.9 source in this install, then
checked in Play.

Native Water in this project provides:

- Water Body actors and `UWaterBodyComponent` queries.
- `TryQueryWaterInfoClosestToWorldLocation`, including surface
  location, normal, depth and immersion when the matching flags
  are set.
- `UWaterWaves`, an abstract wave object. A C++ subclass can
  override `GetWaveHeightAtPosition`. It is `NotBlueprintable`.
- `UBuoyancyComponent` pontoon buoyancy on a simulating primitive.
  Each pontoon queries the overlapped Water Body, including waves
  by default, then applies `AddForceAtLocation`.
- Water Body overlap notification through
  `AWaterBody::NotifyActorBeginOverlap`, which calls
  `UBuoyancyComponent::EnteredWaterBody`.

Native Water in this configuration does not provide:

- A documented Blueprint registration path for an external custom
  surface that is not a Water Body.
- Async buoyancy against a custom `UWaterWaves` subclass. The
  solver copy in `FSolverSafeWaterBodyData` stores
  `UGerstnerWaterWaves` parameters only.
  `WaterBodyTypeSupportsWaves()` is true only for Lake and Ocean.
- Automatic matching of Unreal Gerstner waves to the custom lagoon
  Gerstner model. The two wave systems are separate.

`AWaterBodyCustom` reports `EWaterBodyType::Transition`.
`UWaterBodyComponent::IsWaveSupported()` is true for Lake, Ocean
and Transition, so game-thread queries on this Custom/Transition
body can include waves. The async solver path still rejects
Transition waves.

Default spline depth is 150 cm. Native Gerstner attenuation uses
that depth. A custom wave object must override attenuation if the
queried surface is meant to keep full amplitude.

## 2. Integration approaches investigated

### A. Native buoyancy against a surface Unreal does not render

Proven: buoyancy does not require the Water Body to be the visible
surface. It requires an overlapped Water Body component and a
successful water query at each pontoon.

Not found: a public API that registers the custom lagoon itself as
the buoyancy water source. The practical route is a Water Body
whose wave object returns the custom surface.

### B. Water queries

Proven in Play: native queries can return surface height at
arbitrary world positions inside the proxy, including the crate,
boat, inlet, lagoon and shore sample points. Multiple pontoons
each issue their own query.

Proven: those queries can be synchronised to the custom Gerstner
surface by a C++ `UWaterWaves` adapter that calls
`SampleWaterSurface`.

### C. Hidden native Water Body as an interaction proxy

Proven: after native rendering is disabled, game-thread queries
still return heights, and buoyancy still runs once the body is
registered.

Proven limitation: hiding the actor is not enough by itself.
`UWaterBodyCustomComponent` rebuilds a mesh override. Close Play
cameras showed that mesh unless every primitive on the Water Body
had visibility, hidden-in-game and main-pass rendering cleared
every tick.

Proven limitation: the hidden Custom mesh overlap did not register
`UBuoyancyComponent` in the first Play. Pontoon water stayed at
the default dry value and the bodies fell through. A QueryOnly
overlap box that calls `EnteredWaterBody` restored registration.

Native Gerstner waves were not used. The proxy wave object is the
lagoon adapter. Native depth-mask attenuation was overridden to 1.

### D. Wave synchronisation

Proven: feeding custom heights into native game-thread queries
works. Play recorded native query Z equal to
`SampleWaterSurface` at every logged sample.

Not supported: default async buoyancy (`bUseAsyncPath = true`,
`r.Water.UseBuoyancyAsyncPath = 1`) following that adapter. The
prototype therefore disables the async path.

Theoretical only: a custom solver-safe wave path, or a rewrite of
the async copy, could make async buoyancy follow the lagoon. That
was not implemented.

Using a hidden Water Body only for overlap or depth, while sampling
waves elsewhere, would leave two surfaces. That route was rejected
because the visible water and the physics water must match.

## 3. Selected approach

The simplest credible route is:

1. Keep `ALagoonSurface` as the only visible water.
2. Spawn a hidden `AWaterBodyCustom` as the query and overlap
   proxy.
3. Assign `ULagoonWaterWaves`, which returns
   `Sample.HeightCm - InPosition.Z` and attenuation 1.
4. Drive native `UBuoyancyComponent` on the game thread.
5. Register buoyancy through a small overlap adapter because the
   hidden Custom mesh did not notify overlap.

This keeps native queries and native pontoon force integration.
The only custom pieces are the wave adapter and the overlap
registration. No second wave simulation, render-target field or
world grid was added.

A fully custom buoyancy system was not selected. Native buoyancy
can consume the custom surface once the query adapter and overlap
adapter are in place.

## 4. What was demonstrated

Play ran 20 s on the isolated map. Custom water appearance stayed
in place: turquoise shallows, blue offshore water, Gerstner waves,
inlet and lagoon. Native water rendering stayed hidden.

Query match:

- 4,207 named and body-centre samples. Native Z minus custom Z
  was 0.000 cm at every sample.
- 4,336 boat pontoon samples after t = 2 s. Native pontoon water
  height minus `SampleWaterSurface` at the pontoon was 0.000 cm.

Floating:

- Offshore crate, inlet crate and shore crate all entered the
  water, bobbed, and stayed on the surface for the full Play.
- After settle, crate origin sat 7.4 to 19.8 cm above the local
  custom surface. Mean offset was about 14 cm. The crate half
  height is 25 cm, so the hull remained partly submerged.
- Offshore crate followed a crest at t = 9.97 s, water 31.37 cm,
  crate Z 46.04 cm, and a trough at t = 11.10 s, water -31.09 cm,
  crate Z -19.73 cm.
- The eight-pontoon boat floated and moved through the water from
  about (-3600, -400) to (-3988, -178). Boat origin stayed on the
  water, with a larger heave range than the crates: -10.9 to
  62.1 cm relative to the local surface, mean 28.3 cm.

The boat heave is a prototype tuning result. Pontoon queries still
matched the visible surface. No height offset was added to hide a
query mismatch.

## 5. What remains unproven or unsupported

- Async native buoyancy following `ULagoonWaterWaves`.
- Hidden Custom mesh overlap registering buoyancy without the
  extra overlap box.
- Native Water Body collision as a solid hull collider. The proxy
  collision stayed QueryOnly.
- Shoreline grounding, beach contact forces, or water under land
  rejection. `SampleWaterSurface` still reports water under land,
  and the shore crate floated on that query.
- A production boat, sail, or player drive model.
- Whether the same adapter remains stable on a larger world, a
  moving water origin, or multiple Water Bodies.
- Editor Simulate without Play. Commandlets skip lagoon
  construction publication; Play `BeginPlay` is the path that was
  measured.

## 6. Native queries versus the custom wave surface

On this map the two surfaces matched. Native queries returned the
same height as the visible lagoon because the adapter samples
`SampleWaterSurface` and the Custom/Transition body applies that
offset on the game thread.

Differences that remain:

- Native queries still use the Water Body plane, spline depth and
  overlap volume. Outside the lagoon patch, `SampleWaterSurface`
  fails and the adapter returns 0.
- Native spline depth on the proxy was set to 400 cm. Depth is
  therefore a proxy value, not a terrain depth.
- The existing kinematic boat samples the lagoon directly. This
  prototype samples the same lagoon through the native query.
- Default native Gerstner attenuation would have flattened waves
  near the default 150 cm spline depth. The adapter disables that
  fade so the query stays on the custom surface.
- Async queries would not see the adapter. They would fall back to
  copied Gerstner parameters or a wave-unsupported Transition body.

## 7. Performance measurements

Play CSV:
`MyProject/Saved/WaterLab_v085HybridWater/play/UserDir/Saved/Profiling/CSV/Profile(20261226_100942).csv`

720 requested frames, skip first 60, 1920x1080 offscreen, editor
commandlet Play:

| Metric | Median | p95 | Notes |
| --- | ---: | ---: | --- |
| Frame time | 5.717 ms | 7.006 ms | Max 723.852 ms during screenshot hitches |
| GPU time | 5.047 ms | 5.403 ms | |
| Game thread | 5.736 ms | 7.245 ms | |
| Render thread | 5.263 ms | 6.587 ms | |
| Physical memory | 3215.5 MB | 3226.1 MB | |
| GPU local memory | 2457.4 MB | 2458.2 MB | |

v08.4 recorded a similar isolated lagoon Play near 4.9 ms frame
median and 4.4 ms GPU median. This hybrid Play is in the same
range, with extra Water Body, buoyancy, debug draw and capture
work. No same-session opaque baseline of this exact map was
captured.

Probe query count for the 20 s Play was 13,222. That is the
probe's own custom and native samples, about 22 queries per tick.
Native buoyancy added one water query per pontoon per tick: 4 + 4
+ 4 + 8 = 20 pontoon queries. No CSV stat isolated buoyancy
exclusive time. The extra collision is one QueryOnly custom mesh
and one overlap box. The extra rendering cost is the hidden proxy
mesh being kept out of the main pass, plus debug spheres.

No render-target simulation, world-sized grid or second wave
solver was added.

## 8. Screenshots

Captures are in
`MyProject/Saved/WaterLab_v085HybridWater/captures/`.

- `play_00_t2.0.png` — gameplay overview. Custom lagoon, inlet,
  debug height spheres, floating crate.
- `play_01_t4.5.png` — offshore crate sitting in the custom water.
- `play_02_t7.0.png` — eight-pontoon boat on the same surface.
- `play_03_t10.0.png` — shore crate in the shallows, with custom
  and native height spheres.
- `play_04_t13.0.png` — inlet crate floating in the inlet.
- `play_05_t16.0.png` — inlet and lagoon overview with debug
  spheres.
- `play_06_t18.5.png` — low camera across the lagoon.

Probe log:
`MyProject/Saved/WaterLab_v085HybridWater/captures/hybrid_probe.csv`.

## 9. Recommended next steps

Keep this map isolated until review.

If the hybrid route is accepted later:

1. Replace the overlap box with a reliable Water Body overlap, or
   keep an explicit registration helper and document it as
   required.
2. Decide whether game-thread buoyancy is acceptable, or whether
   async buoyancy needs a solver path that can evaluate
   `ULagoonWaterWaves`.
3. Tune boat mass, pontoon radii and damping so heave stays closer
   to the crate result. Do not add a visual height offset.
4. Make `SampleWaterSurface` reject land before any shoreline
   interaction uses these queries.
5. Measure a same-session Play of this map with the proxy disabled
   before treating the GPU delta as the hybrid cost.

Do not promote this prototype into the main water architecture
from this experiment alone.

## Stopping point

This is a feasibility prototype for review. It is not promoted.
The reference maps were not modified. No production boat system
was started. No beach swash, foam, wave attenuation or shoreline
effect was added.

# Little Boat Game — water and world implementation roadmap

**Handover: WaterLab v0.6A connected wash, 2026-12-24.**
Review the shallow wash on `/Game/WaterLab_v06A/L_WaterLab_v06A`. The
wash is the lagoon's shallow film over the beach, using the current
published Gerstner phase. Visible wash now needs both candidate
coverage and a lagoon-connected path on the 10 cm CPU mask.
A separate wave-front wash experiment lives on
`/Game/WaterLab_v06AFront/L_WaterLab_v06AFront`. It is under review
and is not promoted. Keep v0.6A as the connected-wash reference.
A later visibility and retreat revision lives on
`/Game/WaterLab_v06AFrontV5/L_WaterLab_v06AFrontV5`. Keep the
`front_v4` map available for comparison. Do not promote either
experiment into v0.6A.
A separate moving-shoreline wash experiment lives on
`/Game/WaterLab_v06AShore/L_WaterLab_v06AShore`. It drives a soft
wash from the analytical waterline and is waiting for review. Do
not promote it into v0.6A or overwrite `front_v4` or v5.
A separate original-waterline prototype lives on
`/Game/WaterLab_v06ALine/L_WaterLab_v06ALine`. It keeps the original
lagoon as the authority and is waiting for review. Do not promote it
or overwrite Shore, `front_v4` or v5.
A separate terrain-contact prototype lives on
`/Game/WaterLab_v07Terrain/L_WaterLab_v07Terrain`. It keeps the
original lagoon waves unchanged, detects shoreline contact from
inverse-mapped depth and slope, and is waiting for review. Do not
promote it or overwrite Line, Shore, `front_v4` or v5.
A separate beach-sheet and overtopping prototype lives on
`/Game/WaterLab_v08Beach/L_WaterLab_v08Beach`. It keeps a copied
lagoon solve, replaces the v0.7 beach wash with a terrain sheet,
and adds a raised-threshold inlet. It is waiting for review. Do
not promote it or overwrite v0.7Terrain, Line, Shore, `front_v4`
or v5.
A separate coherent beach-swash prototype lives on
`/Game/WaterLab_v09Swash/L_WaterLab_v09Swash`. It uses a straight
beach, a wave-driven moving front and independent wet sand. It is
a representation, not physically simulated water. It is waiting
for review. Do not promote it or overwrite v0.8Beach, v0.7Terrain,
Line, Shore, `front_v4` or v5.
A residual miss in the wash inverse solve still keeps the last Height, Speed and
Grad. The residual tolerance stays `1e-8`. CustomDepth still hides
the wash under the pier, rocks and boat; `OcclusionFadeCm=14` softens
that contact. Appearance scalars stay `InlandFeatherCm=16`,
`FilmPower=0.75`, `ShoreColourAmount=0.90`, `ShoreFilmCm=16`,
`PathScale=13.5` and `RunupCm=4`. Join and colour controls are
`SeawardBlendCm=36`, `WashLighten=0.42` and `WashSat=0.55`. Temporary
`WaterLab_v06ADbg` still holds the first prototype material and is not
a baseline. Keep v0.5 as the living-shore control. Build the UE 5.9
Editor target, open the map explicitly and press **Play** or
**Simulate**. Automated captures use `-game`. The startup map remains
`/Engine/Maps/Templates/OpenWorld`. Stop for visual review of the
connected wash. Do not start persistent wetness yet.

- [Operational README](../MyProject/Tools/WaterLab/README.md): prerequisites, commands, captures and recovery.
- [Engineering notes](ENGINEERING_NOTES.md): current defaults, derivations, measured results and historical decisions.
- [Water study](WATER_RENDERING_STUDY.md) and [environment research](ENVIRONMENT_RESEARCH_FINDINGS.md): visual goals and candidate techniques, not a feature inventory.
- [NW01 native ocean](NW01_NATIVE_OCEAN.md): isolated UE 5.9 native Water foundation on `/Game/NativeWaterLab/L_NW01_Ocean`. This evaluation does not replace the WaterLab handover above.
- [NW02 shoreline](NW02_SHORELINE.md): isolated native Water shoreline test on `/Game/NativeWaterLab/L_NW02_Shoreline`. This experiment does not replace WaterLab or NW01.
- [NW03 nearshore architecture](NW03_NEARSHORE_ARCHITECTURE_RESEARCH.md): architecture investigation of native Water and nearshore options. NW03 did not implement a solver.
- [NW04 nearshore wash](NW04_NEARSHORE_WASH.md): isolated native-ocean beach wash on `/Game/NativeWaterLab/L_NW04_NearshoreWash`. One straight beach shows Gerstner-timed advance, retreat and drying wet sand. This experiment does not replace WaterLab, NW01 or NW02 and does not start NW05.
- [NW04.1 water optics](NW041_WATER_OPTICS.md): isolated wash-optics experiment on `/Game/NativeWaterLab/L_NW041_WaterOptics`. The beach material keeps sand visible under a shallow film. The ocean join is still a remaining limitation. NW04 remains the wash baseline. This experiment does not start NW04.2.
- [NW04.1 stability fix](NW041_STABILITY_FIX.md): live wash updates no longer reconstruct history from `t = 0` after a water-time jump. Recovery cost is one clamped integrate, independent of history length. NW04.2 remains unstarted.
- [NW05 horizon investigation](NW05_HORIZON_INVESTIGATION.md): isolated native-ocean horizon investigation on `/Game/NativeWaterLab/L_NW05_Horizon`. The dark horizon band is the native near/far mesh join at the Water Zone edge. The original experiment used a 4 km zone and Water Info 8192. The current review map uses a 2 km zone and Water Info 4096. Settings are not promoted. NW04.2 remains unstarted.
- [SW01 stylised water prototype](SW01_STYLISED_WATER_PROTOTYPE.md): isolated stylised-ocean prototype on `/Game/StylisedWaterLab/L_SW01_StylisedWater`. Custom Single Layer Water, four analytical waves, and no Water Info texture. NativeWaterLab maps are unchanged. This prototype does not replace the WaterLab handover above.

**Status language:** *implemented* means present in source/assets; *verified*
means a specified test passed, not that every configuration works.
*Experimental* means usable for comparison but not a production contract.
*Proposed* means design only; *deferred* means outside the next iteration.
Sections B–D and the future stages in F remain proposals except where
section A records a verified v0.5 shoreline and the experimental v0.6A
wash.

## A. What exists

### Recover a known scene

Paths below are relative to `MyProject/`. Each folder under `Content/` owns
its own map (prefix `L_` plus folder name), material and mesh packages.
Recover historical **source and assets together** in a separate checkout.
Do not select a revision by its subject alone.

- **v0.1 — `WaterLab` (`8127033`):** flat engine plane, depth-sensitive Single Layer Water, generated low-poly cove, fixed boat and Gameplay, Low and Overhead cameras.
- **v0.2 — `WaterLab_v02` (`423f898`):** animated multi-scale ripple detail, underwater light variation, better shallows, contact shading and baked damp beach. Still no moving geometry. Use these two commits for their original generators.
- **v0.3 — `WaterLab_v03` (`8b23237`):** `build_lab.py`, `WaterLabWaves`, `ALabWaveSurface`. Four vertical sine waves, two grids, shared CPU queries and GPU displacement. Fixed boat.
- **v0.3.1 — `WaterLab_v031` (`fc1d733`):** `build_lagoon.py`, `WaterLabLagoon`, `ALagoonSurface`. Sinusoidal, Sharpened and Gerstner comparison, inverse horizontal mapping, revised detail normals and Crest camera. Fixed boat.
- **v0.3.2 — `WaterLab_v032` (`2f4495e`):** `build_blue.py`. Steeper blue lagoon, grazing-angle normal filtering, blue crest light and experimental foam mask (off). Last fixed-boat reference.
- **v0.4 — `WaterLab_v04` (`00cc366`):** `build_float.py` redirects the v0.3.2 generator into an empty destination, then replaces only its boat proxy with `AFloatingBoat` and saves again. No earlier map is loaded. Mesh, waves, lighting and cameras are regenerated from the same sources. New classes share the existing lagoon module; package independence does **not** isolate future edits to shared C++.
- **v0.5 — `WaterLab_v05`:** `build_shore.py` writes a new package set from the v0.4 sources, generates a living shelf without the baked pale band, and adds `M_Shore`, `M_ShoreRock` and `ALivingShore`. The shoreline material inverse-maps the published Gerstner field, samples recent wave history for wetness, and draws a restrained broken edge. v0.4 remains the baked-shore boat reference.
- **v0.6A — `WaterLab_v06A` (experimental):** `build_wash.py` writes a new package set, extracts a shoreline band from the living shelf, and adds `M_Wash` plus `AShallowWash`. The wash drapes onto the published lagoon surface at the waterline and continues as a thin optical film over the beach, using the lagoon extinction and base colour. The current mesh follows the complete exposed shelf beach. v0.5 foam and wetness are not part of this presentation. Persistent wetness and final foam remain later work.

### Where changes belong

- [Tools/WaterLab](../MyProject/Tools/WaterLab): `coast.py` produces metre-space geometry and seeded placements. `build_lab.py` supplies asset factories, `bake()`, lighting and the v0.3 graph. `build_lagoon.py` supplies shader expressions; `build_blue.py` owns `PROFILE`, `RATIO`, optics and scene assembly. `build_float.py` owns v0.4 actor wiring. `build_shore.py` owns v0.5 shoreline materials and `ALivingShore`. `build_wash.py` and `wash.py` own the v0.6A wash mesh, material and `AShallowWash`. `build_swash.py` owns the isolated v0.9 straight-beach swash map, sheet, sand and `ABeachSwash`. Python writes packages, not runtime animation. Editing a `.uasset` does not update its generator.
- [WaterLabWaves source](../MyProject/Plugins/WaterLabWaves/Source/WaterLabWaves): `Public/LabWaveSurface.h` defines `FLabWave`, `FLabWaveProfile`, `FLabSurfaceSample`. Keep the v0.3 actor as a reference.
- [WaterLabLagoon source](../MyProject/Plugins/WaterLabLagoon/Source/WaterLabLagoon): headers in `Public/`, implementations in `Private/`. `LagoonSurface.cpp` owns time, parameter packing and sampling, and can copy that published state onto another MID. `MooredBuoyancyComponent.cpp` owns three pose axes. `FloatingBoat.cpp` assembles components. `LivingShore.cpp` publishes the same state onto shore materials. `ShallowWash.cpp` publishes that state onto the wash MID. `BeachSwash.cpp` owns the isolated v0.9 moving front and wet-sand state. `LagoonRun.cpp`, `BoatRun.cpp`, `ShoreRun.cpp` and `WashRun.cpp` are opt-in non-shipping diagnostics, not gameplay inputs.
- **Requirements:** project plugins enabled by default, UE 5.9.0, Win64 Development Editor, VS 2022 C++ tools, Windows and .NET Framework SDKs. Tested with DX12/SM6, Substrate, Lumen and ray tracing (`Config/DefaultEngine.ini`). Generation needs UE PythonScriptPlugin, GeometryScripting, EditorScriptingUtilities and rendering. No external art, Water Body or buoyancy plugin. Desktop Python/NumPy for boat verification; FFmpeg/libx264 for films; Pillow for older image analyses. These are not runtime dependencies.

### Shared wave contract

One horizontal, unit-scale, yawable patch. `ALagoonSurface::Tick` advances
`SimulationSeconds` in `TG_PrePhysics` unless frozen. `Publish()` writes
the same four float vectors used by CPU queries to a **per-surface** dynamic
instance of `MI_Lagoon`. Each vector is `(kx, ky, A, wrappedPhase)`;
`WaveShape.rg` holds effective Q and h. `SurfaceSeconds` drives detail.
Do not introduce another clock in a boat, material or shore effect.

The saved v0.3.2/v0.4 values, in order **amplitude cm, wavelength m, period s,
heading degrees, phase degrees**, are `Swell (19,10.8,2.75,14,0)`,
`Secondary (10.5,7.4,2.23,-18,73)`, `CrossWave (5.5,5.4,1.86,64,157)` and
`Chop (2.5,3.6,1.51,-54,241)`. These are **not** the C++ constructor
defaults. Start with scale 1 and Q = 1.30.

For each wave at rest coordinate `u` in local cm, direction `d` runs from
+X toward +Y. Use `k = 2πd/(100λ)`, `ω = 2π/T`, `θ = k·u + φ − ωt`,
`s = sin θ`, `c = cos θ`, `B = Q A d`. Angles in these equations are radians.

```text
X(u) = u + Σ B c                          Z(u) = Σ A [s + h(2s² − 1)]
J = ∂X/∂u = I − Σ s B kᵀ                 g = J⁻ᵀ Σ k A c (1 + 4h s)
normal = normalize(−g.x, −g.y, 1)         ∂Z/∂t at fixed X = −Σ ω A c (1 + 4h s) − g·Σ ω B s
```

Sinusoidal sets Q and h to zero. Sharpened uses Q = 0 and h = 0.18
by default. Gerstner sets h = 0 and compresses crests horizontally.
Vertex WPO starts at **u**. Gameplay knows **X**: `SampleWaterSurface`
transforms world XY to local, iterates `u ← u − J⁻¹(X(u) − target)` up
to six evaluations, residual tolerance 0.0001 cm, rejects invalid/outside
points and returns world height, rotated normal and fixed-XY vertical speed.
Evaluating the sine directly at displaced XY gives the wrong waterline.
Queries require a published surface; they do not distinguish land.

Keep `Σ A(1+h) ≤ 55 cm`, `Q Σ A ≤ 55 cm` and `Σ Q A |k| ≤ 0.4`.
They bound travel and keep the inverse well conditioned. Effective Q can
be lower than requested. Both grids have ±60 cm padding on all axes and
a 60 cm material displacement limit. The 100 m square 25 cm mesh has
401² vertices / 320,000 triangles; 50 cm has 201² / 80,000. Use 25 cm
for comparison accuracy, not a claimed speed advantage. Only one is drawn.
Displacement is evaluated for ray tracing, not collision.

### Water, terrain and boat

- `M_Water` uses Substrate Single Layer Water **and** the legacy water output for UE 5.9 ray-tracing shader compatibility. Retain both. Approximate transmission along optical path `l` in cm is `exp(−WaterExtinction × l)` per channel; scattering is tinted albedo times extinction, absorption the remainder. `BaseWaterColour`, `FaceTone` and `ShallowLight` affect appearance, not displacement. Engine depth, lighting and reflections contribute to final colour.
- `DISPLACEMENT` and `GRADIENT` use the same phases. Interpolated physical slopes combine with filtered travelling ripple normals. `RippleStrength=.055`, `FineRippleStrength=.62`, `Specular=.19`, clear-water `Roughness=.09`. At grazing angles the shader attenuates detail, not the physical slope. The old offshore diamond pattern was strongly reduced by disabling ripple normals, not grid changes. Do not diagnose every bright patch as foam or a mesh seam.
- `coast.height()` supplies a winding, sloped seabed with a bank and offshore drop. `shelf()` samples 20 cm near the cove and 1 m outside. v0.6A densifies Y to 20 cm along the whole beach so the wash can follow that shore; v0.5 keeps the original cove-only dense band. v0.2–v0.4 bake static sand wetness and contact tints. v0.5 keeps contact tints, omits the baked wet/pale band, and lets `M_Shore` compute `waterZ − terrainZ` from the published waves. `scene()` places rock/grass depth references, pines, pier and boat. `bake()` converts to cm, fixes winding, builds normals/tangents and saves non-colliding meshes. `M_Coast` reads vertex colours. Each modern lab contains `SM_Shelf`, `SM_Rock`, `SM_Grass`, `SM_Pine`, `SM_Pier`, `SM_Boat`, both `SM_WaterGrid_*` meshes, water materials, `MI_Lagoon` and the map. v0.5 also contains shore materials.
- `AFloatingBoat` has a movable `Waterline` root and non-colliding `BoatVisual` child. `UMooredBuoyancyComponent` receives an explicit `ALagoonSurface` instance. After water publication, it samples eight weighted footprint stations, fitting `z = c + sx x + sy y` in heading-local XY. It follows `c + offset`, `atan(sx)` and `−atan(sy cos(pitch))` with separate gains and damped springs. It preserves XY and yaw. See [station layout and response settings](ENGINEERING_NOTES.md#v04-moored-boat).
- This is **kinematic support**, not a displaced-volume or rope simulation. The hull can intersect a curved wave. No shore collision, wake feedback, wind, propulsion, sail animation or navigation exists. The finite patch is not an ocean streaming solution.

### Evidence and debugging

Use the README wrappers; outputs below `Saved/` are local and replaceable.
`capture_lab.py` is for v0.1/v0.2, `run_waves.ps1` for v0.3,
`run_lagoon.ps1` and `inspect_lagoon.py` for v0.3.1, `run_blue.ps1`
and `inspect_blue.py` for v0.3.2, `run_float.ps1` for v0.4, `run_shore.ps1` for v0.5 and
`run_wash.ps1` for v0.6A. Use **Show Probes** on water, **Show
Stations** on the boat and **Show Waterline** on the shore actor.
Cyan marks sample centres, yellow marks normals. A fitted, damped hull
should not coincide with every point.

**Verified here:** `run_shore.ps1` passed Depth, Check, Cases, Film, Boat
and Bench. The 25 cm Gerstner grid peaked at 0.2006 cm. Default-lagoon
waterline travel was 3.562 m over the 8 s Check and 3.683 m in Film.
Increased amplitude widened the swash to 4.744 m; reduced amplitude
narrowed it to 1.349 m. Boat Check on v0.5 matched the v0.4 heave
extrema. Four six-second movies, Cases stills and same-session 1080p
timings were recorded. History sampling produced temporary wet sand, so
no wetness render target was added. This is a short cove test, not a
production swash, obstacle or drying certification. v0.4 Depth and Check
still passed on the shared module.

**v0.6A experimental, join correction, occlusion fade, inland
feather, open-sand readability, near-waterline colour, full
shoreline coverage, inverse-solve keep-last and connected wash:**
implemented on `/Game/WaterLab_v06A/L_WaterLab_v06A` and waiting for
visual review. Mesh identity and Check passed after the coverage
rebuild. Default-lagoon waterline travel again measured 3.562 m over
Check. The wash mesh follows the exposed beach from Y = −50 m to
Y = +50 m. After coverage, outer beaches speckled because a residual
miss wrote Height, Speed and Grad to zero. The wash shader now keeps
the last Newton iterate on that miss. Residual tolerance remains
`1e-8`. Visible wash now requires candidate coverage and lagoon
connectivity. Retreat stills from t=0.00 to t=5.50 are in
`Saved/WaterLab_v06A_connect/`. Close shoreline ribbons stay
continuous at the reviewed phases; overhead stills still show
C-hooks and gaps at some retreat times. CustomDepth still hides the
wash under occluders; `OcclusionFadeCm=14` softens that contact.
Same-session 1080p GPU median after the connectivity rebuild was
29.167 ms with the wash visible and 28.242 ms with it hidden, editor
closed. Connect drain on the synchronous Bench path was about
151 ms. Whole-scene time is not isolated wash cost. Persistent
wetness and final foam are still unimplemented. Obstacle continuity
and wider shallow-water appearance remain later work.

**v0.4 control, preserved:** `run_float.ps1` passed Depth, Check, Live
and Film on the baked-shore map. Live Z ranged from −27.56 to +22.98 cm.

## B. Remaining water systems — proposed

### Rolling waves, profiles and weather

1. Keep four waves initially. Compare a long carrier plus a near-heading secondary at slightly different periods, an oblique crossing train and a shorter wind train. Constructive interference already gives occasional taller groups; the approximate beat period at a fixed rest point is `1/|1/T₁ − 1/T₂|`. This is superposition, not energy exchange. Judge travel in **Crest**, not only overhead contrast.
2. The saved profile uses about 0.3995 of the 0.4 steepness budget. Trade amplitude or shorten **one** component while reducing another; log effective Q, slope percentiles, crest spacing and boat excursions. Raising Q alone will clamp. Compare the existing harmonic mode before adding terms. A combined horizontal/harmonic model needs a new vector bound, matching derivatives, depth tests and a fallback. Do not remove the inverse guard to simulate a breaking lip.
3. Store named presets using `FLabWaveProfile` plus shape, scale, Q, optical settings and wind response. **Lagoon:** retain the measured reference. **Coast:** stronger oblique trains and locally reduced chop in shelter. **Open sea:** longer swell and fetch-driven wind waves. Start with `ω² = g |k| tanh(|k| depth)` in consistent SI units for candidate periods, then art-direct. Large excursions require larger bounds and a new validation envelope, not just new parameter values.
4. Drive wind and gusts from one world service sampled by water and sails. Smooth changes over seconds. For changing frequency integrate phase (`φ ← wrap(φ − ω Δt)`); multiplying a new frequency by total elapsed time causes jumps. For heading/wavelength changes crossfade two phase-continuous fields with a shared CPU/GPU weight and combined limits. Include weight derivatives in speed. For spatial shelter include spatial derivatives in normals/inversion, or start with a uniform preset per patch.
5. For larger spaces compare tiled near grids with stitched LOD rings and a cheaper far horizon. Keep world-space phase origins stable when recentering; test joins and edge queries before moving the boat across them. Consider native UE Water or spectra only if handling many bodies or open-sea detail justifies replacing the current query/render contract.

### Sparkle, crests and breaking

Keep three independent signals: ordinary sun/sky reflection, blue scattering
on lifted faces and actual aeration. `build_blue.py::ACTIVITY` already computes
`C = Σ A |k| sin θ` and compression `D = 1 − det J`. `MASKS` weights
`E = saturate(.65 C/.29 + .35 D/.36)` by elevation. `CrestHighlight=.27`
is not whitewater. `CrestFoamThreshold=.78` and intensity zero are a useful
control. Compare clear glint area, grazing shimmer and underwater silhouettes
at matched times; do not raise global roughness or derive foam from brightness.

First test sparse, rising, compressed faces using E, positive lift and
temporal growth, with different on/off thresholds. Accumulate coverage in
a bounded world-space history field: backtrace by a chosen advection
velocity, decay `Fprev exp(−Δt/τ)` and add saturated local sources. Keep
crest, shore and wake channels identifiable. Use local roughness and opacity
only where foam exists. For actual spilling breakers, test short oriented
lip meshes or spray events in shallow, energetic zones, separate from the
single-valued query surface. A depth-to-wave-height criterion needs local
calibration; compression alone does not prove breaking.

### Swash, wet sand and obstacles

v0.5 evaluates the displaced Gerstner surface in the shore material at
each coastal pixel, using `waterZ − terrainZ` and three rewind ages.
That was enough for this cove. The atlas, transect and obstacle-distance
plan below remains the proposed generalization for other coasts.

Bake a local terrain-height atlas from the same shelf triangles plus a
shore/obstacle distance field from the final placements. Store transform,
cm units and valid extent. At world XY evaluate the **displaced** surface
height, not the nearest rest vertex. Start with sparse cross-shore
transects, solve `waterZ − bedZ = 0` on the connected seaward beach and
interpolate front positions. Compare with a narrow GPU strip using the
same published field if CPU sampling is costly. Reject disconnected inland
depressions and occluded cells; distance alone cannot solve connectivity.

Allow the visible intersection to follow the wave. Gate a narrow broken edge
by small positive depth, shoreward advance and obstacle distance. Let
backwash fade more slowly. Store wetness `Wnew = max(contact, Wold exp(−Δt/τdry))`
in world space. Darken sand and reduce its roughness locally after retreat.
Replace the baked stripe only in the new test shelf; avoid double tint and
z-fighting. Clear/reproject history on origin changes, freeze with the wave
clock. This approximates run-up, not conservation of water or flooding.

## C. Future boats and hull interactions — proposed

**Shared code:** surface sampling, time, station fit, spring integration,
optional movement/force solver, wind/current queries, collision policy and
wake event format. **Vessel data:** waterline origin, station offsets and
weights, draft, response/gains, tilt limits, mesh/rig sockets, collision
envelope, mass/inertia if needed, sail area, drag/polar curves, rudder lever
arm and wake width. Keep crew, load and damage as mutable instance state.

1. Prove reuse with a wide dinghy and a longer hull. Author station pairs at measured waterline sections; approximate area weights by section width × longitudinal spacing divided across supports. Include asymmetric tests. Check flat trim, known planar slopes, broadside waves, invalid samples and shallow keel clearance. Larger vessels generally need slower response; do not simply scale offsets on the same mesh.
2. For an arcade sailing prototype, let one planar controller integrate XY and yaw **before** support sampling. Use swept simple collision and a depth/draft check. Separate visual heel from wave roll with one final pose owner. Keep the moored mode as a control. A moving hull needs an explicit policy for leaving valid water, not indefinite last-pose hold.
3. Compute apparent air velocity `wind − vesselVelocity` at the sail and water-relative velocity `vesselVelocity − current` at the keel. Use signed apparent angle and sheet trim to query lift/drag polars; force magnitude scales as `½ρV² A C`. Apply forward drive, stronger lateral keel resistance, quadratic hull drag and rudder moment. Use SI for forces, convert at the UE boundary. Test no-wind decay, head-to-wind stall, both tacks, gusts and turns. Separate mast, boom and cloth geometry before animating trim; start with rigid rotation and limited visual billow.
4. If load transfer, capsizing or impact response become gameplay, compare a separate Chaos body with submerged supports. For immersion `dᵢ`, area `aᵢ`, use bounded volume `Vᵢ ≈ aᵢ clamp(dᵢ,0,draftᵢ)` and upward force `ρgVᵢ` plus bounded relative-velocity damping only while wet. Calibrate `ΣρVᵢ = mass` at rest, centre of mass, restoring moments and physics substeps. Never run transform springs and rigid-body authority on the same axes. Fixed-XY surface speed is not full fluid velocity.
5. Emit hull contact data (position, heading, speed through water, beam, immersion and time), not material edits. Begin with short-lived bow ripples and paired stern ribbons stamped by distance travelled. Scale with speed and draft; fade on stop and clip against land. Separate contact splashes driven by relative vertical speed from a travelling wake. Pool emitters and cap history. Keep this visual-only unless gameplay needs another boat to feel it; then add matching displacement, derivatives, bounds and query tests first.

## D. Environment and asset library — proposed production pipeline

Treat an island as a **destination readable from the sea**. A berth and
interaction hub can be complete without walkable interiors. Use original
silhouettes, palettes and layouts. Reserve detailed collision and traversal
for places the design actually lets a player visit.

1. **Scale and pivots.** Work in metres in generator code, centimetres in UE, +Z up, +X forward, +Y starboard, scale 1. Use the 4.45 m hull outline and ~1.9 m pier deck width as reference. Choose a 1 m construction grid with 25 cm trim snaps. Put pivots at rock contact bases, plant roots, pier join faces, building footprint corners and boat design waterlines. Record socket direction and sea-level datum. Validate with a scale figure and the largest planned berth.
2. **Kit families.** Create faceted rock families, cliff straights/corners/caps, matching submerged skirts, continuous sand shelves, grass clumps, shrubs and tree silhouettes. Build interchangeable piles, trestles, decking, gangways, bollards, fenders, breakwaters, cranes, lamps and warehouse bays. Split boats into waterline-aligned hulls, decks, masts, sails and fittings. Change proportions, rig and livery rather than uniformly resizing one boat.
3. **Ownership and names.** Proposed `Content/Maritime/{Coast,Harbour,Vessels,Settlements,Shared}` for masters, level folders for assemblies. Use `SM_Cliff_Corner_A`, `MI_Timber_Salt`, `T_Sand_Mask`, `BP_Berth`, `DA_Vessel_Dinghy` and `L_Port_Test` conventions. Keep source meshes, seed/config, licence/provenance and import settings outside Content. Generate proxies using `coast.py` conventions; keep artist-authored replacements out of destructive rebuild paths.
4. **Materials and import.** Start with vertex-colour palette families and few slots. Reserve documented masks for base darkening, wet surfaces and accents; provide UVs for tiling and unique lightmap UVs if baking. For DCC assets apply transforms and triangulate, export FBX with units/normals, matching `UCX_` convex hulls where needed. Import a test mesh into staging with UE's static mesh importer; verify cm size, pivot, normals, tangents, colour import, slots, sockets and collision. Save the import preset, then batch/reimport and compare with the test. Generated meshes continue through `bake()`, not an FBX round trip.
5. **Placement.** Author shoreline and landmark silhouettes by hand. Generate shelf, depth, slope and exposure masks; reserve navigation lanes, berth clearances, sightlines and interaction anchors **before** seeded scatter. Cluster rocks at cliff toes, vegetation by moisture/slope, align docks to deep approach water, then bake contact and obstacle data. Store per-family seeds and hand overrides keyed by stable IDs. Compare regenerated placements, not binary package timestamps.
6. **Destination recipes.** Small island: one bold landform and a sheltered landing. Fishing village: several huts, nets and small slips. Trading post: conspicuous sign, warehouse and exchange berth. Port: breakwater, layered quays, cranes and marked channels. Ruins: broken modules, submerged hazards and a distinct skyline. Give each a persistent ID, approach volumes, safe mooring transform, camera, services/events and exit route independent of dressing. Test approach, interaction, save/reload and departure without requiring land navigation.
7. **Cost and collision.** Give navigable boundaries simple hulls and docks separate interaction triggers. No per-blade collision. Instance repeated static props by mesh/material; preserve actors for interactive pieces. Author screen-size LODs retaining silhouette and waterline, simplify distant rigging, group distant settlement blocks with HLOD where appropriate. Compare Nanite only on suitable static opaque pieces. Profile draw calls, triangles, shadows, reflection cost, memory and streaming stalls at sea and at the berth; inspect transitions in reflections too.

## E. Working method for developers and Cursor agents

1. Read this file, the notes and README; inspect `git status`, actual code, package paths and `DefaultEngine.ini` before editing. Identify the approved baseline by hash. Do not assume a previous chat, `Saved/`, local SDK or compiled plugin exists.
2. Write one testable visual or gameplay hypothesis. Compare low-cost alternatives first. Example: hold phase, disable the fine normal, inspect WorldNormal and vary grid spacing before changing topology. Keep one matched control.
3. Give experiments a fresh `/Game/` root, builder, map and capture destination. Reuse factories, never resave old packages. If changing shared code, preserve old defaults and rerun affected maps or isolate the new implementation. Use a separate editor process, build C++ before generation, check final save markers, logs and package counts. Never delete a baseline to satisfy a generator guard.
4. Validate mathematics independently: flat/planar fixtures, finite differences, boundary and invalid samples. Compare CPU height at reconstructed **GPU depth XY** against the real water-only mesh at six phases. Require peak ≤2 cm, not just low RMS. Frozen-depth accuracy does not measure live latency, hull clearance or artistic quality.
5. Compare equal-time images and motion with identical exposure, lights, FOV and grid. Use Gameplay for readability, Overhead for shore/depth, Low for sparkle and Crest for the moving waterline. Inspect raw frames around extremes and actual transforms. Vary one input, then stress combined cases. Never use video encoding throughput as FPS.
6. For costs, use a separate unrecorded run, fixed resolution and settings, 300 warm-up and at least 900 measured frames; alternate A/B order. Record CPU/GPU, driver, RHI, resolution, quality, wall/GPU median and p95, trace named work in Unreal Insights. Separate readback and diagnostics from normal play. Do not reuse historical scene timings as a boat budget.
7. Recheck protected paths against the recorded revision, inspect untracked files and verify docs links. Deliver source, scripts and generated packages together. Archive selected `Saved/` evidence separately if another machine must see it. Update **notes** for facts, **README** for commands and **this roadmap** for decisions, gates and status. Report failures and untested targets explicitly.

## F. Delivery sequence and acceptance gates

**Completed reference — v0.5.** Preserve the v0.4 boat results and the
v0.5 shoreline results as controls. **Experimental v0.6A** adds a
shallow wash sheet on a new map. Do not start v0.6B or persistent
wetness until v0.6A has been reviewed. The following stages are
proposals, not commitments. Each requires an isolated map, the checks
in E, updated status here and actual parameters, results and commands
in the notes/README. Stop at each gate for review.

v0.5 implemented a first living shoreline: shared-wave intersection,
history-sampled wetness, restrained foam and rock wetting. v0.6A adds
the missing shallow-water representation: a beach band that drapes onto
the lagoon at the waterline and continues as a thin film over the sand.
Connected inland rejection is implemented on the v0.6A 10 cm CPU mask.
A separate wave-front wash experiment tests localised fronts without
that mask and is waiting for review. The v5 folder is a later
tuning pass of that experiment, not a promotion. A separate
moving-shoreline wash experiment tests a waterline-following sheet
without the connectivity mask and is also waiting for review. A
separate original-waterline prototype tests a contact film driven by
the original lagoon intersection and is also waiting for review. A
separate terrain-contact prototype tests slope-classified shoreline
and rock contact on a new map with a gentle beach, steep coast,
rocks, inlet and lake. That prototype does not change Gerstner
propagation and is waiting for review. A separate beach-sheet
prototype tests a terrain-conforming film on the gentle beach and a
scripted spill over a raised sill. That sheet is not a fluid
simulation, and the original Gerstner surface still does not climb
dry land. A later isolated straight-beach prototype tests a
wave-driven moving front and independent wet sand. That front is
also a representation. Remaining stage-4 work below is still proposed:
terrain-height atlases, obstacle distance, render-target history if
longer drying is required, actual wave response to land, and a later
foam/wetness pass after the wash is accepted.

### 1. Generalize hull support and establish safe water

- **Depends on:** v0.4. Start in `MooredBuoyancyComponent`, `coast.py`, `build_float.py`, `BoatRun.cpp` and `verify_float.py`; use new fixtures rather than changing the reference.
- **Steps:** extract vessel presets, add a second hull and analytic plane tests, expose bed clearance, then define invalid-contact, grounding and recovery policy. Risk: scale or pivot errors masquerading as wave lag.
- **Accept:** both hulls trim correctly on flat water, pitch/roll signs match known slopes, no non-finite values or pops on contact loss/re-entry, no drift at berth, existing rate/depth gates pass. Record per-hull units, limits and recovery tests.

### 2. Profile and crest study

- **Depends on:** reference wave and motion tests. Use `LagoonSurface.cpp`, `build_lagoon.py`, `build_blue.py`, `LagoonRun.cpp` and a new profile comparison builder.
- **Steps:** compare beat patterns, bounded steepness and one continuous wind transition; measure before adding extra waves. Risk: clamp saturation, discontinuities or excessive heel.
- **Accept:** no inversions, phase jumps or bounds violations, ≤2 cm peak on supported grids/profiles, matched films show readable crests without loss of sparkle or shallow visibility. Record effective parameters, costs and any unsupported combinations.

### 3. One original island and working berth

- **Depends on:** stage 1 clearance rules. Use `coast.py`, `build_lab.py::bake()` and new kit/placement manifests.
- **Steps:** build the coast and harbour kit, reserve one approach, bake bed and obstacle data, place a fishing village and an interaction anchor. Risk: decorative geometry blocking the channel.
- **Accept:** reproducible placements, no visible seams or floating props from four cameras, measured clearance for both hulls, usable hub trigger and collision proxies. Publish kit standards, import preset, seed and profiling results.

### 4. Local water interaction

- **Depends on:** stages 2–3. v0.5 already ships a cove-scale intersection, history wetness and restrained edge. v0.6A adds an experimental shallow wash on a new map. Further work should extend a new derivative, not overwrite `WaterLab_v05` or `WaterLab_v06A`.
- **Steps:** review the wash sheet first, including the isolated wave-front experiment against the v0.6A connected wash. If review asks for longer drying, measure the 3 s history limit first, then consider a bounded history owner. Add obstacle distance before compositing crest aeration. Risk: persistent trails, inland flooding and foam replacing reflections.
- **Accept:** moving front follows measured wave crossings, the wash remains a clear sheet over sand, retreat leaves fading wetness only after that later stage, dry barriers stay dry, flat water produces no crest foam, histories pause cleanly. Document transforms, thresholds, decay, texture memory and GPU cost. Overturning breakers remain deferred.

### 5. Sailing, then wakes

- **Depends on:** hulls, usable wind input and collision-safe berth; stage 4 history is optional for a ribbon prototype. Start alongside `FloatingBoat.cpp` and `MooredBuoyancyComponent.cpp`, not in `M_Water`.
- **Steps:** integrate planar movement, sails and steering; validate docking before emitting speed-dependent disturbances. Risk: competing transform writers or a wake that moves a stationary vessel.
- **Accept:** controlled departure, both tacks, coasting, collision-safe return and mooring; no travelling wake at rest or on land; v0.4 control unchanged. Document units, controls, ownership, polar data and replay tests.

### 6. Expand destinations and sea conditions

- **Depends on:** a repeatable stage 3 kit and stage 5 travel loop. Extend profile, island manifest, hub and capture tools from earlier stages.
- **Steps:** test patch transitions and weather, build a second distinct destination, then scale to ports, trading posts and ruins. Risk: streaming stalls, phase seams and unbounded content cost.
- **Accept:** round trip with continuous water queries, stable camera/boat, correct hub identity after reload and no visible LOD gaps. Set target hardware budgets before scaling; publish packaged-build, streaming, memory and p95 results. Defer full fluid simulation, walkable settlements and six-axis rigid-body flotation until specific gameplay requires them.

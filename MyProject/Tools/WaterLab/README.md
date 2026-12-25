# Water lab

On a fresh checkout, [build the plugins first](#build-and-run-windows-powershell-from-myproject).
Open **Content → WaterLab_v06A → L_WaterLab_v06A** explicitly in UE 5.9
to review the experimental shallow wash, or **WaterLab_v05** for the
living-shore control. Press **Play** for Gameplay or **Simulate** and
pilot **Low**, **Crest** or **Shore**. The editor viewport can animate
water and the wash without running the boat component. No regeneration
or startup map change is needed to play a saved map. Review the official
`WaterLab_v06A` packages. Temporary `WaterLab_v06ADbg` still holds the
first prototype material and is not a baseline. The isolated wave-front
wash experiment is **Content → WaterLab_v06AFront → L_WaterLab_v06AFront**.
It does not replace v0.6A. The later visibility and retreat revision is
**Content → WaterLab_v06AFrontV5 → L_WaterLab_v06AFrontV5**. Keep
`WaterLab_v06AFront` available as the `front_v4` comparison. The
isolated moving-shoreline wash experiment is
**Content → WaterLab_v06AShore → L_WaterLab_v06AShore**. It does
not replace v0.6A, `front_v4` or v5. The isolated original-waterline
prototype is **Content → WaterLab_v06ALine → L_WaterLab_v06ALine**.
It does not replace v0.6A, `front_v4`, v5 or Shore. The isolated
terrain-contact prototype is
**Content → WaterLab_v07Terrain → L_WaterLab_v07Terrain**. It does
not replace Line, Shore, `front_v4`, v5 or v0.6A. The isolated
beach-sheet and overtopping prototype is
**Content → WaterLab_v08Beach → L_WaterLab_v08Beach**. It does
not replace v0.7Terrain or any earlier map. The isolated
straight-beach swash prototype is
**Content → WaterLab_v09Swash → L_WaterLab_v09Swash**. It does
not replace v0.8Beach or any earlier map.

## Shallow wash v0.6A

- Select **Wash | Shallow shoreline**. `Water` must point at **Water |
  Blue lagoon**. `Wash Material` is `WaterLab_v06A/MI_Wash`. The actor
  copies the published lagoon state onto the wash MID; it does not run
  a second wave clock.
- Play and watch the beach from **Shore** or **Overhead**. The lagoon
  should continue onto the sand as one body of water, becoming a thin
  film that advances, loses momentum and retreats. The sand stays
  visible through the water. v0.5 foam and wet paint are not used.
  If the inverse Gerstner residual is still above `1e-8` after six
  iterations, the wash keeps the last Height, Speed and Grad. It does
  not write zero, and the residual tolerance is unchanged.
  Visible wash also needs a lagoon-connected path on the 10 cm CPU
  mask. Detached loops and isolated patches do not render. The mask
  updates at 30 Hz with blur radius 2 and temporal `τ=0.12 s`. Play
  and Simulate run that drain off the game thread. `-WashRun` keeps
  it synchronous. Retreat drain cost is currently about 115–121 ms,
  so the live mask can lag one worker update.
- Temporary look tests belong on the v0.6A instances only. Useful
  scalars: `DrapeCm`, `ShoreFilmCm`, `RunupCm`, `PathScale`,
  `FilmPower`, `ShoreColourAmount`, `ShoreColourPower`, `EdgeSoftCm`,
  `InlandFeatherCm`, `EdgeNoiseCm`, `MinOpacity`, `MaxOpacity`,
  `JoinStartCm` / `JoinEndCm`, `SeawardBlendCm`, `WashLighten`,
  `WashSat`, `ConnectAmount`, `LiftCm`, `DepthBiasCm` and
  `OcclusionFadeCm`. `DrapeCm` controls the vertex blend onto the
  lagoon; `ShoreFilmCm` and `PathScale` control the inland coverage
  film. `FilmPower` defaults to 0.75 and changes only the inland
  optical path. Set it to 1.35 to restore the previous inland
  extinction. `ShoreColourAmount` defaults to 0.90 and lengthens that
  path near the waterline. Set it to 0 to restore the previous
  near-waterline colour. `ShoreColourPower` defaults to 1.35 and
  concentrates the boost at the waterline. Dry sand stays untinted.
  `InlandFeatherCm`
  defaults to 16 and fades wash opacity and colour only on the inland
  side of the waterline, without moving the Cover limit. Set it to 0
  to restore the previous inland edge. `OcclusionFadeCm` defaults to
  14 and softens wash opacity only beside CustomDepth contacts such
  as the pier, rocks and boat. Set it to 0 to restore the hard clip.
  `SeawardBlendCm` defaults to 36 and delays the lagoon handoff so
  the wash meets shallow water without a dry-sand seam.
  `WashLighten` defaults to 0.42 and `WashSat` defaults to 0.55;
  they lighten and soften the wash sheet. `ConnectAmount` defaults
  to 1 and scales the connectivity mask. Set it to 0 to show
  candidate coverage without the lagoon-path test.
  `WashMultiply` and `DeepMultiply` default to white. Reset overrides
  before comparing against the shipped map.
- The wash mesh is a lifted copy of the living shelf along the exposed
  beach from the south shelf edge to the north shelf edge. Extraction
  follows the local waterline rather than a fixed Y rectangle. At the
  waterline the material drapes that mesh onto the lagoon surface.
  Do not replace it with a separate `coast.height()` approximation.
  v0.6A uses 20 cm Y samples along that whole beach. X remains 20 cm
  only on −8…18 and 1 m outside that span. v0.5 keeps the original
  cove-only dense band.
- The boat controls match v0.4 below. Use `WaterLab_v06A/MI_Lagoon` for
  water optics.

See [verification commands](#v06a-verification-and-capture),
[engineering notes](../../../docs/ENGINEERING_NOTES.md#v06a-shallow-wash) and
the [implementation roadmap](../../../docs/WATER_AND_WORLD_IMPLEMENTATION_ROADMAP.md).

## Wave-front wash experiment

- Open **WaterLab_v06AFront / L_WaterLab_v06AFront**. Select
  **Wash | Wave-front shoreline**. `Water` must point at **Water |
  Blue lagoon**. `Wash Material` is `WaterLab_v06AFront/MI_FrontWash`.
  `Enable Connect` is off, so this actor does not allocate or update
  the 10 cm connectivity mask. Official v0.6A keeps `Enable Connect`
  on.
- Useful experiment scalars: `FrontWidth`, `FrontFalloff`,
  `FrontOpacity`, `FrontVariation`, `FrontColour` and
  `InlandAllowCm`. `FrontWidth` sharpens the travelling lobes.
  `FrontFalloff` sets the opacity ramp. `FrontVariation` warps the
  rest-space phase. `InlandAllowCm` defaults to 110 and fades wash
  inland of the analytic shore curve.
- Play and watch **Shore**, **Overhead**, or the Retreat cameras.
  The wash should follow the published Gerstner phase as local
  fronts rather than one connected sheet. Stop for review before
  promoting this map.

```powershell
& "$tools\run_frontwash.ps1" -Editor $ue -Mode Check
& "$tools\run_frontwash.ps1" -Editor $ue -Mode Film
& "$tools\run_frontwash.ps1" -Editor $ue -Mode Bench
& "$tools\run_frontwash.ps1" -Editor $ue -Mode Retreat
```

`Check` writes `Saved/WaterLab_v06AFront/Check.csv`. `Retreat` writes
`Saved/WaterLab_v06AFront_retreat/`. Pass `-WashRunDir` to keep a
named review folder. Rebuild only `M_FrontWash` / `MI_FrontWash` with
`-FrontWashRebuildMaterial`. The generator refuses a populated
`WaterLab_v06AFront` folder.

The v5 revision keeps that `front_v4` map unchanged. Open
**WaterLab_v06AFrontV5 / L_WaterLab_v06AFrontV5**. Extra scalars are
`FrontCentre` and `FrontTrail`. `FrontCentre` defaults to 1.25 and
lifts only the lobe core. `FrontFalloff` still owns the lateral
ramp. `FrontTrail` defaults to 0.70 and thins the inland film while
the published wave is retreating.

```powershell
& "$tools\run_frontwash_v5.ps1" -Editor $ue -Mode Check
& "$tools\run_frontwash_v5.ps1" -Editor $ue -Mode Bench
& "$tools\run_frontwash_v5.ps1" -Editor $ue -Mode Retreat
```

`Check` writes `Saved/WaterLab_v06AFrontV5/Check.csv`. `Retreat`
writes `Saved/WaterLab_v06AFrontV5_retreat/`. Rebuild only the v5
`M_FrontWash` / `MI_FrontWash` with `-FrontWashRebuildMaterial`.
The generator refuses a populated `WaterLab_v06AFrontV5` folder.

See [engineering notes](../../../docs/ENGINEERING_NOTES.md#wave-front-wash-experiment-ue-590-2026-12-25)
and [v5 notes](../../../docs/ENGINEERING_NOTES.md#wave-front-wash-v5-visibility-and-retreat-ue-590-2026-12-25).

## Moving shoreline wash experiment

- Open **WaterLab_v06AShore / L_WaterLab_v06AShore**. Select
  **Wash | Moving shoreline**. `Water` must point at **Water |
  Blue lagoon**. `Wash Material` is `WaterLab_v06AShore/MI_ShoreWash`.
  `Enable Connect` is off, so this actor does not allocate or update
  the 10 cm connectivity mask.
- Useful experiment scalars: `ShoreWidthCm`, `ShoreOpacity`,
  `ShoreInnerFalloffCm`, `ShoreOuterFalloffCm`, `ShoreIrregularity`,
  `ShoreAdvanceCm`, `ShoreRetreat` and `ShoreColour`. `ShoreWidthCm`
  defaults to 24 and sets the inland depth reach around the moving
  waterline. `ShoreAdvanceCm` defaults to 8 and lets the film lead
  a rising waterline. `ShoreRetreat` defaults to 0.58 and narrows
  that reach while the published wave is falling.
- Play and watch **Shore**, **Overhead**, or the Retreat cameras.
  The wash should follow the analytical waterline inland and then
  seaward. Stop for review before promoting this map.

```powershell
& "$tools\run_shorewash.ps1" -Editor $ue -Mode Check
& "$tools\run_shorewash.ps1" -Editor $ue -Mode Bench
& "$tools\run_shorewash.ps1" -Editor $ue -Mode Retreat
```

`Check` writes `Saved/WaterLab_v06AShore/Check.csv`. `Retreat`
writes `Saved/WaterLab_v06AShore_retreat/`. The runner always
passes `-WashRunDir` so a map name containing `WaterLab_v06A`
cannot write into the v0.6A folders. Rebuild only
`M_ShoreWash` / `MI_ShoreWash` with `-ShoreWashRebuildMaterial`.
The generator refuses a populated `WaterLab_v06AShore` folder.

See [shoreline notes](../../../docs/ENGINEERING_NOTES.md#moving-shoreline-wash-experiment-ue-590-2026-12-25).

## Original-waterline shoreline prototype

- Open **WaterLab_v06ALine / L_WaterLab_v06ALine**. Select
  **Wash | Original waterline**. `Water` must point at **Water |
  Blue lagoon**. `Wash Material` is `WaterLab_v06ALine/MI_LineWash`.
  `Enable Connect` is off, so this actor does not allocate or update
  the 10 cm connectivity mask. The lagoon water material is unchanged.
- Useful experiment scalars: `LineWidthCm`, `LineOpacity`,
  `LineInnerFalloffCm`, `LineOuterFalloffCm`, `LineIrregularity`,
  `LineWaveVar` and `LineColour`. `LineWidthCm` defaults to 18 and
  sets the inland depth reach around the inverse-mapped waterline.
  `LineWaveVar` defaults to 0.28 and slightly varies that reach with
  the published wave speed.
- Play and watch **Shore**, **Overhead**, or the Retreat cameras.
  Hide the wash to compare against the original lagoon. Stop for
  review before promoting this map.

```powershell
& "$tools\run_linewash.ps1" -Editor $ue -Mode Check
& "$tools\run_linewash.ps1" -Editor $ue -Mode Bench
& "$tools\run_linewash.ps1" -Editor $ue -Mode Retreat
& "$tools\run_linewash.ps1" -Editor $ue -Mode HideRetreat
```

`Check` writes `Saved/WaterLab_v06ALine/Check.csv`. `Retreat`
writes `Saved/WaterLab_v06ALine_retreat/`. `HideRetreat` writes
`Saved/WaterLab_v06ALine_hide/`. The runner always passes
`-WashRunDir` so a map name containing `WaterLab_v06A` cannot write
into the v0.6A folders. Rebuild only `M_LineWash` / `MI_LineWash`
with `-LineWashRebuildMaterial`. The generator refuses a populated
`WaterLab_v06ALine` folder.

See [waterline notes](../../../docs/ENGINEERING_NOTES.md#original-waterline-and-terrain-interaction-ue-590-2026-12-25).

## Terrain-contact prototype

- Open **WaterLab_v07Terrain / L_WaterLab_v07Terrain**. Select
  **Contact | Terrain shoreline**. `Water` must point at **Water |
  Blue lagoon**. `Shore Material` is `WaterLab_v07Terrain/MI_ContactSand`
  and `Rock Material` is `MI_ContactRock`. The actor copies the
  published lagoon state onto those materials. The lagoon water
  material is unchanged.
- Useful experiment scalars: `ContactAmount`, `WashReachCm`,
  `Irregularity`, `GentleSlope` and `SteepSlope`. `ContactAmount`
  defaults to 1. Set it to 0 to hide the contact treatment and
  compare against the original lagoon. `WashReachCm` defaults to 28
  and sets the gentle-beach wash reach. `GentleSlope` defaults to
  0.22 and `SteepSlope` defaults to 0.70.
- Play and watch **Gameplay**, **Overhead**, **BeachClose**,
  **SteepClose**, **RockClose**, **InletClose** and **LakeClose**.
  The Gerstner water still propagates through land and is clipped by
  terrain. The contact materials only classify and shade the
  intersection. Stop for review before promoting this map.

```powershell
& "$tools\run_terrain.ps1" -Editor $ue -Mode Capture
& "$tools\run_terrain.ps1" -Editor $ue -Mode HideCapture
& "$tools\run_terrain.ps1" -Editor $ue -Mode Play
& "$tools\run_terrain.ps1" -Editor $ue -Mode HidePlay
```

`Capture` writes `Saved/WaterLab_v07Terrain_review/`. `HideCapture`
writes `Saved/WaterLab_v07Terrain_hide/`. Rebuild only
`M_ContactSand` / `MI_ContactSand` and `M_ContactRock` /
`MI_ContactRock` with `-TerrainRebuildMaterial`. The generator
refuses a populated `WaterLab_v07Terrain` folder.

See [terrain-contact notes](../../../docs/ENGINEERING_NOTES.md#terrain-aware-contact-prototype-ue-590-2026-12-25).

## Beach-sheet and overtopping prototype

- Open **WaterLab_v08Beach / L_WaterLab_v08Beach**. Select
  **Sheet | Beach and sill**. `Water` must point at **Water |
  Blue lagoon**. `Wash Material` is `WaterLab_v08Beach/MI_BeachSheet`.
  **Contact | Terrain shoreline** still owns steep and rock contact.
  The gentle-beach grey wash is off on this map. The lagoon solve is
  a copy of the original profile. Behind the raised crest the copied
  water graph sinks the Gerstner mesh so the height field cannot leak
  into the isolated basin.
- Useful experiment scalars: `SheetAmount`, `FilmCm`, `LiftCm`,
  `DrapeCm`, `GentleSlope`, `SteepSlope` and `CrestZCm`.
  `SheetAmount` defaults to 1. Set it to 0 to hide the sheet.
  `FilmCm` defaults to 8. Connectivity keeps a beach pixel only when
  the seaward path stays wet. The sill spill is a scripted sheet
  driven by approach head against `CrestZCm`. It is not physical
  Gerstner overtopping.
- Play and watch **Gameplay**, **Overhead**, **BeachClose**,
  **BeachOverhead**, **OpenInletClose**, **SillClose**,
  **SillOverhead**, **BasinClose** and **SteepOverhead**. Stop for
  review before promoting this map.

```powershell
& "$tools\run_beach.ps1" -Editor $ue -Mode Capture
& "$tools\run_beach.ps1" -Editor $ue -Mode HideCapture
& "$tools\run_beach.ps1" -Editor $ue -Mode Play
& "$tools\run_beach.ps1" -Editor $ue -Mode HidePlay
& "$tools\run_beach.ps1" -Editor $ue -Mode Bench
& "$tools\run_beach.ps1" -Editor $ue -Mode HideBench
```

`Capture` writes `Saved/WaterLab_v08Beach_review/`. `HideCapture`
writes `Saved/WaterLab_v08Beach_hide/`. Rebuild only
`M_BeachSheet` / `MI_BeachSheet` with `-BeachRebuildMaterial`, or
`run_beach.ps1 -Mode RebuildMaterial`. The generator refuses a
populated `WaterLab_v08Beach` folder. `HidePlay` and `HideBench`
set `SheetAmount` and `ContactAmount` to 0 for the measurement,
then restore them to 1.

See [beach-sheet notes](../../../docs/ENGINEERING_NOTES.md#beach-wash-inlet-flow-and-overtopping-investigation-ue-590-2026-12-25).

## Coherent beach swash prototype

- Open **WaterLab_v09Swash / L_WaterLab_v09Swash**. Select
  **Swash | Straight beach**. `Water` must point at **Water |
  Blue lagoon**. `Sheet Material` is `WaterLab_v09Swash/MI_SwashSheet`
  and `Sand Material` is `WaterLab_v09Swash/MI_SwashSand`.
  The lagoon is a copy of the original Gerstner profile. The beach
  is straight, shore `x=-5.2`, slope `0.090`.
- `ABeachSwash` tracks one alongshore leading front from the
  incoming waves and writes a state texture for the sheet and the
  sand. This is a representation, not a fluid solver and not a
  second wave clock. `SheetAmount` and `WetAmount` default to 1.
  Set either to 0 to hide that effect. `RunupMetres`,
  `AdvanceMetresPerSec`, `DrainMetresPerSec` and `DryTauSeconds`
  control the front and the drying.
- Play and watch **Gameplay**, **Overhead**, **BeachClose** and
  **BeachOverhead**. Stop for review before promoting this map.

```powershell
& "$tools\run_swash.ps1" -Editor $ue -Mode Capture
& "$tools\run_swash.ps1" -Editor $ue -Mode Play
& "$tools\run_swash.ps1" -Editor $ue -Mode HidePlay
& "$tools\run_swash.ps1" -Editor $ue -Mode Bench
& "$tools\run_swash.ps1" -Editor $ue -Mode HideBench
```

`Capture` writes `Saved/WaterLab_v09Swash_review/`, including
sheet-hidden and wetness-hidden stills. Rebuild only the swash
materials with `run_swash.ps1 -Mode RebuildMaterial`, or the sheet
mesh with `-Mode RebuildMesh`. The generator refuses a populated
`WaterLab_v09Swash` folder. `HidePlay` and `HideBench` set
`SheetAmount` and `WetAmount` to 0 for the measurement, then
restore them to 1.

See [swash notes](../../../docs/ENGINEERING_NOTES.md#coherent-beach-swash-and-wet-sand-investigation-ue-590-2026-12-25).

## Living shoreline v0.5

- Select **Shore | Living shoreline**. `Water` must point at **Water |
  Blue lagoon**. `Shore Material` is `WaterLab_v05/MI_Shore` and
  `Rock Material` is `MI_ShoreRock`. Enable **Show Waterline** for a cyan
  debug polyline. The actor copies the published lagoon state onto the
  shore MIDs; it does not run a second wave clock.
- Play and watch the beach from **Shore** or **Overhead**. Waves should
  advance over the sand, retreat, and leave darker wet sand that fades.
  Foam is a broken pale edge, stronger while water is rising. Rocks at
  the waterline use `M_ShoreRock`. Grass, pines and the pier still use
  `M_Coast`.
- Temporary look tests belong on the v0.5 instances only. Useful scalars:
  `HistoryAge1/2/3` (s), `HistoryTau` (s), `FoamMinCm` / `FoamMaxCm` (cm),
  `FoamIntensity`, `ShoreBandCm` (cm), `WetTint`, `FoamColour`,
  `DryRoughness` and `WetRoughness`. `FoamIntensity = 0` hides the edge.
  Reset overrides before comparing against the shipped map.
- The boat controls match v0.4 below. Use `WaterLab_v05/MI_Lagoon` for
  water optics. Amplitude Scale 0 freezes a still waterline; wet contact
  remains at that intersection.

See [verification commands](#v05-verification-and-capture),
[engineering notes](../../../docs/ENGINEERING_NOTES.md#v05-living-shoreline) and
the [implementation roadmap](../../../docs/WATER_AND_WORLD_IMPLEMENTATION_ROADMAP.md).

## Floating boat v0.4

Open **Content → WaterLab_v04 → L_WaterLab_v04** for the baked-shore
reference.

- Select **Boat | Moored sailboat → Buoyancy**. `Water` must point at
  **Water | Blue lagoon**. Enable **Show Stations** for cyan sample centres
  and yellow normals. Look for the bow and stern moving independently
  relative to the pier, with a small lag rather than rigid wave tracking.
- `Heave`, `Pitch` and `Roll` each expose frequency (Hz) and damping ratio.
  Lower the frequency for slower response. `Pitch Gain`, `Roll Gain` and
  `Max Tilt Degrees` scale or limit tilt targets. `Waterline Offset Cm`
  raises the pivot for positive values. The component does not steer or
  simulate collisions. Make temporary changes in simulation, not the baseline.
- Set the water's **Amplitude Scale** to 0 and let the boat settle. Fine
  ripples remain visual only. **Freeze** holds the clock and boat. Resume
  time to let the springs follow a changed profile. For optical tests use
  `WaterLab_v04/MI_Lagoon` only. The controls match v0.3.2 below.
- To reuse, add `MooredBuoyancyComponent` to a movable, non-simulating
  actor, assign the lagoon instance before play and author at least three
  non-collinear positive-weight `Stations` in local cm (+X bow, +Y starboard).
  Align the visual child to the waterline. Keep all samples over navigable
  water: an invalid query holds the pose, but submerged land is not detected.
  The automated fixture expects the shipped hull, not arbitrary custom boats.

See [verification commands](#v04-verification-and-capture),
[engineering notes](../../../docs/ENGINEERING_NOTES.md#v04-moored-boat) and
the [implementation roadmap](../../../docs/WATER_AND_WORLD_IMPLEMENTATION_ROADMAP.md).

## Blue lagoon v0.3.2

Open **Content → WaterLab_v032 → L_WaterLab_v032** for the fixed-boat reference.
Select **Water | Blue lagoon**. Leave Gerstner, 25 cm and the saved profile
selected. In **Comparison**, enable **Freeze** and set **Simulation Seconds**
to `1.97` to reproduce the stills. Compare **Low**, **Crest** and **Overhead**
with v0.3.1 at the same time. Unfreeze to judge the moving wave faces.
The four physical waves are stored in the new level, not in the material.

Open **WaterLab_v032/MI_Lagoon** to adjust the appearance:

- `BaseWaterColour` and `FaceTone` set the scattering colour and variation.
- `FineRippleStrength` adjusts small detail relative to the broader ripples.
  `RippleStrength = 0` disables both scales, leaving the true wave normals.
- `Specular` affects ordinary reflection strength; `CrestHighlight` adds
  blue-green scattering to raised crests independently of reflections.
- `CrestFoamIntensity` defaults to **0**. Set it to `1` to inspect the
  coverage mask, then try `0.1` for a faint preview. Lower `CrestFoamThreshold`
  from `0.78` to include more activity. This is not a breaking or shore solver.
  Reset overrides before comparing against the shipped version.

## Compare wave shapes in v0.3.1

Open **Content → WaterLab_v031 → L_WaterLab_v031**.
Select **Water | Lagoon comparison** in the Outliner. In **Comparison**:

1. Enable **Freeze** and set **Simulation Seconds** to `1.97`. Keep
   **Use Original Profile** and **Use 50cm Grid** off. Leave the camera fixed.
2. Switch **Shape** between **Sinusoidal** (vertical sine), **Sharpened**
   (second harmonic) and **Gerstner** (horizontal crest compression, default).
   Only the shape changes. Unfreeze to compare movement. With Freeze enabled,
   change the seconds value to inspect another phase.
3. **Use Original Profile** substitutes v0.3 wave values for all shapes.
   Pair it with Sinusoidal and scale 1 to recover the original **geometry**.
   For the old ripples too, open the actual v0.3 level.
4. **Show Probes** marks CPU heights and normals. **Effective Ratio** shows
   the capped horizontal ratio. The lagoon profile uses centimetres for
   amplitudes, metres for wavelengths, seconds for periods and degrees for
   direction/phase. Keep the actor horizontal at scale 1.

Use **Crest**, **Low**, **Gameplay** and **Overhead** for side-by-side checks.
Use `WaterLab_v031/MI_Lagoon` for temporary optical tests; `RippleStrength`
isolates ripple normals and `ShallowLight` controls the transmitted pattern.
Never edit a similarly named reference asset.

## Reference maps

For v0.3 open **Content → WaterLab_v03 → L_WaterLab_v03**.
Use **Water | Shared waves** in the Outliner to edit the four `Profile` slots,
`Amplitude Scale`, `Freeze`, `Use 50cm Grid` and `Show Probes`. The 25 cm
mesh is the default. Keep the patch horizontal, scale 1. Probes mark CPU
heights (cyan sphere centres) and analytic normals (yellow lines).
The v0.1 and v0.2 maps under `WaterLab/` and `WaterLab_v02/` are references;
check package paths before editing similarly named assets.
See [Engineering notes](../../../docs/ENGINEERING_NOTES.md) for the design and test record.

In the Outliner,
right-click **Gameplay**, **Overhead** or **Low** and choose **Pilot**.
Press **G** to hide editor icons and enable real-time rendering for motion.
The project startup map is unchanged.

In v0.3 Stage A the boat stays fixed as the waterline moves around it.
The grid and seabed cover 100 × 100 m, not an infinite horizon.

## Compare one variable at a time

- Set `Amplitude Scale = 0` for a flat physical surface with live v0.2
  details. In `WaterLab_v03/MI_Lagoon`, `RippleStrength = 0` isolates
  the large-wave normals and `ShallowLight = 0` disables transmitted
  light variation. `RippleSpeed = 0` fixes both detail patterns. The
  actor controls `SurfaceSeconds` and the four packed wave vectors.
  Reset overrides before comparing grids.
- Use the labelled rocks at 0.5, 2, 4, 8 and 13 m to compare bottom visibility.
  The labels describe the seabed at the rock pivot, not the top of the rock.
  `WaterExtinction` is RGB attenuation per centimetre; larger values shorten
  visibility. `WaterAlbedo` controls the fraction scattered rather than absorbed.
- Keep exposure and sun fixed. Compare the pier posts in **Low** and the
  underwater silhouettes in **Gameplay**. Reset overrides after each test.

## Build and run (Windows PowerShell from MyProject)

Close Unreal before compiling. The project-local `Plugins/WaterLabWaves`
and `Plugins/WaterLabLagoon` runtime modules are enabled by default and
must be built on a fresh checkout. The latter imports the former's wave structs.
Use Visual Studio 2022 C++ Build Tools, Windows SDK and .NET Framework SDK
(4.6.2 or newer). The engine's bundled .NET runtime alone is not sufficient.
Change `$engine` for your installation.

```powershell
$engine = 'D:\UnrealEngine\UE_5.9\Engine'
$ue = "$engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$project = "$PWD\MyProject.uproject"
$tools = "$PWD\Tools\WaterLab"
# Only on the original test host with its locally staged .NET Framework SDK:
# $env:UE_SDKS_ROOT = "$PWD\Saved\LabSDK"
& "$engine\Build\BatchFiles\Build.bat" UnrealEditor Win64 Development "-Project=$project" -NoHotReloadFromIDE -WaitMutex
```

Saved assets need no Python at runtime.

### v0.6A verification and capture

Use the variables from the build block above and run **sequentially**.
`Depth` needs only the built project. For the other modes put desktop
`python` with NumPy on PATH; `Film` also requires FFmpeg with libx264.
Keep space for 720 raw film PNGs plus the Cases stills. Runs replace
their own outputs under `MyProject/Saved/WaterLab_v06A/` (ignored by Git).
Copy evidence elsewhere before repeating a mode if you need to compare
runs. `Boat` writes `Check.csv` and then copies it to `BoatCheck.csv`,
so rerun `Check` afterwards if you need the wash waterline CSV. If the
interactive editor is open, ignore MCP/HTTP bind errors on port 8000;
`run_wash.ps1` already does that. Close the editor before relinking
`WaterLabLagoon` or regenerating locked packages. If `M_Wash` is locked,
rebuild that material in place rather than deleting the folder.

```powershell
& "$tools\run_wash.ps1" -Editor $ue -Mode Depth
& "$tools\run_wash.ps1" -Editor $ue -Mode Check
& "$tools\run_wash.ps1" -Editor $ue -Mode Cases
& "$tools\run_wash.ps1" -Editor $ue -Mode Film
& "$tools\run_wash.ps1" -Editor $ue -Mode Boat
& "$tools\run_wash.ps1" -Editor $ue -Mode Bench
& "$tools\run_wash.ps1" -Editor $ue -Mode HideBench
```

- `Depth` runs `-LagoonRun=Check` on the saved 25 cm grid. Expect
  `Lagoon result PASS` and ≤2 cm peak. The wrapper redirects `-UserDir`
  to `Depth/` so the driver's `Saved/WaterLab_v031/25/` does not replace
  old results.
- `Check` samples Flat, Lagoon, Reduced (0.4×), Increased (1.3×),
  Rotated (+35°) and Fast (1.5× frequency, −20°) for 8 s at 30 Hz.
  Look for `WashRun Check result PASS` **and** `Check: PASS` from
  `verify_wash.py`. Recheck a log without launching UE:
  `python -B "$tools\verify_wash.py" "$PWD\Saved\WaterLab_v06A\Check.csv"`.
  Mesh identity: `python -B "$tools\verify_wash.py" --mesh`. The mesh
  check requires wash coverage of the shelf shoreline ends and a
  waterline sample every 0.5 m from Y = −50 to 50.
- `Cases` writes Shore, Overhead and Low stills at t=0, 1.5 and 3.0 s
  for those six seas, plus `Cases.csv`.
- `Film` steps the wave clock at 30 Hz. After 120 warmup frames it
  captures 180 frames, so the movies span t=4.000 s to t=9.967 s.
  `Overhead.mp4`, `Low.mp4`, `Gameplay.mp4` and `Shore.mp4` are
  1280 × 720, 30 fps, 6.000 s. Timing is deterministic, not a benchmark.
- `Boat` runs the v0.4 buoyancy Check on the v0.6A map and writes
  `BoatCheck.csv`. Expect `BoatRun Check result PASS` and `Check: PASS`.
- `Bench` is 1920×1080 Gameplay, 300 warmup and 900 measured frames.
  Read `Wash wall` / `Wash gpu` mean, median and p95 in the log.
  `HideBench` repeats the same timing with the wash hidden. Compare
  those two GPU medians for the shoreline-band cost. Do not treat
  whole-scene time as isolated wash cost. Do not combine `-WashRun`,
  `-BoatRun` and `-LagoonRun`.

If the wash is missing, check that Play is running, `AShallowWash` has
`Bound Meshes` > 0, the wash actor uses `MI_Wash`, and CustomDepth is
available. For failed runs inspect `Saved/Logs/MyProject.log` (under the
redirected user directory for Depth). Check shader errors and build the
latest plugin.

### Regenerate v0.6A only

Use a disposable project copy with `.uproject`, `Config/`, both plugin
sources and the complete `Tools/WaterLab/` folder, **without** existing
`Content/WaterLab_v06A/` packages. Build there and set the variables above
from that copy. Do not clear the original. Earlier generated maps are not
inputs. The open editor must not hold the destination packages.

```powershell
& $ue $project -run=pythonscript "-script=$tools\build_wash.py" `
    '-EnablePlugins=GeometryScripting,PythonScriptPlugin,EditorScriptingUtilities' `
    -AllowCommandletRendering -RenderOffscreen -unattended -nosound -nop4 -NoSplash -stdout -FullStdOutLogOutput
```

Require `Shallow wash built: /Game/WaterLab_v06A/L_WaterLab_v06A`, a clean
commandlet result and 15 packages. If interrupted, restart in a fresh
copy. Run the checks above. Do not run the builder in an interactive
editing session: it saves dirty packages. If the official folder is
already populated, replace `SM_Shelf` and `SM_Wash` in place rather
than deleting the map. Rebuild `M_Wash` / `MI_Wash` in place when the
wash shader changes. The keep-last correction lives in those two
packages. Pre-correction copies are in
`Saved/WaterLab_v06A_preiterate_packages/`.

### v0.5 verification and capture

Use the variables from the build block above and run **sequentially**.
`Depth` needs only the built project. For the other modes put desktop
`python` with NumPy on PATH; `Film` also requires FFmpeg with libx264.
Keep space for 720 raw film PNGs plus the Cases stills. Runs replace
their own outputs under `MyProject/Saved/WaterLab_v05/` (ignored by Git).
Copy evidence elsewhere before repeating a mode if you need to compare
runs. If the interactive editor is open, ignore MCP/HTTP bind errors on
port 8000; `run_shore.ps1` already does that.

```powershell
& "$tools\run_shore.ps1" -Editor $ue -Mode Depth
& "$tools\run_shore.ps1" -Editor $ue -Mode Check
& "$tools\run_shore.ps1" -Editor $ue -Mode Cases
& "$tools\run_shore.ps1" -Editor $ue -Mode Film
& "$tools\run_shore.ps1" -Editor $ue -Mode Boat
& "$tools\run_shore.ps1" -Editor $ue -Mode Bench
```

- `Depth` runs `-LagoonRun=Check` on the saved 25 cm grid. Expect
  `Lagoon result PASS` and ≤2 cm peak. The wrapper redirects `-UserDir`
  to `Depth/` so the driver's `Saved/WaterLab_v031/25/` does not replace
  old results.
- `Check` samples Flat, Lagoon, Reduced (0.4×), Increased (1.3×),
  Rotated (+35°) and Fast (1.5× frequency, −20°) for 8 s at 30 Hz.
  Look for `ShoreRun Check result PASS` **and** `Check: PASS` from
  `verify_shore.py`. Recheck a log without launching UE:
  `python -B "$tools\verify_shore.py" "$PWD\Saved\WaterLab_v05\Check.csv"`.
- `Cases` writes Shore and Overhead stills at t=0, 1.5 and 3.0 s for
  those six seas, plus `Cases.csv`.
- `Film` steps the wave clock at 30 Hz. After 120 warmup frames it
  captures 180 frames, so the movies span t=4.000 s to t=9.967 s.
  `Overhead.mp4`, `Low.mp4`, `Gameplay.mp4` and `Shore.mp4` are
  1280 × 720, 30 fps, 6.000 s. Timing is deterministic, not a benchmark.
- `Boat` runs the v0.4 buoyancy Check on the v0.5 map and writes
  `BoatCheck.csv`. Expect `BoatRun Check result PASS` and `Check: PASS`.
- `Bench` is 1920×1080 Gameplay, 300 warmup and 900 measured frames.
  Read `Shore wall` / `Shore gpu` mean, median and p95 in the log.
  Do not combine `-ShoreRun`, `-BoatRun` and `-LagoonRun`.

If the shoreline is static, check that Play is running, `ALivingShore`
has `Bound Meshes` > 0, and the shelf uses `MI_Shore`. For failed runs
inspect `Saved/Logs/MyProject.log` (under the redirected user directory
for Depth). Check shader errors and build the latest plugin.

### Regenerate v0.5 only

Use a disposable project copy with `.uproject`, `Config/`, both plugin
sources and the complete `Tools/WaterLab/` folder, **without** existing
`Content/WaterLab_v05/` packages. Build there and set the variables above
from that copy. Do not clear the original. Earlier generated maps are not
inputs.

```powershell
& $ue $project -run=pythonscript "-script=$tools\build_shore.py" `
    '-EnablePlugins=GeometryScripting,PythonScriptPlugin,EditorScriptingUtilities' `
    -AllowCommandletRendering -RenderOffscreen -unattended -nosound -nop4 -NoSplash -stdout -FullStdOutLogOutput
```

Require `Living shore built: /Game/WaterLab_v05/L_WaterLab_v05`, a clean
commandlet result and 16 packages. If interrupted, restart in a fresh
copy. Run the checks above. Do not run the builder in an interactive
editing session: it saves dirty packages.

### v0.4 verification and capture

Use the variables from the build block above and run **sequentially**.
`Depth` needs only the built project. For the other modes put desktop
`python` with NumPy on PATH; `Film` also requires FFmpeg with libx264.
Keep space for 541 raw PNGs. Runs replace their own outputs under
`MyProject/Saved/WaterLab_v04/` (ignored by Git). Copy evidence elsewhere
before repeating a mode if you need to compare runs.

```powershell
& "$tools\run_float.ps1" -Editor $ue -Mode Depth
& "$tools\run_float.ps1" -Editor $ue -Mode Check
& "$tools\run_float.ps1" -Editor $ue -Mode Live
& "$tools\run_float.ps1" -Editor $ue -Mode Film
```

- `Depth` runs `-LagoonRun=Check` on the saved 25 cm grid. Expect
  `Lagoon result PASS` and ≤2 cm peak. The wrapper redirects `-UserDir`
  to `Depth/` so the driver's `Saved/WaterLab_v031/25/` does not replace
  old results. Discontinuous phase changes make this unsuitable for judging motion.
- `Check` runs flat, default, sheltered, cross-wave, fast and two alternate
  update rates. Each uses 10 simulation seconds plus 30 held ticks.
  `Live` observes normal game time for ≥10 seconds and ≥900 frames.
  Look for `BoatRun <mode> result PASS` **and** `<mode>: PASS` from the
  Python verifier. Recheck a log without launching UE, for example:
  `python -B "$tools\verify_float.py" "$PWD\Saved\WaterLab_v04\Check.csv"`.
- `Film` steps the wave clock at 30 Hz and observes the moving actor.
  `Crest.mp4`, `Low.mp4` and `Gameplay.mp4` span t=3 to just before 9 s.
  The matching PNGs plus `Overhead.png` show t=5 s. Timing is deterministic,
  not a benchmark. Do not combine `-BoatRun` and `-LagoonRun`. Use one
  floating boat and the original camera tags for this capture driver.

If movement is absent, check simulation is running, the water clock advances,
`Valid Contact` is true and the generated `Boat proxy` was replaced. For
failed runs inspect `Saved/Logs/MyProject.log` (under the redirected user
directory for Depth). Check shader errors and build the latest plugin.

### Regenerate v0.4 only

Use a disposable project copy with `.uproject`, `Config/`, both plugin
sources and the complete `Tools/WaterLab/` folder, **without** existing
`Content/WaterLab_v04/` packages. Build there and set the variables above
from that copy. Do not clear the original. Earlier generated maps are not inputs.

```powershell
& $ue $project -run=pythonscript "-script=$tools\build_float.py" `
    '-EnablePlugins=GeometryScripting,PythonScriptPlugin,EditorScriptingUtilities' `
    -AllowCommandletRendering -RenderOffscreen -unattended -nosound -nop4 -NoSplash -stdout -FullStdOutLogOutput
```

Require `Floating boat built: /Game/WaterLab_v04/L_WaterLab_v04`, a clean
commandlet result and 12 packages. `Blue lagoon built:` alone is an
intermediate save. If interrupted, restart in a fresh copy. Run all four
checks above. Do not run the builder in an interactive editing session:
it redirects generator globals and saves dirty packages.

### v0.3.2 generation and comparisons

For a **rebuild only**, use an isolated copy with both project plugins,
the whole `Tools/WaterLab` folder, `.uproject` and `Config/`. Build as above
and leave the new destination empty. The builder refuses existing packages.

```powershell
& $ue $project -run=pythonscript "-script=$tools\build_blue.py" `
    '-EnablePlugins=GeometryScripting,PythonScriptPlugin,EditorScriptingUtilities' `
    -AllowCommandletRendering -RenderOffscreen -unattended -nosound -nop4 -NoSplash -stdout
```

With the saved level, run only the checks you need, sequentially:

```powershell
& "$tools\run_blue.ps1" -Editor $ue -Mode Check -Grid 25
& "$tools\run_blue.ps1" -Editor $ue -Mode Check -Grid 50
& "$tools\run_blue.ps1" -Editor $ue -Mode Foam -Grid 25
& "$tools\run_blue.ps1" -Editor $ue -Mode Film -Grid 25
python -B "$tools\inspect_blue.py" --movies
```

`run_blue.ps1` redirects the existing driver's `-UserDir` under
`Saved/WaterLab_v032/Runs/` to protect v0.3.1 captures. Use this wrapper,
not a bare `-LagoonRun` command. Selected Gerstner outputs appear in
`Saved/WaterLab_v032/25/` or `50/`. `Check` runs all three shapes and the
same depth checks as v0.3.1. `Foam` sets intensity to 1 on the transient
MID in a separate process using UE's Python plugin. `Film` needs FFmpeg
with libx264 and room for 900 intermediate PNGs.

`inspect_blue.py` compares existing **25 cm** Check outputs from both
versions using desktop NumPy, Pillow and Windows Arial. Run the v0.3.1
Check below first if needed. Omit `--movies` for stills only. With that
flag also provide both versions' Film outputs and FFmpeg with drawtext.

### v0.3.1 comparisons

Run these offscreen `-game`
processes sequentially. Each run replaces its own outputs in
`Saved/WaterLab_v031/25/` or `50/`, not earlier versions' captures.

```powershell
& "$tools\run_lagoon.ps1" -Editor $ue -Mode Check -Grid 25
& "$tools\run_lagoon.ps1" -Editor $ue -Mode Check -Grid 50
& "$tools\run_lagoon.ps1" -Editor $ue -Mode Film -Grid 25
& "$tools\run_lagoon.ps1" -Editor $ue -Mode Bench -Grid 25
& "$tools\run_lagoon.ps1" -Editor $ue -Mode Bench -Grid 50
# Optional desktop Python with numpy and Pillow; run after both Check runs:
python -B "$tools\inspect_lagoon.py"
```

- `Check`: allow up to 180 s for water depth on a cold shader cache.
  Requires `Lagoon result PASS`, 3,969 samples per phase, peak ≤2 cm and
  fresh PNGs. Each mode outputs the four cameras, Probes and ripple-free
  WorldNormal at 1600 × 900, t = 1.97 s. `inspect_lagoon.py` assumes the
  shipped camera and profile; update its independent constants if those change.
- `Film`: 900 PNGs plus six full 1280 × 720 clips, 150 frames each, and
  `Compare_Crest.mp4` / `Compare_Low.mp4` with aligned crops stacked in
  shape order. Each view starts at zero, 30 simulation steps/s. Keep 2 GB
  free. Requires FFmpeg on PATH with libx264, drawtext and Windows Arial.
- `Bench`: 1920 × 1080 Gameplay; each shape has 300 warm-up and 900
  measured frames. Check whole-frame timings in the console or project log.

### Regenerate the v0.3.1 packages only

Use an isolated copy containing `.uproject`, `Config/`, both project plugin
sources and `Tools/WaterLab/`. Build the editor target there first. The
generator refuses a populated destination. Never remove a reference map.

```powershell
$flags = '-RenderOffscreen','-unattended','-nosound','-nop4','-NoSplash','-stdout'
& $ue $project -run=pythonscript "-script=$tools\build_lagoon.py" `
    '-EnablePlugins=GeometryScripting,PythonScriptPlugin,EditorScriptingUtilities' `
    -AllowCommandletRendering @flags
```

Run both `Check` commands after generation. No external art, Water Body
plugin, Python packages or FFmpeg are needed to generate the Unreal assets.

### Earlier v0.3 capture workflow

```powershell
& "$tools\run_waves.ps1" -Editor $ue -Mode Check -Grid 25
& "$tools\run_waves.ps1" -Editor $ue -Mode Check -Grid 50
& "$tools\run_waves.ps1" -Editor $ue -Mode Bench -Grid 25
& "$tools\run_waves.ps1" -Editor $ue -Mode Bench -Grid 50
& "$tools\run_waves.ps1" -Editor $ue -Mode Film -Grid 25
```

- `Check`: depth sweep and `Gameplay`, `Low`, `Overhead`, `Probes` PNGs at
  1600 × 900 at t = 1.97 s in `Saved/WaterLab_v03/25/` or `50/`. The console must report
  3,969 samples at each of six phases, peak ≤ 2 cm and `WaterLab result PASS`.
  All modes wait for valid water depth. If the 120 s timeout fires on a cold
  shader cache, check the log for shader errors and allow compilation to finish
  in the editor before closing it and rerunning.
- `Bench`: 1920 × 1080, Gameplay, 300 warm-up frames then 900 measured.
  Read wall/GPU statistics in the console or `Saved/Logs/MyProject.log`.
  For a repeat comparison run 25, 50, 50, 25 with other GPU work idle.
- `Film`: 150 PNGs per view and two 1280 × 720 MP4s, Gameplay and Low.
  The simulation advances 1/30 s per saved frame; these are not timing tests.
  Requires FFmpeg with libx264 on PATH for encoding only. Output is replaced
  on the next run of the same mode/grid. Keep several hundred MB free.

## Regenerate the v0.3 packages only

The builder refuses a populated destination. In an **isolated copy** of
`MyProject` with `.uproject`, `Config/`, `Tools/WaterLab/` and the plugin
source, build the module as above, then run:

```powershell
$flags = '-RenderOffscreen','-unattended','-nosound','-nop4','-NoSplash','-stdout'
& $ue $project -run=pythonscript "-script=$tools\build_lab.py" `
    '-EnablePlugins=GeometryScripting,PythonScriptPlugin,EditorScriptingUtilities' `
    -AllowCommandletRendering @flags
```

Run `Check` after building. Never clear a baseline for regeneration.
For the v0.2 or v0.1 generator use separate checkouts of `423f898` or
`8127033`. The older `-ExecutePythonScript=$tools\capture_lab.py` editor
workflow still targets v0.2 (`-WaterLabBaseline` selects v0.1), optionally
with `-WaterLabMotion`. It does not run the v0.3 verification harness.

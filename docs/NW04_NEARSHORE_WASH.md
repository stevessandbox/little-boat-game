# NW04 — Native Ocean Nearshore Wash

NW04 is an isolated Unreal Engine 5.9 nearshore experiment. It asks
whether a lightweight beach-wash representation can sit on the native
Water ocean and show waves arriving, a thinning sheet washing inland,
retreat, residual wet sand, and a readable join with that ocean.

It does not replace Unreal's native ocean. It does not replace native
Water queries. It is not a general-purpose fluid solver.

## Isolation

Git was on `master` at `d552c71` (`Native Shoreline Test Environment`)
when NW04 began. NW03 had already written
[NW03 nearshore architecture](NW03_NEARSHORE_ARCHITECTURE_RESEARCH.md)
as an untracked research document.

The experiment lives beside NW01 and NW02:

- `MyProject/Content/NativeWaterLab/L_NW04_NearshoreWash`
- NW04 materials, waves, beach mesh and wash-sheet mesh in the same folder
- `MyProject/Plugins/NativeWaterLab/`
- `MyProject/Tools/NativeWaterLab/` NW04 scripts
- `docs/NW04_NEARSHORE_WASH.md`
- `docs/nw04/` review stills

`MyProject/MyProject.uproject` now enables the project plugin
`NativeWaterLab` as well as engine **Water**. Water Advanced, Niagara
Fluids and a separate Buoyancy plugin remain disabled.

NW01 and NW02 maps, materials, waves and review captures were left in
place. WaterLab maps, wash systems and plugins were not modified.

The saved map opens in UE 5.9 with Water and NativeWaterLab enabled.
Python tools rebuild, capture and diagnose the scene. They are not
required to play `L_NW04_NearshoreWash`.

## Documentation discrepancies found before implementation

These records were already out of date relative to the repository.
NW04 later updated the engineering notes, roadmap and NativeWaterLab
README only where this milestone was verified.

- `docs/WATER_AND_WORLD_IMPLEMENTATION_ROADMAP.md` still handed over at
  WaterLab v0.6A. The NW02 pointer said NW03 had not started.
- `MyProject/Tools/WaterLab/README.md` still opens with v0.6A as the
  review map.
- `docs/ENGINEERING_NOTES.md` still said NW02 does not start NW03.
- `MyProject/Tools/NativeWaterLab/README.md` still described only NW01
  and NW02.
- `docs/NW03_NEARSHORE_ARCHITECTURE_RESEARCH.md` recorded that NW04 had
  not started, and that the project enabled only Modeling Tools and
  Water. That was true when NW03 stopped.
- `docs/NW02_SHORELINE.md` still said NW03 had not started.

WaterLab history was left unchanged.

## Architecture

NW03 recommended this split, and NW04 follows it:

1. Native `WaterBodyOcean` remains the connected offshore ocean.
2. Native Gerstner waves provide timing, phase, direction and height.
3. A small custom nearshore actor, `ANearshoreWash`, handles beach wash
   and retreat.
4. Terrain wetness is driven by that nearshore state.
5. Foam and splash remain separate later visual work. NW04 does not add
   them.

The wash is a one-dimensional alongshore moving front on one straight
beach. Each 12 cm column stores a waterline Y and a wash-front Y. A
separate wetness grid stores residual sand wetness. The representation
does not conserve water volume.

Beauty wash is painted on the sand material. A separate translucent
sheet mesh still exists in the map, but the wash actor hides it. A
raised sheet was depth-rejected at the grazing waterline and left a
sand gap; disabling depth test closed the join and then drew a second
water surface over the ocean. Painting the film on the sand keeps one
connected shoreline.

## Beach setup

Map: `/Game/NativeWaterLab/L_NW04_NearshoreWash`

The beach is a generated heightfield mesh:

| Quantity | Value |
| --- | --- |
| Shore Y | -36 m |
| Inland slope | 0.065 |
| Land extent | X ±40 m, north to 36 m |
| Mesh spacing | 0.5 m |
| Waterline height | 0.00 m |
| Origin plateau | 2.40 m |
| Offshore sample at Y=-44 m | -1.24 m |
| Inland sample at Y=-26 m | 0.65 m |
| Seabed | 700 m plane at Z=-8 m |

The ocean spline is a four-point rectangle around the island, with
linear points. Curve tangents on that rectangle had bulged the native
hole about 9 m seaward. Linear points keep the south midpoint at
Y=-36 m. `ShapeDilation` is 256 cm. `TargetWaveMaskDepth` is 2048 cm.

Waves come from `GW_NW04_Shore`, a duplicate of `GW_NW01_Boat`. Ocean
colour comes from `MI_NW04_Ocean` and `MI_NW04_Ocean_LOD`, duplicates of
the NW01 instances.

Fixed cameras:

| Camera | Location (m) | Pitch | Yaw | FOV |
| --- | --- | --- | --- | --- |
| Overview | (0, -78, 28) | -22 | 90 | 58 |
| LowBeach | (0, -54, 3.2) | -14 | 90 | 54 |
| ShoreClose | (0, -46, 2.4) | -12 | 90 | 48 |
| WashSide | (20, -30, 3.2) | -12 | 202 | 48 |
| TopDown | (0, -32, 22) | -89 | 90 | 50 |

`LowBeach` is the play camera.

## Native wave coupling

`ANearshoreWash` finds the first `AWaterBodyOcean` in the world and
reads `UWaterSubsystem::GetWaterTimeSeconds()`. Captures override that
clock with `r.Water.OverrideWavesTime`. There is no second wave clock.

Wave height uses the ocean body's own waves:

- `UWaterWavesBase::GetSimpleWaveHeightAtPosition`
- `GerstnerWaveEvaluation::GetWaveAttenuationFactor`

Incoming energy is sampled 10 m offshore, at Y = shore Y - 1000 cm.
Nearshore attenuation at `TargetWaveMaskDepth` 2048 cm flattens waves
at the waterline, so a shoreline sample would not drive a visible wash.
The waterline itself still uses the local ocean surface against the
analytic beach height.

Wave speed is the finite difference of that offshore height over
0.05 s. Dominant direction is the amplitude-weighted Gerstner
direction. On this fixture it is about `(0.96, 0.29)`, mostly
alongshore `+X`. That is why the wash front scallops along the beach
instead of advancing as one straight band.

Approximations:

- Terrain height is the same analytic slope used to build the beach
  mesh, not a physics trace.
- Incoming energy is an offshore Gerstner sample, not a full
  shallow-water transform.
- Run-up distance is `RunupGain * max(wave height, 0) / slope`, plus a
  small push from positive wave speed.
- The front chases that target with separate advance and drain speeds.

Default tuning:

| Parameter | Value |
| --- | --- |
| RunupGain | 1.85 |
| AdvanceCmPerSec | 280 |
| DrainCmPerSec | 110 |
| DryTauSeconds | 5.5 |
| MinFilmCm | 28 |

The 28 cm minimum film keeps a thin connected wash at the waterline
when many columns would otherwise close completely. Without it, a
retreat frame broke into detached lobes.

## Wash movement

Each column:

1. Finds the instantaneous waterline from ocean surface versus terrain.
2. Builds an inland target from offshore wave height and speed.
3. Smooths waterline and target alongshore.
4. Moves the front toward the target, faster inland than during drain.
5. Keeps the front at least 28 cm inland of the waterline.

The sand material then paints a film between waterline and front. The
film is stronger near the ocean and thins toward the leading edge.
Side fades keep the wash from ending as a hard rectangle.

Diagnostic history from `diag_nw04.txt`:

| Time (s) | Mean line Y (cm) | Mean front Y (cm) | Offshore wave height (cm) |
| --- | --- | --- | --- |
| 0.00 | -3594.5 | -3566.5 | -0.64 |
| 0.80 | -3597.4 | -3495.6 | 2.38 |
| 1.60 | -3598.4 | -3498.5 | 0.83 |
| 2.40 | -3597.4 | -3539.4 | -2.14 |
| 3.20 | -3596.5 | -3548.9 | -1.19 |
| 4.00 | -3597.5 | -3509.7 | 2.10 |
| 5.60 | -3597.3 | -3522.3 | -1.93 |
| 7.20 | -3597.2 | -3493.0 | 1.69 |

The mean front advances about 1.0 m inland by t=0.80, retreats by
t=3.20, and advances again by t=4.00 and t=7.20. Positive offshore
wave height lines up with inland advance. Water time matches the
override clock.

## Wetness

Wetness is a separate grid, not the visible film.

- Sand under the current wash is set wet.
- A 36 cm fringe ahead of the front can take edge wetness.
- Elsewhere wetness decays with time constant 5.5 s.
- Dry sand outside the wash domain stays dry.

The sand colour lerps toward `DryColour * WetTint`. Wet roughness falls
from 0.88 to 0.48. The change is intentionally subtle.

On the TopDown centre column, inland pixels that were dry at t=0.80
are darker after the first wash, then slowly lighten through t=3.20,
t=4.00 and t=7.20 while remaining darker than the dry inland sand.
ShoreClose dry-sand pixels higher on the beach stay unchanged through
the cycle.

## Materials and meshes

| Asset | Role |
| --- | --- |
| `SM_NW04_Beach` | Sandy beach heightfield |
| `SM_NW04_WashSheet` | Hidden sheet mesh, kept for the actor bind |
| `M_NW04_Sand` | Dry/wet sand plus beauty wash film |
| `M_NW04_WashSheet` | Unused beauty path; still bound and hidden |
| `M_NW04_Seabed` | Seabed plane |
| `MI_NW04_Ocean` / `MI_NW04_Ocean_LOD` | Native ocean instances |
| `GW_NW04_Shore` | Native Gerstner waves |

The wash state texture is `PF_FloatRGBA`:

- R: front Y in cm
- G: waterline Y in cm
- B: wetness
- A: cover

The sand shader samples that texture, rebuilds a soft film from
waterline, front, join and leading-edge fades, and paints turquoise
over wet or dry sand. Join fade starts 90 cm seaward of the waterline
so the film meets the native ocean. Leading-edge fade is 36 cm.

## Diagnostics

`ANearshoreWash` debug modes, also available as `SetDebugMode`:

| Mode | View |
| --- | --- |
| 0 | Beauty |
| 1 | Native ocean waterline |
| 2 | Current wash extent |
| 3 | Wash leading edge |
| 4 | Retreating wet region inland of the front |
| 5 | Wetness intensity |
| 6 | Beach eligibility inland of the waterline |

Other controls:

- `ResetWash`
- `StepWash`
- `ResimulateToTime`
- `SetSheetAmount`
- `DumpProfile` writes `Saved/NativeWaterLab_NW04/front_profile.csv`
- `-NW04HideWash` zeros sheet and wetness amounts
- `-NW04DisableWash` stops wash ticking and hides the wash, used by
  the ocean-only bench

Captures resimulate from t=0 so each still is repeatable.

## Visual results

Official captures:
`MyProject/Saved/NativeWaterLab_NW04/captures/`

Review stills:
`docs/nw04/`

ShoreClose cycle:

- t=0.00: thin connected film at the native waterline
- t=0.80: wash advanced inland, leading edge thinner, join intact
- t=2.40 and t=3.20: wash retreated, darker wet sand left behind
- t=4.00 and t=7.20: wash advanced again

TopDown shows the same advance and retreat as a continuous scalloped
front, not a detached rectangle. WashSide shows the film lying on the
sand and remaining connected to the ocean. LowBeach and Overview show
the native ocean still rendering and animating, with the wash confined
to the south beach.

The wash reads as a pale turquoise film. It is lighter than the native
ocean, but it stays joined to that ocean and does not appear as a
second detached water body.

Debug stills at t=2.40 show the waterline, wash extent, leading edge,
retreating wet band, wetness and eligibility. Debug 2 on TopDown is
blockier than beauty because it thresholds cover. Debug 5 is a broad
blue band at t=2.40 because the recently washed sand is still wet.
Debug 6 is nearly uniform green on this constant-slope beach.

## Performance

Measured on AMD Ryzen 7 7700X and NVIDIA GeForce RTX 4080, DX12/SM6,
1920×1080, screen percentage 100, VSync off, LowBeach camera.

Wash enabled CSV:
`MyProject/Saved/NativeWaterLab_NW04/bench/UserDir/Saved/Profiling/CSV/Profile(20261225_203039).csv`

Wash enabled summary:
`MyProject/Saved/NativeWaterLab_NW04/bench/bench_summary.txt`

Ocean-only CSV, wash disabled:
`MyProject/Saved/NativeWaterLab_NW04/bench_ocean/UserDir/Saved/Profiling/CSV/Profile(20261225_203511).csv`

Ocean-only summary:
`MyProject/Saved/NativeWaterLab_NW04/bench_ocean/bench_summary.txt`

Stable window: 270 frames after skipping 30 warmup frames.

| Metric | Wash enabled | Ocean only | Median difference |
| --- | --- | --- | --- |
| Frame time | avg 9.790 ms, p50 6.098 ms, p95 27.599 ms | avg 5.935 ms, p50 4.925 ms, p95 11.226 ms | +1.173 ms |
| Game thread | avg 5.742 ms, p50 5.652 ms, p95 6.681 ms | avg 2.279 ms, p50 2.115 ms, p95 3.491 ms | +3.537 ms |
| GPU | avg 8.320 ms, p50 6.329 ms, p95 13.650 ms | avg 5.182 ms, p50 4.714 ms, p95 5.896 ms | +1.615 ms |
| TickActors | avg 3.323 ms, p50 3.292 ms | avg 0.113 ms, p50 0.092 ms | +3.200 ms |
| Draw calls | p50 69 | p50 69 | 0 |

Editor `StepWash` over 90 frames at 30 Hz:
`MyProject/Saved/NativeWaterLab_NW04/wash_update_ms.txt`

- reported avg 2.403 ms, p50 2.374 ms, p95 2.673 ms

The wash grid is 667 by 234 cells at 12 cm. Wetness updates the whole
wash rectangle every step. That is acceptable for one beach on this
machine. Distant beaches should later skip updates or use a cheaper
representation.

Both benches contain hitch frames, and the wash-enabled run has more
of them. Median times are the stabler comparison. These numbers
describe this RTX 4080 fixture only. They are not a lower-end hardware
claim.

## Known limitations

- One straight beach only. No inlet, rock, curve or second beach.
- No overtopping, foam or splash.
- Wash colour is paler than the native ocean.
- A 28 cm minimum film remains at full retreat so the join does not
  break into lobes.
- Incoming energy is sampled offshore because native attenuation
  flattens shoreline waves.
- Terrain height is analytic, matching this generated beach.
- The hidden sheet mesh remains in the map.
- Debug eligibility is almost uniform on this constant slope.
- Native Water queries and buoyancy were not changed or remeasured.
- Full editor rebuild of the whole project still fails in historical
  WaterLabLagoon unity files. NW04 compiles `-Module=NativeWaterLab`
  only. WaterLab was not modified to fix that.

## How to open and reproduce

1. Open `MyProject/MyProject.uproject` in Unreal Engine 5.9.
2. Confirm Water and NativeWaterLab are enabled.
3. Open **Content → NativeWaterLab → L_NW04_NearshoreWash**.
4. Play, or pilot `Overview`, `LowBeach`, `ShoreClose`, `WashSide`
   and `TopDown`.

```powershell
$tools = 'D:\GitHubRepos\little-boat-game\MyProject\Tools\NativeWaterLab'
& "$tools\run_nw04.ps1" -Mode Build
& "$tools\run_nw04.ps1" -Mode Capture
& "$tools\run_nw04.ps1" -Mode Diag
& "$tools\run_nw04.ps1" -Mode Bench
& "$tools\run_nw04.ps1" -Mode BenchOcean
```

`Build` deletes only the previous NW04 map if it already exists. It
does not delete NW01, NW02 or WaterLab assets.

Compile the wash plugin with:

```powershell
& 'D:\UnrealEngine\UE_5.9\Engine\Build\BatchFiles\Build.bat' UnrealEditor Win64 Development -Project='D:\GitHubRepos\little-boat-game\MyProject\MyProject.uproject' -Module=NativeWaterLab -WaitMutex
```

## Stop

NW04 stops here for review. The native ocean remains the offshore
water. One sandy beach now shows a Gerstner-timed wash that advances,
thins, retreats and leaves drying wet sand. NW05, boats, Water
Advanced, Niagara Fluids, inlets, rocks and overtopping have not
started.

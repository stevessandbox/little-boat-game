# Water lab

The preferred visual water reference is
**Content → WaterLab_v07Terrain → L_WaterLab_v07Terrain**.

That map is the custom Gerstner lagoon with terrain-contact
shading. Open it explicitly in UE 5.9. Press **Play** or
**Simulate**. The saved map does not need regeneration.
`WaterLabLagoon` and `WaterLabWaves` must load; both plugins
are enabled by default. Engine `Water` is enabled in
`MyProject.uproject`.

The startup map remains `/Engine/Maps/Templates/OpenWorld`.

## Current maps

These folders exist under `MyProject/Content/`:

| Folder | Role |
| --- | --- |
| `WaterLab_v07Terrain` | Preferred visual reference |
| `WaterLab_v08LivingCoast` | Isolated v08 shoreline refinement |
| `WaterLab_v081SimpleBeach` | Isolated simple-beach comparison |
| `WaterLab_v083ShallowWaves` | Isolated shallow-wave investigation |
| `WaterLab_v084TerrainBoundary` | Isolated terrain-boundary investigation |
| `WaterLab_v085HybridWater` | Isolated hybrid query and buoyancy experiment |
| `WaterLab_v086VanillaWater` | Isolated native Water baseline |
| `WaterLab_v087NativeWaterReview` | Isolated native shoreline and buoyancy review |
| `WaterLab_v088NativeWaterArt` | Isolated native artistic tuning |

v08.2 is a diagnostic report on v08.1. It has no separate map.

None of the isolated maps replace v07Terrain. v08.8 has not
been promoted.

Protected comparison maps used by the later native reviews
are v07Terrain, v08.1, v08.4, v08.5, v08.6 and v08.7.
v08LivingCoast and v08.3 also remain on disk as isolated
experiments.

## v07Terrain reference

v07Terrain owns its own packages, including `M_Water`,
`MI_Lagoon`, `M_Coast`, `M_ContactSand`, `MI_ContactSand`,
`M_ContactRock`, `MI_ContactRock`, `SM_Shelf`, `SM_Rock`,
`SM_Boat`, `SM_WaterGrid_25` and `SM_WaterGrid_50`.

- Select **Contact | Terrain shoreline**. `Water` must point
  at **Water | Blue lagoon**. `Shore Material` is
  `WaterLab_v07Terrain/MI_ContactSand` and `Rock Material` is
  `MI_ContactRock`. The actor copies the published lagoon
  state onto those materials. The lagoon water material is
  unchanged.
- Useful scalars: `ContactAmount`, `WashReachCm`,
  `Irregularity`, `GentleSlope` and `SteepSlope`.
  `ContactAmount` defaults to 1. Set it to 0 to hide the
  contact treatment. `WashReachCm` defaults to 28.
  `GentleSlope` defaults to 0.22 and `SteepSlope` defaults
  to 0.70.
- Review cameras include **Gameplay**, **Overhead**,
  **BeachClose**, **SteepClose**, **RockClose**,
  **InletClose** and **LakeClose**. Additional overhead
  cameras exist on the saved map.
- The Gerstner water still propagates through land and is
  clipped by terrain. The contact materials classify and
  shade the intersection.

The original boat is `SM_Boat`. `coast.boat()` defines that
geometry. `build_lab.bake()` writes one combined Static Mesh
through Geometry Script. That generator is historical
WaterLab content. It is not a boat factory.

```powershell
$tools = 'D:\GitHubRepos\little-boat-game\MyProject\Tools\WaterLab'
$ue = 'D:\UnrealEngine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
& "$tools\run_terrain.ps1" -Editor $ue -Mode Capture
& "$tools\run_terrain.ps1" -Editor $ue -Mode HideCapture
& "$tools\run_terrain.ps1" -Editor $ue -Mode Play
& "$tools\run_terrain.ps1" -Editor $ue -Mode HidePlay
```

`Capture` writes `Saved/WaterLab_v07Terrain_review/`.
`HideCapture` writes `Saved/WaterLab_v07Terrain_hide/`.
Material rebuild is a `build_terrain.py` path gated by
`-TerrainRebuildMaterial`. `run_terrain.ps1` has no
RebuildMaterial mode. The generator refuses a populated
`WaterLab_v07Terrain` folder.

Required generator modules: `build_terrain.py`,
`terrain_lab.py`, `coast.py`, `build_lab.py`,
`build_lagoon.py` and `build_blue.py`.

See [terrain-contact notes](../../../docs/ENGINEERING_NOTES.md#terrain-aware-contact-prototype-ue-590-2026-12-25).

## Isolated custom-lagoon experiments

v08 living coast:
[notes](../../../docs/WATERLAB_V08_LIVING_COAST.md)

```powershell
$tools = 'D:\GitHubRepos\little-boat-game\MyProject\Tools\WaterLab'
$ue = 'D:\UnrealEngine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
& "$tools\run_living_coast.ps1" -Editor $ue -Mode Capture
& "$tools\run_living_coast.ps1" -Editor $ue -Mode Play
```

v08.1 simple beach:
[notes](../../../docs/WATERLAB_V081_SIMPLE_BEACH.md)

```powershell
& "$tools\run_simple_beach.ps1" -Editor $ue -Mode Capture
& "$tools\run_simple_beach.ps1" -Editor $ue -Mode Play
```

On v08.1 the sand uses `M_Coast`. Rock contact stays on
`MI_ContactRock`.

v08.3 shallow waves:
[notes](../../../docs/WATERLAB_V083_SHALLOW_WAVES.md)

```powershell
& "$tools\run_shallow_waves.ps1" -Editor $ue -Mode Capture
& "$tools\run_shallow_waves.ps1" -Editor $ue -Mode PlayA
```

v08.4 terrain boundary:
[notes](../../../docs/WATERLAB_V084_TERRAIN_BOUNDARY.md)

```powershell
& "$tools\run_terrain_boundary.ps1" -Editor $ue -Mode CaptureClip
& "$tools\run_terrain_boundary.ps1" -Editor $ue -Mode Play
```

v08.5 hybrid water:
[notes](../../../docs/WATERLAB_V085_HYBRID_WATER.md)

```powershell
& "$tools\run_hybrid_water.ps1" -Editor $ue -Mode Play
```

Each generator refuses a populated destination folder and
does not write v07Terrain.

## Native Water experiments

v08.6 vanilla baseline:
**Content → WaterLab_v086VanillaWater → L_WaterLab_v086VanillaWater**.
Untouched UE 5.9 Water on an isolated island.
[notes](../../../docs/WATERLAB_V086_VANILLA_WATER.md)

```powershell
& "$tools\run_vanilla_water.ps1" -Editor $ue -Mode Dump
& "$tools\run_vanilla_water.ps1" -Editor $ue -Mode Play
```

v08.7 native shoreline and buoyancy review:
**Content → WaterLab_v087NativeWaterReview → L_WaterLab_v087NativeWaterReview**.
Standard Water shoreline configuration and native
`UBuoyancyComponent` on a simple hull.
[notes](../../../docs/WATERLAB_V087_NATIVE_WATER_REVIEW.md)

```powershell
& "$tools\run_native_water_review.ps1" -Editor $ue -Mode Dump
& "$tools\run_native_water_review.ps1" -Editor $ue -Mode Play
```

Play captures: `capture_native_play.ps1`.

v08.8 native artistic tuning:
**Content → WaterLab_v088NativeWaterArt → L_WaterLab_v088NativeWaterArt**.
Duplicated native material instances and Gerstner assets on
a copy of the v08.7 island. The current map uses **Art B**:
richer turquoise-to-blue colour, softer specular, quieter
foam, gentler ocean rolls and a calmer lake. Art A was a
more muted first pass. v08.8 is isolated and not promoted.
[notes](../../../docs/WATERLAB_V088_NATIVE_WATER_ART.md)

```powershell
& "$tools\run_native_water_art.ps1" -Editor $ue -Mode Dump088
& "$tools\run_native_water_art.ps1" -Editor $ue -Mode Play
```

Play captures: `capture_native_art_play.ps1`.

Native Water maps do not need `WaterLabLagoon` to open.
They use the engine Water plugin.

## Retired maps

Earlier WaterLab maps, NativeWaterLab and SW01 were retired
on 2026-12-26. Their findings are in
[water experiment history](../../../docs/WATER_EXPERIMENT_HISTORY.md).
Do not regenerate retired maps over v07Terrain.

## Build

From `MyProject`, build the editor target before
regenerating:

```powershell
& 'D:\UnrealEngine\UE_5.9\Engine\Build\BatchFiles\Build.bat' UnrealEditor Win64 Development -Project='D:\GitHubRepos\little-boat-game\MyProject\MyProject.uproject' -WaitMutex
```

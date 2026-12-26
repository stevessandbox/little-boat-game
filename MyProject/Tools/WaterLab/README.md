# Water lab

The preferred water reference is
**Content → WaterLab_v07Terrain → L_WaterLab_v07Terrain**.

An isolated shoreline refinement is
**Content → WaterLab_v08LivingCoast → L_WaterLab_v08LivingCoast**.
That map is a review prototype. It does not replace v07Terrain.
See [living coast notes](../../../docs/WATERLAB_V08_LIVING_COAST.md).

An isolated follow-up that removes the custom beach wash is
**Content → WaterLab_v081SimpleBeach → L_WaterLab_v081SimpleBeach**.
That map is a comparison prototype against v08. It does not replace
v07Terrain or v08LivingCoast.
See [simple beach notes](../../../docs/WATERLAB_V081_SIMPLE_BEACH.md).

An isolated shallow-wave investigation is
**Content → WaterLab_v083ShallowWaves → L_WaterLab_v083ShallowWaves**.
That map is a review prototype. It does not replace v07Terrain,
v08LivingCoast or v08.1SimpleBeach.
See [shallow wave notes](../../../docs/WATERLAB_V083_SHALLOW_WAVES.md).

An isolated terrain-boundary investigation is
**Content → WaterLab_v084TerrainBoundary → L_WaterLab_v084TerrainBoundary**.
That map is a review prototype. It does not replace v07Terrain,
v08LivingCoast, v08.1SimpleBeach or v08.3ShallowWaves.
See [terrain boundary notes](../../../docs/WATERLAB_V084_TERRAIN_BOUNDARY.md).

An isolated hybrid-water investigation is
**Content → WaterLab_v085HybridWater → L_WaterLab_v085HybridWater**.
That map is a review prototype. It does not replace v07Terrain,
v08.1SimpleBeach or v08.4TerrainBoundary.
See [hybrid water notes](../../../docs/WATERLAB_V085_HYBRID_WATER.md).

An isolated vanilla UE Water baseline is
**Content → WaterLab_v086VanillaWater → L_WaterLab_v086VanillaWater**.
That map records the untouched UE 5.9 Water system. It does not
replace v07Terrain or the later custom experiments.
See [vanilla water notes](../../../docs/WATERLAB_V086_VANILLA_WATER.md).

An isolated native Water shoreline and buoyancy review is
**Content → WaterLab_v087NativeWaterReview → L_WaterLab_v087NativeWaterReview**.
That map tests standard Water shoreline configuration and native
`UBuoyancyComponent` on a simple hull. It does not replace
v07Terrain or the v08.6 baseline.
See [native water review notes](../../../docs/WATERLAB_V087_NATIVE_WATER_REVIEW.md).

An isolated native Water artistic tuning experiment is
**Content → WaterLab_v088NativeWaterArt → L_WaterLab_v088NativeWaterArt**.
That map retunes duplicated native material instances and
Gerstner assets on a copy of the v08.7 island. It does not
replace v07Terrain or the v08.7 review.
See [native water art notes](../../../docs/WATERLAB_V088_NATIVE_WATER_ART.md).

Open the preferred v07Terrain map explicitly in UE 5.9. Press **Play**
or **Simulate**. The saved map does not need regeneration.
`WaterLabLagoon` and `WaterLabWaves` must load; both plugins are
enabled by default. Open the v08 or v08.1 map the same way when
reviewing those prototypes.

Earlier WaterLab maps, NativeWaterLab and SW01 were retired on
2026-12-26. Their findings are in
[water experiment history](../../../docs/WATER_EXPERIMENT_HISTORY.md).
Do not regenerate retired maps over v07Terrain.

## Terrain-contact reference

- Select **Contact | Terrain shoreline**. `Water` must point at
  **Water | Blue lagoon**. `Shore Material` is
  `WaterLab_v07Terrain/MI_ContactSand` and `Rock Material` is
  `MI_ContactRock`. The actor copies the published lagoon state onto
  those materials. The lagoon water material is unchanged.
- Useful scalars: `ContactAmount`, `WashReachCm`, `Irregularity`,
  `GentleSlope` and `SteepSlope`. `ContactAmount` defaults to 1. Set
  it to 0 to hide the contact treatment. `WashReachCm` defaults to 28.
  `GentleSlope` defaults to 0.22 and `SteepSlope` defaults to 0.70.
- Review cameras: **Gameplay**, **Overhead**, **BeachClose**,
  **SteepClose**, **RockClose**, **InletClose** and **LakeClose**.
  The Gerstner water still propagates through land and is clipped by
  terrain. The contact materials only classify and shade the
  intersection.

```powershell
$tools = 'D:\GitHubRepos\little-boat-game\MyProject\Tools\WaterLab'
$ue = 'D:\UnrealEngine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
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

Required generator modules: `build_terrain.py`, `terrain_lab.py`,
`coast.py`, `build_lab.py`, `build_lagoon.py` and `build_blue.py`.

See [terrain-contact notes](../../../docs/ENGINEERING_NOTES.md#terrain-aware-contact-prototype-ue-590-2026-12-25).

## Living coast prototype

```powershell
$tools = 'D:\GitHubRepos\little-boat-game\MyProject\Tools\WaterLab'
$ue = 'D:\UnrealEngine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
& "$tools\run_living_coast.ps1" -Editor $ue -Mode Capture
& "$tools\run_living_coast.ps1" -Editor $ue -Mode Motion
& "$tools\run_living_coast.ps1" -Editor $ue -Mode Play
```

`Capture` writes `Saved/WaterLab_v08LivingCoast/after/`.
`CaptureBaseline` writes `Saved/WaterLab_v08LivingCoast/baseline/`.
Rebuild only the v08 contact materials with `-Mode RebuildMaterial`.
The generator refuses a populated `WaterLab_v08LivingCoast` folder
and never writes `WaterLab_v07Terrain`.

## Simple beach prototype

```powershell
$tools = 'D:\GitHubRepos\little-boat-game\MyProject\Tools\WaterLab'
$ue = 'D:\UnrealEngine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
& "$tools\run_simple_beach.ps1" -Editor $ue -Mode CaptureV08
& "$tools\run_simple_beach.ps1" -Editor $ue -Mode Capture
& "$tools\run_simple_beach.ps1" -Editor $ue -Mode MotionV08
& "$tools\run_simple_beach.ps1" -Editor $ue -Mode Motion
& "$tools\run_simple_beach.ps1" -Editor $ue -Mode PlayV08
& "$tools\run_simple_beach.ps1" -Editor $ue -Mode Play
```

`Capture` writes `Saved/WaterLab_v081SimpleBeach/v081/`.
`CaptureV08` writes `Saved/WaterLab_v081SimpleBeach/v08/`.
The generator refuses a populated `WaterLab_v081SimpleBeach` folder
and never writes `WaterLab_v07Terrain` or `WaterLab_v08LivingCoast`.
On this map the sand uses `M_Coast`. Rock contact stays on
`MI_ContactRock`. `Shore Material` is unset.

## Shallow-wave investigation

```powershell
$tools = 'D:\GitHubRepos\little-boat-game\MyProject\Tools\WaterLab'
$ue = 'D:\UnrealEngine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
& "$tools\run_shallow_waves.ps1" -Editor $ue -Mode Capture
& "$tools\run_shallow_waves.ps1" -Editor $ue -Mode Motion
& "$tools\run_shallow_waves.ps1" -Editor $ue -Mode PlayA
& "$tools\run_shallow_waves.ps1" -Editor $ue -Mode PlayD
```

`Capture` writes `MyProject/Saved/WaterLab_v083ShallowWaves/`. The
generator refuses a populated `WaterLab_v083ShallowWaves` folder
and never writes the v07, v08 or v08.1 reference maps. Rebuild
only the isolated water material with `-Mode RebuildMaterial`.
Shoal scalars default to 0. PlayD passes `-ShoalV=0.85 -ShoalH=0.70`.

```powershell
$tools = 'D:\GitHubRepos\little-boat-game\MyProject\Tools\WaterLab'
$ue = 'D:\UnrealEngine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
& "$tools\run_terrain_boundary.ps1" -Editor $ue -Mode CaptureClip
& "$tools\run_terrain_boundary.ps1" -Editor $ue -Mode Play
```

`CaptureClip` writes `MyProject/Saved/WaterLab_v084TerrainBoundary/`.
The generator refuses a populated `WaterLab_v084TerrainBoundary`
folder and never writes the v07, v08, v08.1 or v08.3 reference
maps. Rebuild only the isolated water material with
`-Mode RebuildMaterial`.

## Hybrid water investigation

```powershell
$tools = 'D:\GitHubRepos\little-boat-game\MyProject\Tools\WaterLab'
$ue = 'D:\UnrealEngine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
& "$tools\run_hybrid_water.ps1" -Editor $ue -Mode Play
```

Play writes `MyProject/Saved/WaterLab_v085HybridWater/`. The
generator refuses a populated `WaterLab_v085HybridWater` folder
and never writes the v07, v08.1 or v08.4 reference maps.

## Build

From `MyProject`, build the editor target before regenerating:

```powershell
& 'D:\UnrealEngine\UE_5.9\Engine\Build\BatchFiles\Build.bat' UnrealEditor Win64 Development -Project='D:\GitHubRepos\little-boat-game\MyProject\MyProject.uproject' -WaitMutex
```

# NativeWaterLab

Isolated Unreal Engine 5.9 native Water prototypes for NW01, NW02,
NW04, NW04.1 and NW05.

Open **Content → NativeWaterLab → L_NW01_Ocean** for the offshore ocean
foundation, **L_NW02_Shoreline** for the shoreline test island,
**L_NW04_NearshoreWash** for the nearshore wash beach,
**L_NW041_WaterOptics** for the wash-optics experiment, or
**L_NW05_Horizon** for the horizon investigation. The project
must have the engine **Water** plugin enabled. NW04 and NW04.1 also
need the project **NativeWaterLab** plugin. Water Advanced, Niagara
Fluids and a separate Buoyancy plugin are not used by these
prototypes.

The saved maps do not need these generators to play. Python tools write
packages; in-editor edits do not flow back to the scripts.

NW01 review stills live in `Saved/NativeWaterLab_NW01/review`.
NW02 shoreline stills live in `Saved/NativeWaterLab_NW02/captures`.
NW04 wash stills live in `Saved/NativeWaterLab_NW04/captures`.
NW04.1 optics stills live in `Saved/NativeWaterLab_NW041/captures`.
NW05 horizon stills live in `Saved/NativeWaterLab_NW05`.

```powershell
$tools = 'D:\GitHubRepos\little-boat-game\MyProject\Tools\NativeWaterLab'
& "$tools\run_nw01.ps1" -Mode Build
& "$tools\run_nw01.ps1" -Mode Capture
& "$tools\run_nw02.ps1" -Mode Build
& "$tools\run_nw02.ps1" -Mode Capture
& "$tools\run_nw02.ps1" -Mode Diag
& "$tools\run_nw02.ps1" -Mode Bench
& "$tools\run_nw04.ps1" -Mode Build
& "$tools\run_nw04.ps1" -Mode Capture
& "$tools\run_nw04.ps1" -Mode Diag
& "$tools\run_nw04.ps1" -Mode Bench
& "$tools\run_nw04.ps1" -Mode BenchOcean
& "$tools\run_nw041.ps1" -Mode Build
& "$tools\run_nw041.ps1" -Mode Capture
& "$tools\run_nw041.ps1" -Mode Bench
& "$tools\run_nw041.ps1" -Mode BenchOcean
& "$tools\run_nw05.ps1" -Mode Probe
& "$tools\run_nw05.ps1" -Mode Capture -Experiment saved
& "$tools\run_nw05.ps1" -Mode BenchNW01
& "$tools\run_nw05.ps1" -Mode Bench
```

NW01 `Build` refuses a populated `Content/NativeWaterLab`. NW02 `Build`
deletes only `L_NW02_Shoreline` and `SM_NW02_Island` if they already
exist. NW04 `Build` deletes only the previous NW04 map if it already
exists. NW04.1 `Build` deletes only the previous NW04.1 map and
NW04.1 assets. NW05 `Build` refuses to replace an existing
`L_NW05_Horizon`. The NW05 review map uses a 2 km Water Zone and
Water Info resolution 4096; those values are not copied onto NW01.
The original 4 km / 8192 experiment remains in
`Saved/NativeWaterLab_NW05/archive_4km_8192` and in the
`zone_409600_rt8192` capture. Do not open that archived map for
ordinary review.

The NW02 ocean spline is the island coastline,
`ShapeDilation` is 256 cm, and the Water Info mesh is rebuilt with
`FillWaterZoneWithOcean`. NW04 uses the same dilation, linear ocean
spline points, and a wash actor driven by the native Gerstner clock.
NW04.1 keeps that wash movement and paints a sand-visible film on
`M_NW041_Sand`.

Captures use `r.Water.OverrideWavesTime` so stills land on fixed wave
times. Do not rebuild over WaterLab maps. Findings are in
`docs/NW01_NATIVE_OCEAN.md`, `docs/NW02_SHORELINE.md`,
`docs/NW04_NEARSHORE_WASH.md`, `docs/NW041_WATER_OPTICS.md` and
`docs/NW05_HORIZON_INVESTIGATION.md`. Do not promote these
prototypes into the custom lagoon architecture without a later
review. NW05 settings stay on `L_NW05_Horizon` until review.

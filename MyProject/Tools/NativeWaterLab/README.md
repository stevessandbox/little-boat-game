# NativeWaterLab

Isolated Unreal Engine 5.9 native Water prototypes for NW01 and NW02.

Open **Content → NativeWaterLab → L_NW01_Ocean** for the offshore ocean
foundation, or **L_NW02_Shoreline** for the shoreline test island. The
project must have the engine **Water** plugin enabled. Water Advanced,
Niagara Fluids and a separate Buoyancy plugin are not used by these
prototypes.

The saved maps do not need these generators to play. Python tools write
packages; in-editor edits do not flow back to the scripts.

NW01 review stills live in `Saved/NativeWaterLab_NW01/review`.
NW02 shoreline stills live in `Saved/NativeWaterLab_NW02/captures`.

```powershell
$tools = 'D:\GitHubRepos\little-boat-game\MyProject\Tools\NativeWaterLab'
& "$tools\run_nw01.ps1" -Mode Build
& "$tools\run_nw01.ps1" -Mode Capture
& "$tools\run_nw02.ps1" -Mode Build
& "$tools\run_nw02.ps1" -Mode Capture
& "$tools\run_nw02.ps1" -Mode Diag
& "$tools\run_nw02.ps1" -Mode Bench
```

NW01 `Build` refuses a populated `Content/NativeWaterLab`. NW02 `Build`
deletes only `L_NW02_Shoreline` and `SM_NW02_Island` if they already
exist. The NW02 ocean spline is the island coastline, `ShapeDilation`
is 256 cm, and the Water Info mesh is rebuilt with
`FillWaterZoneWithOcean`.

Captures use `r.Water.OverrideWavesTime` so stills land on fixed wave
times. Do not rebuild over WaterLab maps. Findings are in
`docs/NW01_NATIVE_OCEAN.md` and `docs/NW02_SHORELINE.md`. Do not promote
these prototypes into the custom lagoon architecture without a later
review.

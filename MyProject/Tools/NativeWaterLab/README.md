# NativeWaterLab

Isolated Unreal Engine 5.9 native Water prototype for NW01.

Open **Content → NativeWaterLab → L_NW01_Ocean** in UE 5.9. The project
must have the engine **Water** plugin enabled. Water Advanced, Niagara
Fluids and a separate Buoyancy plugin are not used by this prototype.

The saved map does not need this generator to play. Python tools write
packages; in-editor edits do not flow back to the scripts.

The current saved map is the review scene: `MI_NW01_Ocean`,
`MI_NW01_Ocean_LOD` and `GW_NW01_Boat`. Unmodified native baseline
stills were captured before those adjustments and live in
`Saved/NativeWaterLab_NW01/baseline`.

```powershell
$tools = 'D:\GitHubRepos\little-boat-game\MyProject\Tools\NativeWaterLab'
& "$tools\run_nw01.ps1" -Mode Build
& "$tools\run_nw01.ps1" -Mode CaptureBaseline
& "$tools\run_nw01.ps1" -Mode Adjust
& "$tools\run_nw01.ps1" -Mode Capture
& "$tools\run_nw01.ps1" -Mode Diag
& "$tools\run_nw01.ps1" -Mode Bench
```

`Build` refuses a populated `Content/NativeWaterLab`. `Rebuild` deletes
only that folder, then builds. The ocean island hole is 4 m on the
origin, `ShapeDilation` is 256 cm, and the Water Info mesh is rebuilt
with `FillWaterZoneWithOcean`. Review Crest sits at 188.9 cm so it
clears the boat-scale waves.

Captures use `r.Water.OverrideWavesTime` so stills land on fixed wave
times. Do not rebuild over WaterLab maps. Findings are in
`docs/NW01_NATIVE_OCEAN.md`. Do not promote this prototype into the
custom lagoon architecture without a later review.

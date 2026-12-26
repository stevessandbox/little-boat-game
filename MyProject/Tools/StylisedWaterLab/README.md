# StylisedWaterLab

Isolated UE 5.9 stylised-water prototype for SW01.

Open **Content → StylisedWaterLab → L_SW01_StylisedWater**. The project
must have the **StylisedWaterLab** plugin enabled. This map does not use
native Water bodies, Water Info textures or WaterLab lagoon actors.

The saved map does not need the generator to play. Python tools write
packages; in-editor edits do not flow back to the scripts.

Review stills live in `Saved/StylisedWaterLab_SW01/captures`.

```powershell
$tools = 'D:\GitHubRepos\little-boat-game\MyProject\Tools\StylisedWaterLab'
& "$tools\run_sw01.ps1" -Mode Build
& "$tools\run_sw01.ps1" -Mode Capture
& "$tools\run_sw01.ps1" -Mode Bench
```

`Build` replaces only `Content/StylisedWaterLab`. Findings are in
`docs/SW01_STYLISED_WATER_PROTOTYPE.md`. Do not copy these assets onto
NativeWaterLab or WaterLab maps.

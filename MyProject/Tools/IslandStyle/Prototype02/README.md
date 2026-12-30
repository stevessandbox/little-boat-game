# Island Art Style Prototype 02 — The Sheltered Isle

Isolated UE 5.9 review map: `/Game/IslandStyle/Prototype02/L_ShelteredIsle`.

This study does not overwrite Island Style Prototype 01, Archipelago Prototype 01 or 02, WaterLab, or BoatFactory maps.

## Build

Close any other Unreal Editor using this project, then from PowerShell:

```powershell
& 'D:\GitHubRepos\little-boat-game\MyProject\Tools\IslandStyle\Prototype02\run_sheltered_isle.ps1' -Mode Build
& 'D:\GitHubRepos\little-boat-game\MyProject\Tools\IslandStyle\Prototype02\run_sheltered_isle.ps1' -Mode Capture
& 'D:\GitHubRepos\little-boat-game\MyProject\Tools\IslandStyle\Prototype02\run_sheltered_isle.ps1' -Mode Play
& 'D:\GitHubRepos\little-boat-game\MyProject\Tools\IslandStyle\Prototype02\run_sheltered_isle.ps1' -Mode Dump
& 'D:\GitHubRepos\little-boat-game\MyProject\Tools\IslandStyle\Prototype02\run_sheltered_isle.ps1' -Mode Compare
```

Logs, hashes, and captures live under `MyProject/Saved/IslandStyle/Prototype02/`.
The review report is `MyProject/Saved/IslandStyle/Prototype02/REPORT.md`.

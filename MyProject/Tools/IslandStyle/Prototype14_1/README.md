# Island Style Prototype 14.1: crab visibility investigation

Investigates why Prototype 14 crabs were missing in editor Play. Does not rebuild the wildlife assets.

The playable map remains `/Game/IslandStyle/Prototype14/L_WildlifeLab`. Restart Unreal Editor before opening that map. The editor session started at 13:25 did not load `LandWildlife`, and saving the map from that session stripped the manager.

## Commands

```powershell
.\run_life14_1.ps1 -Mode Inspect
.\run_life14_1.ps1 -Mode Compile
.\run_life14_1.ps1 -Mode Repair
.\run_life14_1.ps1 -Mode FixCameras
.\run_life14_1.ps1 -Mode Diagnose
.\run_life14_1.ps1 -Mode CaptureAuthored
.\run_life14_1.ps1 -Mode CaptureDebug
.\run_life14_1.ps1 -Mode Disturb
.\hash_protected14_1.ps1 -Stage after
```

`Repair` restores only the missing manager and disturbance actor. `FixCameras` retargets `Life_05_CloseCrab` and `Life_02_WestSand` to verified runtime clusters.

## Review

Restart the editor, open `L_WildlifeLab`, press **Play**, then pilot `Life_05_CloseCrab` or `Life_03_RockyShore`. Default Play starts on the sailing camera over the reef, not the beach.

The manager has `Draw Debug` enabled. `Debug Meshes` swaps the crab mesh for bright spheres.

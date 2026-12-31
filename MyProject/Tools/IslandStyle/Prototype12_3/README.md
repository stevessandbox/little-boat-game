# Island Style Prototype 12.3: interactive water look viewer

Builds `/Game/IslandStyle/Prototype12_3/L_WaterLookViewer` from a copy of Prototype 12.2. Open the map and press **Play**. The saved map keeps ClearRead water and the original Prototype 09 coral. The in-game panel switches water, coral and review cameras at runtime and does not save those assignments.

Output goes to `Saved/IslandStyle/Prototype12_3/`. Prototype 12.2 water and refined coral instances are referenced, not modified. Organic coral instances live only under `/Game/IslandStyle/Prototype12_3/Coral/`.

## Controls

The panel sits in the top-left corner.

| Group | Buttons | Result |
| --- | --- | --- |
| Water | ClearRead, NearBalanced, LayerAlt | Sets ocean, LOD and far-mesh materials together |
| Coral | Original Coral, Refined Coral, Organic Coral | Swaps the 67 coral slots |
| Camera | Sailing Reef, Sailing Shallow, Overhead, Near Surface | Moves the view to the existing review camera |

The status line shows the active water, coral and camera. Play starts on ClearRead, Original Coral and Sailing Reef.

Water looks reuse the Prototype 12.2 instances:

- `/Game/IslandStyle/Prototype12_2/Water/MI_Water_Ocean_{look}`
- `/Game/IslandStyle/Prototype12_2/Water/MI_Water_Ocean_LOD_{look}`
- `/Game/IslandStyle/Prototype12_2/Water/MI_Water_FarMesh_{look}`

Original coral is the Prototype 09 instance. Refined coral is the Prototype 12.2 instance. Organic coral is the Prototype 12.3 instance.

## Commands

```powershell
.\run_viewer12_3.ps1 -Mode Build     # replaces /Game/IslandStyle/Prototype12_3, then wires the UI
.\run_viewer12_3.ps1 -Mode Wire      # rebuilds runtime graphs on the existing widget
.\run_viewer12_3.ps1 -Mode Verify
.\run_viewer12_3.ps1 -Mode Capture   # add -Only ClearRead_Organic for a subset
python -B make_review12_3.py
.\hash_protected12_3.ps1 -Stage after
```

`Build` regenerates every Prototype 12.3 asset. Keep hand edits outside this folder or add them to `looks12_3.py` and the viewer scripts.

## Implementation

The viewer is Blueprint and UMG, so Play does not need the Python plugin. `BP_WaterLookViewer` creates `WBP_WaterLookViewer`, shows the mouse and uses Game and UI input. Widget Construct applies the defaults. Each water button calls `ApplyWater`, which finds `WaterBodyOcean` and `WaterZone` and assigns the three matching instances in one pass.

Coral switching walks instanced static mesh slots whose material name contains `MI_UW_Coral_`, then assigns Original, Refined or Organic for that palette. Review cameras keep their Prototype 12.2 transforms. The 12.3 map adds `LookCam_*` tags so runtime switching can find them.

Capture and verify scripts call the same widget functions. They do not write material assignments back to the map.

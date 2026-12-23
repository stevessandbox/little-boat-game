# Water lab

On a fresh checkout, [build the plugins first](#build-and-run-windows-powershell-from-myproject).
Open **Content → WaterLab_v031 → L_WaterLab_v031** in UE 5.9. Enable
real-time rendering, then pilot **Crest** to see the waterline or press
Play for **Gameplay**. The boat is deliberately stationary.

## Compare wave shapes in v0.3.1

Select **Water | Lagoon comparison** in the Outliner. In **Comparison**:

1. Enable **Freeze** and set **Simulation Seconds** to `1.97`. Keep
   **Use Original Profile** and **Use 50cm Grid** off. Leave the camera fixed.
2. Switch **Shape** between **Sinusoidal** (vertical sine), **Sharpened**
   (second harmonic) and **Gerstner** (horizontal crest compression, default).
   Only the shape changes. Unfreeze to compare movement. With Freeze enabled,
   change the seconds value to inspect another phase.
3. **Use Original Profile** substitutes v0.3 wave values for all shapes.
   Pair it with Sinusoidal and scale 1 to recover the original **geometry**.
   For the old ripples too, open the actual v0.3 level.
4. **Show Probes** marks CPU heights and normals. **Effective Ratio** shows
   the capped horizontal ratio. The lagoon profile uses centimetres for
   amplitudes, metres for wavelengths, seconds for periods and degrees for
   direction/phase. Keep the actor horizontal at scale 1.

Use **Crest**, **Low**, **Gameplay** and **Overhead** for side-by-side checks.
Use `WaterLab_v031/MI_Lagoon` for temporary optical tests; `RippleStrength`
isolates ripple normals and `ShallowLight` controls the transmitted pattern.
Never edit a similarly named reference asset.

## Reference maps

For v0.3 open **Content → WaterLab_v03 → L_WaterLab_v03**.
Use **Water | Shared waves** in the Outliner to edit the four `Profile` slots,
`Amplitude Scale`, `Freeze`, `Use 50cm Grid` and `Show Probes`. The 25 cm
mesh is the default. Keep the patch horizontal, scale 1. Probes mark CPU
heights (cyan sphere centres) and analytic normals (yellow lines).
The v0.1 and v0.2 maps under `WaterLab/` and `WaterLab_v02/` are references;
check package paths before editing similarly named assets.
See [Engineering notes](../../../docs/ENGINEERING_NOTES.md) for the design and test record.

In the Outliner,
right-click **Gameplay**, **Overhead** or **Low** and choose **Pilot**.
Press **G** to hide editor icons and enable real-time rendering for motion.
The project startup map is unchanged.

This is Stage A only. The boat stays fixed as the waterline moves around
it. The grid and seabed cover 100 × 100 m, not an infinite horizon.

## Compare one variable at a time

- Set `Amplitude Scale = 0` for a flat physical surface with live v0.2
  details. In `WaterLab_v03/MI_Lagoon`, `RippleStrength = 0` isolates
  the large-wave normals and `ShallowLight = 0` disables transmitted
  light variation. `RippleSpeed = 0` fixes both detail patterns. The
  actor controls `SurfaceSeconds` and the four packed wave vectors.
  Reset overrides before comparing grids.
- Use the labelled rocks at 0.5, 2, 4, 8 and 13 m to compare bottom visibility.
  The labels describe the seabed at the rock pivot, not the top of the rock.
  `WaterExtinction` is RGB attenuation per centimetre; larger values shorten
  visibility. `WaterAlbedo` controls the fraction scattered rather than absorbed.
- Keep exposure and sun fixed. Compare the pier posts in **Low** and the
  underwater silhouettes in **Gameplay**. Reset overrides after each test.

## Build and run (Windows PowerShell from MyProject)

Close Unreal before compiling. The project-local `Plugins/WaterLabWaves`
and `Plugins/WaterLabLagoon` runtime modules are enabled by default and
must be built on a fresh checkout. The latter imports the former's wave structs.
Use Visual Studio 2022 C++ Build Tools, Windows SDK and .NET Framework SDK
(4.6.2 or newer). The engine's bundled .NET runtime alone is not sufficient.
Change `$engine` for your installation.

```powershell
$engine = 'D:\UnrealEngine\UE_5.9\Engine'
$ue = "$engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$project = "$PWD\MyProject.uproject"
$tools = "$PWD\Tools\WaterLab"
# Only on the original test host with its locally staged .NET Framework SDK:
# $env:UE_SDKS_ROOT = "$PWD\Saved\LabSDK"
& "$engine\Build\BatchFiles\Build.bat" UnrealEditor Win64 Development "-Project=$project" -NoHotReloadFromIDE -WaitMutex
```

Saved assets need no Python at runtime. Run these offscreen `-game`
processes sequentially. Each run replaces its own outputs in
`Saved/WaterLab_v031/25/` or `50/`, not earlier versions' captures.

```powershell
& "$tools\run_lagoon.ps1" -Editor $ue -Mode Check -Grid 25
& "$tools\run_lagoon.ps1" -Editor $ue -Mode Check -Grid 50
& "$tools\run_lagoon.ps1" -Editor $ue -Mode Film -Grid 25
& "$tools\run_lagoon.ps1" -Editor $ue -Mode Bench -Grid 25
& "$tools\run_lagoon.ps1" -Editor $ue -Mode Bench -Grid 50
# Optional desktop Python with numpy and Pillow; run after both Check runs:
python -B "$tools\inspect_lagoon.py"
```

- `Check`: allow up to 180 s for water depth on a cold shader cache.
  Requires `Lagoon result PASS`, 3,969 samples per phase, peak ≤2 cm and
  fresh PNGs. Each mode outputs the four cameras, Probes and ripple-free
  WorldNormal at 1600 × 900, t = 1.97 s. `inspect_lagoon.py` assumes the
  shipped camera and profile; update its independent constants if those change.
- `Film`: 900 PNGs plus six full 1280 × 720 clips, 150 frames each, and
  `Compare_Crest.mp4` / `Compare_Low.mp4` with aligned crops stacked in
  shape order. Each view starts at zero, 30 simulation steps/s. Keep 2 GB
  free. Requires FFmpeg on PATH with libx264, drawtext and Windows Arial.
- `Bench`: 1920 × 1080 Gameplay; each shape has 300 warm-up and 900
  measured frames. Check whole-frame timings in the console or project log.

### Regenerate the v0.3.1 packages only

Use an isolated copy containing `.uproject`, `Config/`, both project plugin
sources and `Tools/WaterLab/`. Build the editor target there first. The
generator refuses a populated destination. Never remove a reference map.

```powershell
$flags = '-RenderOffscreen','-unattended','-nosound','-nop4','-NoSplash','-stdout'
& $ue $project -run=pythonscript "-script=$tools\build_lagoon.py" `
    '-EnablePlugins=GeometryScripting,PythonScriptPlugin,EditorScriptingUtilities' `
    -AllowCommandletRendering @flags
```

Run both `Check` commands after generation. No external art, Water Body
plugin, Python packages or FFmpeg are needed to generate the Unreal assets.

### Earlier v0.3 capture workflow

```powershell
& "$tools\run_waves.ps1" -Editor $ue -Mode Check -Grid 25
& "$tools\run_waves.ps1" -Editor $ue -Mode Check -Grid 50
& "$tools\run_waves.ps1" -Editor $ue -Mode Bench -Grid 25
& "$tools\run_waves.ps1" -Editor $ue -Mode Bench -Grid 50
& "$tools\run_waves.ps1" -Editor $ue -Mode Film -Grid 25
```

- `Check`: depth sweep and `Gameplay`, `Low`, `Overhead`, `Probes` PNGs at
  1600 × 900 at t = 1.97 s in `Saved/WaterLab_v03/25/` or `50/`. The console must report
  3,969 samples at each of six phases, peak ≤ 2 cm and `WaterLab result PASS`.
  All modes wait for valid water depth. If the 120 s timeout fires on a cold
  shader cache, check the log for shader errors and allow compilation to finish
  in the editor before closing it and rerunning.
- `Bench`: 1920 × 1080, Gameplay, 300 warm-up frames then 900 measured.
  Read wall/GPU statistics in the console or `Saved/Logs/MyProject.log`.
  For a repeat comparison run 25, 50, 50, 25 with other GPU work idle.
- `Film`: 150 PNGs per view and two 1280 × 720 MP4s, Gameplay and Low.
  The simulation advances 1/30 s per saved frame; these are not timing tests.
  Requires FFmpeg with libx264 on PATH for encoding only. Output is replaced
  on the next run of the same mode/grid. Keep several hundred MB free.

## Regenerate the v0.3 packages only

The builder refuses a populated destination. In an **isolated copy** of
`MyProject` with `.uproject`, `Config/`, `Tools/WaterLab/` and the plugin
source, build the module as above, then run:

```powershell
$flags = '-RenderOffscreen','-unattended','-nosound','-nop4','-NoSplash','-stdout'
& $ue $project -run=pythonscript "-script=$tools\build_lab.py" `
    '-EnablePlugins=GeometryScripting,PythonScriptPlugin,EditorScriptingUtilities' `
    -AllowCommandletRendering @flags
```

Run `Check` after building. Never clear a baseline for regeneration.
For the v0.2 or v0.1 generator use separate checkouts of `423f898` or
`8127033`. The older `-ExecutePythonScript=$tools\capture_lab.py` editor
workflow still targets v0.2 (`-WaterLabBaseline` selects v0.1), optionally
with `-WaterLabMotion`. It does not run the v0.3 verification harness.

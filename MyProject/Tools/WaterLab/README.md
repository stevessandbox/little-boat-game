# Water lab

Open **Content → WaterLab → L_WaterLab** in Unreal 5.9. In the Outliner,
right-click **Gameplay**, **Overhead** or **Low** and choose **Pilot**.
Press **G** to hide editor icons and enable real-time rendering for motion.
The project startup map is unchanged.

This is a visual test, not a sailing controller. The boat is a movable scale
reference. The water plane and seabed cover 100 × 100 metres; the low camera
is for checking reflections, not an infinite horizon.

## Compare one variable at a time

- Open `MI_Lagoon`. Set `RippleStrength` to zero for the flat baseline.
  Restore its default, then set `RippleSpeed` to zero to freeze the ripples.
- Use the labelled rocks at 0.5, 2, 4, 8 and 13 m to compare bottom visibility.
  The labels describe the seabed at the rock pivot, not the top of the rock.
  `WaterExtinction` is RGB attenuation per centimetre; larger values shorten
  visibility. `WaterAlbedo` controls the fraction scattered rather than absorbed.
- Keep exposure and sun fixed. Compare the pier posts in **Low** and the
  underwater silhouettes in **Gameplay**. Reset overrides after each test.

## Reproduce

The saved assets do not require Python or Geometry Script at runtime. For
rebuilding or capturing, close the editor and run PowerShell from `MyProject`.
Adjust `$ue` to your installation.

```powershell
$ue = 'D:\UnrealEngine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$project = "$PWD\MyProject.uproject"
$tools = "$PWD\Tools\WaterLab"
$flags = '-RenderOffscreen','-unattended','-nosound','-nop4','-NoSplash','-stdout'

# Capture the existing map to Saved/WaterLab (does not rebuild).
& $ue $project "-ExecutePythonScript=$tools\capture_lab.py" @flags

# Build only in a fresh project copy with an empty Content/WaterLab.
& $ue $project -run=pythonscript "-script=$tools\build_lab.py" `
    '-EnablePlugins=GeometryScripting,PythonScriptPlugin,EditorScriptingUtilities' `
    -AllowCommandletRendering @flags
```

`coast.py` defines the meshes and placements in metres. `build_lab.py`
converts them to centimetres and creates the Unreal assets. It refuses to
overwrite an existing lab. Use the commandlet, not an open editor session:
it creates a blank world and saves generated content.

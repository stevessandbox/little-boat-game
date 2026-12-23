# Water lab

Open **Content → WaterLab_v02 → L_WaterLab_v02** in Unreal 5.9.
**Content → WaterLab → L_WaterLab** is the preserved v0.1 reference.
Each folder owns its materials and meshes; check the path before editing.
See [Engineering notes](../../../docs/ENGINEERING_NOTES.md) for the design and test record.

In the Outliner,
right-click **Gameplay**, **Overhead** or **Low** and choose **Pilot**.
Press **G** to hide editor icons and enable real-time rendering for motion.
The project startup map is unchanged.

This is a visual test, not a sailing controller. The boat is a movable scale
reference. The water plane and seabed cover 100 × 100 metres; the low camera
is for checking reflections, not an infinite horizon.

## Compare one variable at a time

- Open `WaterLab_v02/MI_Lagoon`. Set `RippleStrength` to zero for flat
  normals. Set `ShallowLight` to zero to disable transmitted light variation.
  `RippleSpeed = 0` gives both patterns a static phase. Reset overrides
  before capturing a reference; do not change the original v0.1 instance.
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

# Capture v0.2 to Saved/WaterLab_v02 (does not rebuild).
& $ue $project "-ExecutePythonScript=$tools\capture_lab.py" @flags

# Optional: capture v0.1 to Saved/WaterLab_v01_check.
& $ue $project "-ExecutePythonScript=$tools\capture_lab.py" -WaterLabBaseline @flags

# Regenerate v0.2 ONLY in an isolated project copy with no Content/WaterLab_v02 assets.
& $ue $project -run=pythonscript "-script=$tools\build_lab.py" `
    '-EnablePlugins=GeometryScripting,PythonScriptPlugin,EditorScriptingUtilities' `
    -AllowCommandletRendering @flags
```

Add `-WaterLabMotion` to either capture command for `Gameplay_Later.png`
and `Low_Later.png` in addition to `Gameplay.png`, `Overhead.png` and
`Low.png`. Check timestamps and logs: captures replace the same version's
previous files, but never the original `Saved/WaterLab` images. Capture
time isn't synchronized between runs. Screenshots live in ignored `Saved/`.

Both maps ship as saved editor assets in the repository. To regenerate v0.2,
copy `MyProject.uproject`, `Config/` and `Tools/WaterLab/` into a fresh
project directory, then run the setup and generation commands there before
capturing. `coast.py` defines geometry in metres; `build_lab.py` converts
to centimetres and refuses a populated destination. Use a dedicated editor
process: the builder opens a blank world and saves dirty content packages.
For the exact v0.1 generator use commit `8127033` in a separate checkout.

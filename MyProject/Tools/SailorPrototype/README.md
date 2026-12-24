# Sailor prototype

Isolated inspection setup for the procedural sailor, currently at prototype 0.2.
This folder does not load, save or regenerate WaterLab maps.

## Build

From `MyProject`, with UE 5.9 and the same SDK setup used by WaterLab:

```powershell
$env:UE_SDKS_ROOT = 'd:\GitHubRepos\little-boat-game\MyProject\Saved\LabSDK'
& 'D:\UnrealEngine\UE_5.9\Engine\Build\BatchFiles\Build.bat' UnrealEditor Win64 Development "-Project=d:\GitHubRepos\little-boat-game\MyProject\MyProject.uproject" -NoHotReloadFromIDE -WaitMutex
```

## Open and inspect

1. Open `MyProject.uproject` in UE 5.9.
2. Open **Content → SailorPrototype → L_SailorPrototype**.
3. Select a placed camera named **Front**, **Side**, **ThreeQuarter**, **Back** or **Face**, then Pilot or look through that camera.
4. `Sailor | Prototype` rebuilds its meshes on construction. The output log reports the triangle count.

The startup map is unchanged.

## Regenerate the inspection map

The builder refuses to replace an existing map. Delete only
`MyProject/Content/SailorPrototype`, then run:

```powershell
& 'D:\UnrealEngine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' 'd:\GitHubRepos\little-boat-game\MyProject\MyProject.uproject' -run=pythonscript "-script=d:\GitHubRepos\little-boat-game\MyProject\Tools\SailorPrototype\build_sailor_lab.py" "-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities" -AllowCommandletRendering -RenderOffscreen -unattended -nosound -nop4 -NoSplash -stdout -FullStdOutLogOutput
```

Capture the five cameras to `MyProject/Saved/SailorPrototype/`:

```powershell
& 'D:\UnrealEngine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' 'd:\GitHubRepos\little-boat-game\MyProject\MyProject.uproject' -run=pythonscript "-script=d:\GitHubRepos\little-boat-game\MyProject\Tools\SailorPrototype\capture_sailor.py" "-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities" -AllowCommandletRendering -RenderOffscreen -unattended -nosound -nop4 -NoSplash -stdout -FullStdOutLogOutput
```

See [docs/SAILOR_PROTOTYPE.md](../../../docs/SAILOR_PROTOTYPE.md).

param(
    [ValidateSet('Probe', 'ProbeWire', 'ProbePlay', 'Build', 'Wire', 'Verify', 'Capture')] [string] $Mode = 'Verify',
    [string[]] $Only = @(),
    [string] $Engine = 'D:\UnrealEngine\UE_5.9\Engine'
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot\..\..\..").Path
$project = "$root\MyProject.uproject"
$saved = "$root\Saved\IslandStyle\Prototype12_3"
$editor = "$Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$tag = $Mode.ToLower()
New-Item -ItemType Directory -Force $saved | Out-Null

$common = @('-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash')
if ($Mode -eq 'Probe') {
    $flags = @($project, "-ExecutePythonScript=$PSScriptRoot\probe_ui12_3.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass', '-AllowCommandletRendering')
} elseif ($Mode -eq 'ProbeWire') {
    $flags = @($project, "-ExecutePythonScript=$PSScriptRoot\probe_wire12_3.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass', '-AllowCommandletRendering')
} elseif ($Mode -eq 'Wire') {
    $flags = @($project, "-ExecutePythonScript=$PSScriptRoot\wire_runtime12_3.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass', '-AllowCommandletRendering')
} elseif ($Mode -eq 'Build') {
    $env:UW123_REBUILD = '1'
    $flags = @($project, "-ExecutePythonScript=$PSScriptRoot\build_viewer12_3.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass,GeometryScripting', '-AllowCommandletRendering')
    $log = "$saved\$tag.log"
    & $editor @flags @common "-abslog=$log" | Out-Null
    Select-String -CaseSensitive -Path $log -Pattern 'LogPython: UW123 |LogPython: Error|Fatal error|Failed to compile' | ForEach-Object Line
    if ($LASTEXITCODE) { throw "Viewer12_3 $Mode failed ($LASTEXITCODE)" }
    if (Select-String -Quiet -CaseSensitive -Path $log -Pattern 'LogPython: Error') { throw "Viewer12_3 $Mode reported a script error" }
    $Mode = 'Wire'
    $tag = 'wire'
    $flags = @($project, "-ExecutePythonScript=$PSScriptRoot\wire_runtime12_3.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass', '-AllowCommandletRendering')
} else {
    $env:UW123_TAG = $tag
    $env:UW123_ONLY = $Only -join ','
    $map = '/Game/IslandStyle/Prototype12_3/L_WaterLookViewer'
    $script = if ($Mode -eq 'Verify') { 'verify_viewer12_3.py' } elseif ($Mode -eq 'ProbePlay') { 'probe_play12_3.py' } else { 'capture_viewer12_3.py' }
    $flags = @($project, $map, '-game', "-ExecutePythonScript=$PSScriptRoot\$script",
        '-EnablePlugins=PythonScriptPlugin,Water', '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900')
}
$log = "$saved\$tag.log"
& $editor @flags @common "-abslog=$log" | Out-Null
Select-String -CaseSensitive -Path $log -Pattern 'LogPython: UW123 |LogPython: Error|Fatal error|Failed to compile' | ForEach-Object Line
if ($LASTEXITCODE) { throw "Viewer12_3 $Mode failed ($LASTEXITCODE)" }
if (Select-String -Quiet -CaseSensitive -Path $log -Pattern 'LogPython: Error') { throw "Viewer12_3 $Mode reported a script error" }

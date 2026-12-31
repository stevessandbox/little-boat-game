param(
    [ValidateSet('Dump', 'Build', 'Capture', 'Perf')] [string] $Mode = 'Capture',
    [string[]] $Only = @(),
    [string] $Engine = 'D:\UnrealEngine\UE_5.9\Engine'
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot\..\..\..").Path
$project = "$root\MyProject.uproject"
$saved = "$root\Saved\IslandStyle\Prototype12"
$editor = "$Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$tag = $Mode.ToLower()
New-Item -ItemType Directory -Force $saved | Out-Null

$common = @('-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash')
if ($Mode -eq 'Dump') {
    $flags = @($project, "-ExecutePythonScript=$PSScriptRoot\dump_water12.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass', '-AllowCommandletRendering')
} elseif ($Mode -eq 'Build') {
    $env:UW12_REBUILD = '1'
    $flags = @($project, "-ExecutePythonScript=$PSScriptRoot\build_look12.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass,GeometryScripting', '-AllowCommandletRendering')
} else {
    $env:UW12_TAG = $tag
    $env:UW12_ONLY = $Only -join ','
    $map = '/Game/IslandStyle/Prototype12/L_ShelteredIsle_ReefLook'
    $flags = @($project, $map, '-game', "-ExecutePythonScript=$PSScriptRoot\capture_look12.py",
        '-EnablePlugins=PythonScriptPlugin,Water', '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900')
}
$log = "$saved\$tag.log"
& $editor @flags @common "-abslog=$log" | Out-Null
Select-String -CaseSensitive -Path $log -Pattern 'LogPython: UW12 |LogPython: Error|Fatal error|Failed to compile' | ForEach-Object Line
if ($LASTEXITCODE) { throw "Look12 $Mode failed ($LASTEXITCODE)" }
if (Select-String -Quiet -CaseSensitive -Path $log -Pattern 'LogPython: Error') { throw "Look12 $Mode reported a script error" }

param(
    [ValidateSet('Export', 'Import', 'Build', 'Diagnose', 'Capture', 'Perf')] [string] $Mode = 'Capture',
    [string] $Engine = 'D:\UnrealEngine\UE_5.9\Engine'
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot\..\..\..").Path
$project = "$root\MyProject.uproject"
$saved = "$root\Saved\IslandStyle\Prototype18"
$editor = "$Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
New-Item -ItemType Directory -Force $saved | Out-Null
$common = @('-unattended', '-nosound', '-nop4', '-NoSplash')
$plugins = 'PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass,LandWildlife,AquaticLife,ShoreBird'

function Invoke-Editor([string[]] $flags, [string] $logName) {
    $log = Join-Path $saved $logName
    & $editor @flags @common "-abslog=$log" | Out-Null
    Select-String -CaseSensitive -Path $log -Pattern 'LogPython: LIFE18|LIFE18 |BIRD18|LogPython: Error|Fatal error|Failed to compile|LogShoreBird|ShoreBird:' |
        ForEach-Object Line
    if ($LASTEXITCODE) { throw "Life18 $Mode failed ($LASTEXITCODE)" }
    if (Select-String -Quiet -CaseSensitive -Path $log -Pattern 'LogPython: Error') { throw "Life18 $Mode reported a script error" }
}

if ($Mode -eq 'Export') {
    & 'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe' --background --python "$PSScriptRoot\build_bird18.py"
    if ($LASTEXITCODE) { throw "Bird export failed ($LASTEXITCODE)" }
    return
}
if ($Mode -eq 'Import') {
    Invoke-Editor @(
        $project, "-ExecutePythonScript=$PSScriptRoot\import_bird18.py",
        "-EnablePlugins=$plugins", '-AllowCommandletRendering'
    ) 'import.log'
    return
}
if ($Mode -eq 'Build') {
    $env:LIFE18_REBUILD = '1'
    Invoke-Editor @(
        $project, "-ExecutePythonScript=$PSScriptRoot\build_life18.py",
        "-EnablePlugins=$plugins", '-AllowCommandletRendering'
    ) 'build.log'
    return
}
if ($Mode -eq 'Diagnose') {
    Invoke-Editor @(
        $project, '/Game/IslandStyle/Prototype18/L_WildlifeLab', '-game',
        "-ExecutePythonScript=$PSScriptRoot\diagnose_bird18.py",
        '-EnablePlugins=PythonScriptPlugin,Water,LandWildlife,AquaticLife,ShoreBird',
        '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900'
    ) 'diagnose.log'
    return
}
if ($Mode -eq 'Perf') {
    $env:LIFE18_TAG = 'perf'
    Invoke-Editor @(
        $project, '/Game/IslandStyle/Prototype18/L_WildlifeLab', '-game',
        "-ExecutePythonScript=$PSScriptRoot\capture_bird18.py",
        '-EnablePlugins=PythonScriptPlugin,Water,LandWildlife,AquaticLife,ShoreBird',
        '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900'
    ) 'perf.log'
    return
}

$env:LIFE18_TAG = 'capture'
Invoke-Editor @(
    $project, '/Game/IslandStyle/Prototype18/L_WildlifeLab', '-game',
    "-ExecutePythonScript=$PSScriptRoot\capture_bird18.py",
    '-EnablePlugins=PythonScriptPlugin,Water,LandWildlife,AquaticLife,ShoreBird',
    '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900'
) 'capture.log'

param(
    [ValidateSet('Inspect', 'Build', 'ReviewBuild', 'CaptureCombined', 'Capture', 'CaptureRocks', 'Perf', 'ReviewVerify')] [string] $Mode = 'Capture',
    [string[]] $Only = @(),
    [string] $Engine = 'D:\UnrealEngine\UE_5.9\Engine'
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot\..\..\..").Path
$project = "$root\MyProject.uproject"
$saved = "$root\Saved\IslandStyle\Prototype13_1"
$editor = "$Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
New-Item -ItemType Directory -Force $saved | Out-Null
$common = @('-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash')

function Invoke-Editor([string[]] $flags, [string] $logName) {
    $log = Join-Path $saved $logName
    & $editor @flags @common "-abslog=$log" | Out-Null
    Select-String -CaseSensitive -Path $log -Pattern 'LogPython: GROUND13_1|GROUND13_1 |LogPython: Error|Fatal error|Failed to compile' |
        ForEach-Object Line
    if ($LASTEXITCODE) { throw "Ground13_1 $Mode failed ($LASTEXITCODE)" }
    if (Select-String -Quiet -CaseSensitive -Path $log -Pattern 'LogPython: Error') { throw "Ground13_1 $Mode reported a script error" }
}

if ($Mode -eq 'Inspect') {
    Invoke-Editor @(
        $project, "-ExecutePythonScript=$PSScriptRoot\inspect_rocks13_1.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass', '-AllowCommandletRendering'
    ) 'inspect.log'
    return
}
if ($Mode -eq 'Build') {
    $env:GROUND13_1_REBUILD = '1'
    Invoke-Editor @(
        $project, "-ExecutePythonScript=$PSScriptRoot\build_ground13_1.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass,GeometryScripting', '-AllowCommandletRendering'
    ) 'build.log'
    $Mode = 'ReviewBuild'
}
if ($Mode -eq 'ReviewBuild') {
    Invoke-Editor @(
        $project, "-ExecutePythonScript=$PSScriptRoot\build_review13_1.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass', '-AllowCommandletRendering'
    ) 'reviewbuild.log'
    return
}

$env:GROUND13_1_ONLY = $Only -join ','
if ($Mode -eq 'CaptureCombined') {
    $env:GROUND13_1_TAG = 'combined'
    $env:GROUND13_1_MAP = '/Game/IslandStyle/Prototype13/L_GroundLab'
    $map = $env:GROUND13_1_MAP
} elseif ($Mode -eq 'CaptureRocks') {
    $env:GROUND13_1_TAG = 'rocks'
    $env:GROUND13_1_MAP = '/Game/IslandStyle/Prototype13_1/L_GroundLab_Rocks'
    $map = $env:GROUND13_1_MAP
} elseif ($Mode -eq 'Perf') {
    $env:GROUND13_1_TAG = 'perf'
    $env:GROUND13_1_MAP = '/Game/IslandStyle/Prototype13_1/L_GroundLab'
    $map = $env:GROUND13_1_MAP
} elseif ($Mode -eq 'ReviewVerify') {
    $map = '/Game/IslandStyle/Prototype13_1/L_GroundLab'
    Invoke-Editor @(
        $project, $map, '-game', "-ExecutePythonScript=$PSScriptRoot\verify_review13_1.py",
        '-EnablePlugins=PythonScriptPlugin,Water', '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900'
    ) 'reviewverify.log'
    return
} else {
    $env:GROUND13_1_TAG = 'capture'
    $env:GROUND13_1_MAP = '/Game/IslandStyle/Prototype13_1/L_GroundLab'
    $map = $env:GROUND13_1_MAP
}
Invoke-Editor @(
    $project, $map, '-game', "-ExecutePythonScript=$PSScriptRoot\capture_ground13_1.py",
    '-EnablePlugins=PythonScriptPlugin,Water', '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900'
) "$($env:GROUND13_1_TAG).log"

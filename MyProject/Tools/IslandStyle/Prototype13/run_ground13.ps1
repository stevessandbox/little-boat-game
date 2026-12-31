param(
    [ValidateSet('Inspect', 'Build', 'ReviewBuild', 'CaptureOriginal', 'Capture', 'MultiPrep', 'CaptureMulti', 'Perf', 'ReviewVerify')] [string] $Mode = 'Capture',
    [string[]] $Only = @(),
    [string] $Engine = 'D:\UnrealEngine\UE_5.9\Engine'
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot\..\..\..").Path
$project = "$root\MyProject.uproject"
$saved = "$root\Saved\IslandStyle\Prototype13"
$editor = "$Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$tag = $Mode.ToLower()
New-Item -ItemType Directory -Force $saved | Out-Null
$common = @('-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash')

function Invoke-Editor([string[]] $flags, [string] $logName) {
    $log = Join-Path $saved $logName
    & $editor @flags @common "-abslog=$log" | Out-Null
    Select-String -CaseSensitive -Path $log -Pattern 'LogPython: GROUND13|GROUND13 |LogPython: Error|Fatal error|Failed to compile' |
        ForEach-Object Line
    if ($LASTEXITCODE) { throw "Ground13 $Mode failed ($LASTEXITCODE)" }
    if (Select-String -Quiet -CaseSensitive -Path $log -Pattern 'LogPython: Error') { throw "Ground13 $Mode reported a script error" }
}

if ($Mode -eq 'Inspect') {
    Invoke-Editor @(
        $project, "-ExecutePythonScript=$PSScriptRoot\inspect_ground13.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass', '-AllowCommandletRendering'
    ) 'inspect.log'
    return
}
if ($Mode -eq 'Build') {
    $env:GROUND13_REBUILD = '1'
    Invoke-Editor @(
        $project, "-ExecutePythonScript=$PSScriptRoot\build_ground13.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass,GeometryScripting', '-AllowCommandletRendering'
    ) 'build.log'
    $Mode = 'ReviewBuild'
    $tag = 'reviewbuild'
}
if ($Mode -eq 'ReviewBuild') {
    Invoke-Editor @(
        $project, "-ExecutePythonScript=$PSScriptRoot\build_review13.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass', '-AllowCommandletRendering'
    ) 'reviewbuild.log'
    return
}
if ($Mode -eq 'MultiPrep') {
    Invoke-Editor @(
        $project, "-ExecutePythonScript=$PSScriptRoot\prep_multi13.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass', '-AllowCommandletRendering'
    ) 'multiprep.log'
    return
}

$env:GROUND13_ONLY = $Only -join ','
if ($Mode -eq 'CaptureOriginal') {
    $env:GROUND13_TAG = 'original'
    $env:GROUND13_MAP = '/Game/IslandStyle/Prototype12_4/L_WaterPatternLab'
    $map = $env:GROUND13_MAP
} elseif ($Mode -eq 'CaptureMulti') {
    $env:GROUND13_TAG = 'multi'
    $env:GROUND13_MAP = '/Game/IslandStyle/Prototype13/L_GroundLab_Multi'
    $map = $env:GROUND13_MAP
} elseif ($Mode -eq 'Perf') {
    $env:GROUND13_TAG = 'perf'
    $env:GROUND13_MAP = '/Game/IslandStyle/Prototype13/L_GroundLab'
    $map = $env:GROUND13_MAP
} elseif ($Mode -eq 'ReviewVerify') {
    $env:GROUND13_TAG = 'review'
    $map = '/Game/IslandStyle/Prototype13/L_GroundLab'
    Invoke-Editor @(
        $project, $map, '-game', "-ExecutePythonScript=$PSScriptRoot\verify_review13.py",
        '-EnablePlugins=PythonScriptPlugin,Water', '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900'
    ) 'reviewverify.log'
    return
} else {
    $env:GROUND13_TAG = 'capture'
    $env:GROUND13_MAP = '/Game/IslandStyle/Prototype13/L_GroundLab'
    $map = $env:GROUND13_MAP
}
Invoke-Editor @(
    $project, $map, '-game', "-ExecutePythonScript=$PSScriptRoot\capture_ground13.py",
    '-EnablePlugins=PythonScriptPlugin,Water', '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900'
) "$($env:GROUND13_TAG).log"

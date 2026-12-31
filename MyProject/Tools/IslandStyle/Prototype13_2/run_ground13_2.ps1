param(
    [ValidateSet('Inspect', 'Build', 'ReviewBuild', 'CaptureCombined', 'Capture', 'CaptureRocks', 'CaptureOriginalRocks', 'CaptureNoBubble', 'CaptureGameplay', 'Perf', 'ReviewVerify')] [string] $Mode = 'Capture',
    [string[]] $Only = @(),
    [string] $Engine = 'D:\UnrealEngine\UE_5.9\Engine'
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot\..\..\..").Path
$project = "$root\MyProject.uproject"
$saved = "$root\Saved\IslandStyle\Prototype13_2"
$editor = "$Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
New-Item -ItemType Directory -Force $saved | Out-Null
$common = @('-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash')

function Invoke-Editor([string[]] $flags, [string] $logName) {
    $log = Join-Path $saved $logName
    & $editor @flags @common "-abslog=$log" | Out-Null
    Select-String -CaseSensitive -Path $log -Pattern 'LogPython: GROUND13_2|GROUND13_2 |LogPython: Error|Fatal error|Failed to compile' |
        ForEach-Object Line
    if ($LASTEXITCODE) { throw "Ground13_2 $Mode failed ($LASTEXITCODE)" }
    if (Select-String -Quiet -CaseSensitive -Path $log -Pattern 'LogPython: Error') { throw "Ground13_2 $Mode reported a script error" }
}

if ($Mode -eq 'Inspect') {
    Invoke-Editor @(
        $project, "-ExecutePythonScript=$PSScriptRoot\inspect_ground13_2.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass', '-AllowCommandletRendering'
    ) 'inspect.log'
    return
}
if ($Mode -eq 'Build') {
    $env:GROUND13_2_REBUILD = '1'
    Invoke-Editor @(
        $project, "-ExecutePythonScript=$PSScriptRoot\build_ground13_2.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass,GeometryScripting', '-AllowCommandletRendering'
    ) 'build.log'
    $Mode = 'ReviewBuild'
}
if ($Mode -eq 'ReviewBuild') {
    Invoke-Editor @(
        $project, "-ExecutePythonScript=$PSScriptRoot\build_review13_2.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass', '-AllowCommandletRendering'
    ) 'reviewbuild.log'
    return
}

$env:GROUND13_2_ONLY = $Only -join ','
if ($Mode -eq 'CaptureCombined') {
    $env:GROUND13_2_TAG = 'combined'
    $env:GROUND13_2_MAP = '/Game/IslandStyle/Prototype13/L_GroundLab'
    $map = $env:GROUND13_2_MAP
} elseif ($Mode -eq 'CaptureRocks') {
    $env:GROUND13_2_TAG = 'rocks'
    $env:GROUND13_2_MAP = '/Game/IslandStyle/Prototype13_2/L_GroundLab_Rocks'
    $map = $env:GROUND13_2_MAP
} elseif ($Mode -eq 'CaptureOriginalRocks') {
    $env:GROUND13_2_TAG = 'originalrocks'
    $env:GROUND13_2_MAP = '/Game/IslandStyle/Prototype13_2/L_GroundLab'
    $map = $env:GROUND13_2_MAP
} elseif ($Mode -eq 'CaptureNoBubble') {
    $env:GROUND13_2_TAG = 'nobubble'
    $env:GROUND13_2_MAP = '/Game/IslandStyle/Prototype13_2/L_GroundLab_RocksNoBubble'
    $map = $env:GROUND13_2_MAP
} elseif ($Mode -eq 'Perf') {
    $env:GROUND13_2_TAG = 'perf'
    $env:GROUND13_2_MAP = '/Game/IslandStyle/Prototype13_2/L_GroundLab'
    $map = $env:GROUND13_2_MAP
} elseif ($Mode -eq 'ReviewVerify') {
    $map = '/Game/IslandStyle/Prototype13_2/L_GroundLab'
    Invoke-Editor @(
        $project, $map, '-game', "-ExecutePythonScript=$PSScriptRoot\verify_review13_2.py",
        '-EnablePlugins=PythonScriptPlugin,Water', '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900'
    ) 'reviewverify.log'
    return
} elseif ($Mode -eq 'CaptureGameplay') {
    $maps = @(
        @{ Tag = 'OriginalRocks'; Map = '/Game/IslandStyle/Prototype13_2/L_GroundLab' },
        @{ Tag = 'RestrainedRocks'; Map = '/Game/IslandStyle/Prototype13_2/L_GroundLab_Rocks' },
        @{ Tag = 'RestrainedNoBubble'; Map = '/Game/IslandStyle/Prototype13_2/L_GroundLab_RocksNoBubble' }
    )
    foreach ($item in $maps) {
        $env:GROUND13_2_GAMEPLAY = $item.Tag
        $env:GROUND13_2_MAP = $item.Map
        Invoke-Editor @(
            $project, $item.Map, '-game', "-ExecutePythonScript=$PSScriptRoot\capture_gameplay13_2.py",
            '-EnablePlugins=PythonScriptPlugin,Water', '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900'
        ) ("gameplay_" + $item.Tag + ".log")
    }
    return
} else {
    $env:GROUND13_2_TAG = 'capture'
    $env:GROUND13_2_MAP = '/Game/IslandStyle/Prototype13_2/L_GroundLab'
    $map = $env:GROUND13_2_MAP
}
Invoke-Editor @(
    $project, $map, '-game', "-ExecutePythonScript=$PSScriptRoot\capture_ground13_2.py",
    '-EnablePlugins=PythonScriptPlugin,Water', '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900'
) "$($env:GROUND13_2_TAG).log"

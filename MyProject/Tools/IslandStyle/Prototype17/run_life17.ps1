param(
    [ValidateSet('Export', 'Build', 'BuildFoliage', 'Inspect', 'Diagnose', 'ActorDiagnose', 'DiagnoseGround', 'DiagnoseGroundRegions', 'DiagnoseGroundFollow', 'DiagnoseFoliage', 'DiagnoseFoliageScan', 'DiagnoseGrassBury', 'DiagnoseForestGrass', 'AdjustGrassBury', 'CaptureFoliage', 'CaptureFoliageRefine', 'ImportStride', 'CaptureStatic', 'CaptureStride', 'CapturePolish', 'PerfStatic', 'PerfStride', 'PerfPolish', 'Capture15', 'Capture16', 'Capture17', 'Perf15', 'Perf16', 'Perf17')] [string] $Mode = 'Capture17',
    [string] $Engine = 'D:\UnrealEngine\UE_5.9\Engine'
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot\..\..\..").Path
$project = "$root\MyProject.uproject"
$saved = "$root\Saved\IslandStyle\Prototype17"
$editor = "$Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
New-Item -ItemType Directory -Force $saved | Out-Null
$common = @('-unattended', '-nosound', '-nop4', '-NoSplash')
$plugins = 'PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass,LandWildlife,AquaticLife'

function Invoke-Editor([string[]] $flags, [string] $logName) {
    $log = Join-Path $saved $logName
    & $editor @flags @common "-abslog=$log" | Out-Null
    Select-String -CaseSensitive -Path $log -Pattern 'LogPython: LIFE17|LIFE17 |LogPython: Error|Fatal error|Failed to compile|LogLandWildlife|CrabCutout' |
        ForEach-Object Line
    if ($LASTEXITCODE) { throw "Life17 $Mode failed ($LASTEXITCODE)" }
    if (Select-String -Quiet -CaseSensitive -Path $log -Pattern 'LogPython: Error') { throw "Life17 $Mode reported a script error" }
}

if ($Mode -eq 'Export') {
    & 'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe' --background --python "$PSScriptRoot\build_crab17.py"
    if ($LASTEXITCODE) { throw "Crab export failed ($LASTEXITCODE)" }
    return
}
if ($Mode -eq 'Build') {
    $env:LIFE17_REBUILD = '1'
    Invoke-Editor @(
        $project, "-ExecutePythonScript=$PSScriptRoot\build_life17.py",
        "-EnablePlugins=$plugins", '-AllowCommandletRendering'
    ) 'build.log'
    return
}
if ($Mode -eq 'Inspect') {
    Invoke-Editor @(
        $project, "-ExecutePythonScript=$PSScriptRoot\inspect_assets17.py",
        "-EnablePlugins=$plugins", '-AllowCommandletRendering'
    ) 'inspect.log'
    return
}
if ($Mode -eq 'Diagnose') {
    Invoke-Editor @(
        $project, '/Game/IslandStyle/Prototype17/L_WildlifeLab', '-game',
        "-ExecutePythonScript=$PSScriptRoot\diagnose_clarity17.py",
        '-EnablePlugins=PythonScriptPlugin,Water,LandWildlife,AquaticLife',
        '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900'
    ) 'diagnose.log'
    return
}
if ($Mode -eq 'ActorDiagnose') {
    Invoke-Editor @(
        $project, '/Game/IslandStyle/Prototype17/L_WildlifeLab', '-game',
        "-ExecutePythonScript=$PSScriptRoot\diagnose_actor17.py",
        '-EnablePlugins=PythonScriptPlugin,Water,LandWildlife,AquaticLife',
        '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900'
    ) 'diagnose_actor.log'
    return
}
if ($Mode -eq 'ImportStride') {
    Invoke-Editor @(
        $project, "-ExecutePythonScript=$PSScriptRoot\import_stride17.py",
        "-EnablePlugins=$plugins", '-AllowCommandletRendering'
    ) 'import_stride.log'
    return
}
if ($Mode -eq 'DiagnoseGroundFollow') {
    Invoke-Editor @(
        $project, '/Game/IslandStyle/Prototype17/L_WildlifeLab', '-game',
        "-ExecutePythonScript=$PSScriptRoot\diagnose_ground_follow17.py",
        '-EnablePlugins=PythonScriptPlugin,Water,LandWildlife,AquaticLife,CrabStride',
        '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900'
    ) 'diagnosegroundfollow.log'
    return
}
if ($Mode -eq 'DiagnoseGroundRegions') {
    Invoke-Editor @(
        $project, '/Game/IslandStyle/Prototype17/L_WildlifeLab', '-game',
        "-ExecutePythonScript=$PSScriptRoot\diagnose_ground_regions17.py",
        '-EnablePlugins=PythonScriptPlugin,Water,LandWildlife,AquaticLife,CrabStride',
        '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900'
    ) 'diagnosegroundregions.log'
    return
}
if ($Mode -eq 'CaptureFoliageRefine') {
    if (-not $env:LIFE17_PHASE) { $env:LIFE17_PHASE = 'before' }
    Invoke-Editor @(
        $project, '/Game/IslandStyle/Prototype17/L_WildlifeLab', '-game',
        "-ExecutePythonScript=$PSScriptRoot\capture_foliage_refine17.py",
        '-EnablePlugins=PythonScriptPlugin,Water,LandWildlife,AquaticLife,CrabStride,CrabFoliage',
        '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900'
    ) "capturefoliagerefine_$($env:LIFE17_PHASE).log"
    return
}
if ($Mode -eq 'CaptureFoliage') {
    Invoke-Editor @(
        $project, '/Game/IslandStyle/Prototype17/L_WildlifeLab', '-game',
        "-ExecutePythonScript=$PSScriptRoot\capture_foliage17.py",
        '-EnablePlugins=PythonScriptPlugin,Water,LandWildlife,AquaticLife,CrabStride,CrabFoliage',
        '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900'
    ) 'capturefoliage.log'
    return
}
if ($Mode -eq 'BuildFoliage') {
    $logName = if ($env:LIFE17_LEGACY -eq '1') { 'build_foliage_legacy.log' } else { 'build_foliage.log' }
    Invoke-Editor @(
        $project, "-ExecutePythonScript=$PSScriptRoot\build_foliage17.py",
        "-EnablePlugins=$plugins,CrabFoliage", '-AllowCommandletRendering'
    ) $logName
    return
}
if ($Mode -eq 'DiagnoseForestGrass') {
    if (-not $env:LIFE17_PHASE) { $env:LIFE17_PHASE = 'before' }
    Invoke-Editor @(
        $project, '/Game/IslandStyle/Prototype17/L_WildlifeLab', '-game',
        "-ExecutePythonScript=$PSScriptRoot\diagnose_forest_grass17.py",
        '-EnablePlugins=PythonScriptPlugin,Water,LandWildlife,AquaticLife,CrabStride',
        '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900'
    ) "diagnoseforestgrass_$($env:LIFE17_PHASE).log"
    return
}
if ($Mode -eq 'AdjustGrassBury') {
    Invoke-Editor @(
        $project, "-ExecutePythonScript=$PSScriptRoot\adjust_grass_bury17.py",
        "-EnablePlugins=$plugins", '-AllowCommandletRendering'
    ) 'adjustgrassbury.log'
    return
}
if ($Mode -eq 'DiagnoseGrassBury') {
    if (-not $env:LIFE17_PHASE) { $env:LIFE17_PHASE = 'before' }
    Invoke-Editor @(
        $project, '/Game/IslandStyle/Prototype17/L_WildlifeLab', '-game',
        "-ExecutePythonScript=$PSScriptRoot\diagnose_grass_bury17.py",
        '-EnablePlugins=PythonScriptPlugin,Water,LandWildlife,AquaticLife,CrabStride',
        '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900'
    ) "diagnosegrassbury_$($env:LIFE17_PHASE).log"
    return
}
if ($Mode -eq 'DiagnoseFoliageScan') {
    Invoke-Editor @(
        $project, '/Game/IslandStyle/Prototype17/L_WildlifeLab', '-game',
        "-ExecutePythonScript=$PSScriptRoot\diagnose_foliage_scan17.py",
        '-EnablePlugins=PythonScriptPlugin,Water,LandWildlife,AquaticLife,CrabStride',
        '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900'
    ) 'diagnosefoliagescan.log'
    return
}
if ($Mode -eq 'DiagnoseFoliage') {
    Invoke-Editor @(
        $project, '/Game/IslandStyle/Prototype17/L_WildlifeLab', '-game',
        "-ExecutePythonScript=$PSScriptRoot\diagnose_foliage17.py",
        '-EnablePlugins=PythonScriptPlugin,Water,LandWildlife,AquaticLife,CrabStride',
        '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900'
    ) 'diagnosefoliage.log'
    return
}
if ($Mode -eq 'DiagnoseGround') {
    $env:LIFE17_TAG = 'ground'
    Invoke-Editor @(
        $project, '/Game/IslandStyle/Prototype17/L_WildlifeLab', '-game',
        "-ExecutePythonScript=$PSScriptRoot\diagnose_ground17.py",
        '-EnablePlugins=PythonScriptPlugin,Water,LandWildlife,AquaticLife,CrabStride',
        '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900'
    ) 'diagnoseground.log'
    return
}
if ($Mode -in @('CapturePolish', 'PerfPolish')) {
    $env:LIFE17_TAG = if ($Mode -eq 'PerfPolish') { 'perf' } else { 'polish' }
    Invoke-Editor @(
        $project, '/Game/IslandStyle/Prototype17/L_WildlifeLab', '-game',
        "-ExecutePythonScript=$PSScriptRoot\capture_polish17.py",
        '-EnablePlugins=PythonScriptPlugin,Water,LandWildlife,AquaticLife,CrabStride',
        '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900'
    ) "$($Mode.ToLower()).log"
    return
}
if ($Mode -in @('CaptureStatic', 'CaptureStride', 'PerfStatic', 'PerfStride')) {
    $env:LIFE17_LABEL = if ($Mode -like '*Stride') { 'stride' } else { 'static' }
    $env:LIFE17_TAG = if ($Mode -like 'Perf*') { 'perf' } else { 'stride' }
    $enable = 'PythonScriptPlugin,Water,LandWildlife,AquaticLife'
    $disable = ''
    if ($Mode -like '*Stride') { $enable += ',CrabStride' } else { $disable = '-DisablePlugins=CrabStride' }
    $flags = @(
        $project, '/Game/IslandStyle/Prototype17/L_WildlifeLab', '-game',
        "-ExecutePythonScript=$PSScriptRoot\capture_stride17.py",
        "-EnablePlugins=$enable", '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900'
    )
    if ($disable) { $flags += $disable }
    Invoke-Editor $flags "$($Mode.ToLower()).log"
    return
}

$maps = @{
    Capture15 = @('/Game/IslandStyle/Prototype15/L_WildlifeLab', 'p15', 'PythonScriptPlugin,Water,LandWildlife,AquaticLife')
    Capture16 = @('/Game/IslandStyle/Prototype16/L_WildlifeLab', 'p16', 'PythonScriptPlugin,Water,LandWildlife,AquaticLife,CrabCutout')
    Capture17 = @('/Game/IslandStyle/Prototype17/L_WildlifeLab', 'p17', 'PythonScriptPlugin,Water,LandWildlife,AquaticLife')
    Perf15 = @('/Game/IslandStyle/Prototype15/L_WildlifeLab', 'p15', 'PythonScriptPlugin,Water,LandWildlife,AquaticLife')
    Perf16 = @('/Game/IslandStyle/Prototype16/L_WildlifeLab', 'p16', 'PythonScriptPlugin,Water,LandWildlife,AquaticLife,CrabCutout')
    Perf17 = @('/Game/IslandStyle/Prototype17/L_WildlifeLab', 'p17', 'PythonScriptPlugin,Water,LandWildlife,AquaticLife')
}
$choice = $maps[$Mode]
$env:LIFE17_MAP = $choice[0]
$env:LIFE17_LABEL = $choice[1]
$env:LIFE17_TAG = if ($Mode -like 'Perf*') { 'perf' } else { 'capture' }
Invoke-Editor @(
    $project, $env:LIFE17_MAP, '-game', "-ExecutePythonScript=$PSScriptRoot\capture_life17.py",
    "-EnablePlugins=$($choice[2])", '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900'
) "$($Mode.ToLower()).log"

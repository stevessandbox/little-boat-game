param(
    [ValidateSet('Export', 'Build', 'Capture15', 'Capture16', 'Capture17', 'Perf15', 'Perf16', 'Perf17')] [string] $Mode = 'Capture17',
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

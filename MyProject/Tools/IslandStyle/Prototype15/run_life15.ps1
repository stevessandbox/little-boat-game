param(
    [ValidateSet('Export', 'Build', 'CaptureOld', 'CaptureNew', 'PerfOld', 'PerfNew')] [string] $Mode = 'CaptureNew',
    [string] $Engine = 'D:\UnrealEngine\UE_5.9\Engine'
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot\..\..\..").Path
$project = "$root\MyProject.uproject"
$saved = "$root\Saved\IslandStyle\Prototype15"
$editor = "$Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
New-Item -ItemType Directory -Force $saved | Out-Null
$common = @('-unattended', '-nosound', '-nop4', '-NoSplash')
$plugins = 'PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass,LandWildlife,AquaticLife'

function Invoke-Editor([string[]] $flags, [string] $logName) {
    $log = Join-Path $saved $logName
    & $editor @flags @common "-abslog=$log" | Out-Null
    Select-String -CaseSensitive -Path $log -Pattern 'LogPython: LIFE15|LIFE15 |LogPython: Error|Fatal error|Failed to compile|LogLandWildlife' |
        ForEach-Object Line
    if ($LASTEXITCODE) { throw "Life15 $Mode failed ($LASTEXITCODE)" }
    if (Select-String -Quiet -CaseSensitive -Path $log -Pattern 'LogPython: Error') { throw "Life15 $Mode reported a script error" }
}

if ($Mode -eq 'Export') {
    & 'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe' --background --python "$PSScriptRoot\export_crab15.py"
    if ($LASTEXITCODE) { throw "Crab export failed ($LASTEXITCODE)" }
    return
}
if ($Mode -eq 'Build') {
    $env:LIFE15_REBUILD = '1'
    Invoke-Editor @(
        $project, "-ExecutePythonScript=$PSScriptRoot\build_life15.py",
        "-EnablePlugins=$plugins", '-AllowCommandletRendering'
    ) 'build.log'
    return
}

$old = $Mode -in @('CaptureOld', 'PerfOld')
$env:LIFE15_MAP = if ($old) { '/Game/IslandStyle/Prototype14_4/L_WildlifeLab' } else { '/Game/IslandStyle/Prototype15/L_WildlifeLab' }
$env:LIFE15_LABEL = if ($old) { 'old' } else { 'new' }
$env:LIFE15_TAG = if ($Mode -like 'Perf*') { 'perf' } else { 'capture' }
Invoke-Editor @(
    $project, $env:LIFE15_MAP, '-game', "-ExecutePythonScript=$PSScriptRoot\capture_life15.py",
    '-EnablePlugins=PythonScriptPlugin,Water,LandWildlife,AquaticLife', '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900'
) "$($Mode.ToLower()).log"

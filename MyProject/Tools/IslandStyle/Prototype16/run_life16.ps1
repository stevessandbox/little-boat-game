param(
    [ValidateSet('Art', 'Compile', 'Build', 'CaptureOld', 'CaptureNew', 'PerfOld', 'PerfNew', 'Refine', 'Size')] [string] $Mode = 'CaptureNew',
    [string] $Scale = '',
    [string] $Engine = 'D:\UnrealEngine\UE_5.9\Engine'
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot\..\..\..").Path
$project = "$root\MyProject.uproject"
$saved = "$root\Saved\IslandStyle\Prototype16"
$editor = "$Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
New-Item -ItemType Directory -Force $saved | Out-Null
$common = @('-unattended', '-nosound', '-nop4', '-NoSplash')
$plugins = 'PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass,LandWildlife,AquaticLife,CrabCutout'

function Invoke-Editor([string[]] $flags, [string] $logName) {
    $log = Join-Path $saved $logName
    & $editor @flags @common "-abslog=$log" | Out-Null
    Select-String -CaseSensitive -Path $log -Pattern 'LogPython: LIFE16|LIFE16 |LogPython: Error|Fatal error|Failed to compile|LogLandWildlife|CrabCutout' |
        ForEach-Object Line
    if ($LASTEXITCODE) { throw "Life16 $Mode failed ($LASTEXITCODE)" }
    if (Select-String -Quiet -CaseSensitive -Path $log -Pattern 'LogPython: Error') { throw "Life16 $Mode reported a script error" }
}

if ($Mode -eq 'Art') {
    python "$PSScriptRoot\extract_poses16.py"
    if ($LASTEXITCODE) { throw "Art prepare failed ($LASTEXITCODE)" }
    return
}
if ($Mode -eq 'Compile') {
    if (-not $env:UE_SDKS_ROOT -and (Test-Path "$root\Saved\LabSDK")) { $env:UE_SDKS_ROOT = "$root\Saved\LabSDK" }
    & "$Engine\Build\BatchFiles\Build.bat" UnrealEditor Win64 Development "-Project=$project" -Module=CrabCutout -NoHotReloadFromIDE -WaitMutex
    if ($LASTEXITCODE) { throw "Compile failed ($LASTEXITCODE)" }
    return
}
if ($Mode -eq 'Build') {
    $env:LIFE16_REBUILD = '1'
    Invoke-Editor @(
        $project, "-ExecutePythonScript=$PSScriptRoot\build_life16.py",
        "-EnablePlugins=$plugins", '-AllowCommandletRendering'
    ) 'build.log'
    return
}

if ($Mode -in @('Refine', 'Size')) {
    $env:LIFE16_REFINE = if ($Mode -eq 'Size') { 'size' } else { 'proposed' }
    $env:LIFE16_SCALE = $Scale
    Invoke-Editor @(
        $project, '/Game/IslandStyle/Prototype16/L_WildlifeLab', '-game', "-ExecutePythonScript=$PSScriptRoot\capture_refine16.py",
        "-EnablePlugins=PythonScriptPlugin,Water,LandWildlife,AquaticLife,CrabCutout", '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900'
    ) "$($Mode.ToLower()).log"
    return
}

$old = $Mode -in @('CaptureOld', 'PerfOld')
$env:LIFE16_MAP = if ($old) { '/Game/IslandStyle/Prototype15/L_WildlifeLab' } else { '/Game/IslandStyle/Prototype16/L_WildlifeLab' }
$env:LIFE16_LABEL = if ($old) { 'old' } else { 'new' }
$env:LIFE16_TAG = if ($Mode -like 'Perf*') { 'perf' } else { 'capture' }
$enable = if ($old) { 'PythonScriptPlugin,Water,LandWildlife,AquaticLife' } else { 'PythonScriptPlugin,Water,LandWildlife,AquaticLife,CrabCutout' }
Invoke-Editor @(
    $project, $env:LIFE16_MAP, '-game', "-ExecutePythonScript=$PSScriptRoot\capture_life16.py",
    "-EnablePlugins=$enable", '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900'
) "$($Mode.ToLower()).log"

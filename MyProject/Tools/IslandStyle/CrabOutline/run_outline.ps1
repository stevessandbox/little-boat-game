param(
    [ValidateSet('Inspect', 'Compile', 'BuildMaterial', 'Capture', 'Perf', 'Diagnose')] [string] $Mode = 'Capture',
    [string] $Engine = 'D:\UnrealEngine\UE_5.9\Engine'
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot\..\..\..").Path
$project = "$root\MyProject.uproject"
$saved = "$root\Saved\IslandStyle\CrabOutline"
$editor = "$Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
New-Item -ItemType Directory -Force $saved | Out-Null
$common = @('-unattended', '-nosound', '-nop4', '-NoSplash')
$map = '/Game/IslandStyle/Prototype14_4/L_WildlifeLab'
$plugins = 'PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass,LandWildlife,AquaticLife,CrabOutline'

function Invoke-Editor([string[]] $flags, [string] $logName) {
    $log = Join-Path $saved $logName
    & $editor @flags @common "-abslog=$log" | Out-Null
    Select-String -CaseSensitive -Path $log -Pattern 'LogPython: CRABOUTLINE|CRABOUTLINE |LogPython: Error|Fatal error|Failed to compile|CrabOutline:' |
        ForEach-Object Line
    if ($LASTEXITCODE) { throw "CrabOutline $Mode failed ($LASTEXITCODE)" }
    if (Select-String -Quiet -CaseSensitive -Path $log -Pattern 'LogPython: Error') { throw "CrabOutline $Mode reported a script error" }
}

if ($Mode -eq 'Compile') {
    if (-not $env:UE_SDKS_ROOT -and (Test-Path "$root\Saved\LabSDK")) { $env:UE_SDKS_ROOT = "$root\Saved\LabSDK" }
    & "$Engine\Build\BatchFiles\Build.bat" UnrealEditor Win64 Development "-Project=$project" -Module=CrabOutline -NoHotReloadFromIDE -WaitMutex
    if ($LASTEXITCODE) { throw "Compile failed ($LASTEXITCODE)" }
    return
}
if ($Mode -eq 'BuildMaterial') {
    Invoke-Editor @(
        $project, "-ExecutePythonScript=$PSScriptRoot\build_outline_material.py",
        "-EnablePlugins=$plugins", '-AllowCommandletRendering'
    ) 'build_material.log'
    return
}
if ($Mode -eq 'Inspect') {
    Invoke-Editor @(
        $project, "-ExecutePythonScript=$PSScriptRoot\inspect_outline.py",
        "-EnablePlugins=$plugins", '-AllowCommandletRendering'
    ) 'inspect.log'
    return
}

$env:CRABOUTLINE_TAG = $Mode.ToLower()
$script = if ($Mode -eq 'Diagnose') { 'diagnose_flicker.py' } else { 'capture_outline.py' }
Invoke-Editor @(
    $project, $map, '-game', "-ExecutePythonScript=$PSScriptRoot\$script",
    "-EnablePlugins=$plugins", '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900'
) "$($env:CRABOUTLINE_TAG).log"

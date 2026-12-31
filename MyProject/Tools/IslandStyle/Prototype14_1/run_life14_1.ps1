param(
    [ValidateSet('Inspect', 'Compile', 'Repair', 'FixCameras', 'Diagnose', 'CaptureAuthored', 'CaptureDebug', 'Disturb')] [string] $Mode = 'Diagnose',
    [string] $Engine = 'D:\UnrealEngine\UE_5.9\Engine'
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot\..\..\..").Path
$project = "$root\MyProject.uproject"
$saved = "$root\Saved\IslandStyle\Prototype14_1"
$editor = "$Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
New-Item -ItemType Directory -Force $saved | Out-Null
$common = @('-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash')
$map = '/Game/IslandStyle/Prototype14/L_WildlifeLab'

function Invoke-Editor([string[]] $flags, [string] $logName) {
    $log = Join-Path $saved $logName
    & $editor @flags @common "-abslog=$log" | Out-Null
    Select-String -CaseSensitive -Path $log -Pattern 'LogPython: LIFE141|LIFE141 |LogPython: Error|Fatal error|Failed to compile|LogLandWildlife' |
        ForEach-Object Line
    if ($LASTEXITCODE) { throw "Life14_1 $Mode failed ($LASTEXITCODE)" }
    if (Select-String -Quiet -CaseSensitive -Path $log -Pattern 'LogPython: Error') { throw "Life14_1 $Mode reported a script error" }
}

if ($Mode -eq 'Compile') {
    if (-not $env:UE_SDKS_ROOT -and (Test-Path "$root\Saved\LabSDK")) { $env:UE_SDKS_ROOT = "$root\Saved\LabSDK" }
    & "$Engine\Build\BatchFiles\Build.bat" UnrealEditor Win64 Development "-Project=$project" -Module=LandWildlife -NoHotReloadFromIDE -WaitMutex
    if ($LASTEXITCODE) { throw "Compile failed ($LASTEXITCODE)" }
    return
}
if ($Mode -eq 'Repair') {
    Invoke-Editor @(
        $project, "-ExecutePythonScript=$PSScriptRoot\repair_map14_1.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass,LandWildlife,AquaticLife', '-AllowCommandletRendering'
    ) 'repair.log'
    return
}
if ($Mode -eq 'FixCameras') {
    Invoke-Editor @(
        $project, "-ExecutePythonScript=$PSScriptRoot\fix_cameras14_1.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass,LandWildlife,AquaticLife', '-AllowCommandletRendering'
    ) 'camerafix.log'
    return
}
if ($Mode -eq 'Inspect') {
    Invoke-Editor @(
        $project, "-ExecutePythonScript=$PSScriptRoot\inspect_map14_1.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass,LandWildlife,AquaticLife', '-AllowCommandletRendering'
    ) 'inspect.log'
    return
}

$env:LIFE141_TAG = $Mode.ToLower()
$script = if ($Mode -eq 'Diagnose') { 'diagnose_life14_1.py' } else { 'capture_life14_1.py' }
Invoke-Editor @(
    $project, $map, '-game', "-ExecutePythonScript=$PSScriptRoot\$script",
    '-EnablePlugins=PythonScriptPlugin,Water,LandWildlife,AquaticLife', '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900'
) "$($env:LIFE141_TAG).log"

param(
    [ValidateSet('Inspect', 'Compile', 'Export', 'Build', 'Capture', 'Disturb', 'Perf', 'ReviewVerify')] [string] $Mode = 'Capture',
    [string[]] $Only = @(),
    [string] $Engine = 'D:\UnrealEngine\UE_5.9\Engine'
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot\..\..\..").Path
$project = "$root\MyProject.uproject"
$saved = "$root\Saved\IslandStyle\Prototype14"
$editor = "$Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
New-Item -ItemType Directory -Force $saved | Out-Null
$common = @('-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash')

function Invoke-Editor([string[]] $flags, [string] $logName) {
    $log = Join-Path $saved $logName
    & $editor @flags @common "-abslog=$log" | Out-Null
    Select-String -CaseSensitive -Path $log -Pattern 'LogPython: LIFE14|LIFE14 |LogPython: Error|Fatal error|Failed to compile|LogLandWildlife' |
        ForEach-Object Line
    if ($LASTEXITCODE) { throw "Life14 $Mode failed ($LASTEXITCODE)" }
    if (Select-String -Quiet -CaseSensitive -Path $log -Pattern 'LogPython: Error') { throw "Life14 $Mode reported a script error" }
}

if ($Mode -eq 'Compile') {
    if (-not $env:UE_SDKS_ROOT -and (Test-Path "$root\Saved\LabSDK")) { $env:UE_SDKS_ROOT = "$root\Saved\LabSDK" }
    & "$Engine\Build\BatchFiles\Build.bat" UnrealEditor Win64 Development "-Project=$project" -Module=LandWildlife -NoHotReloadFromIDE -WaitMutex
    if ($LASTEXITCODE) { throw "Compile failed ($LASTEXITCODE)" }
    return
}
if ($Mode -eq 'Export') {
    & 'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe' --background --python "$PSScriptRoot\export_crab14.py"
    if ($LASTEXITCODE) { throw "Crab export failed ($LASTEXITCODE)" }
    return
}
if ($Mode -eq 'Inspect') {
    Invoke-Editor @(
        $project, "-ExecutePythonScript=$PSScriptRoot\inspect_life14.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass', '-AllowCommandletRendering'
    ) 'inspect.log'
    return
}
if ($Mode -eq 'Build') {
    $env:LIFE14_REBUILD = '1'
    Invoke-Editor @(
        $project, "-ExecutePythonScript=$PSScriptRoot\build_life14.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass,GeometryScripting,LandWildlife,AquaticLife', '-AllowCommandletRendering'
    ) 'build.log'
    return
}

$env:LIFE14_ONLY = $Only -join ','
$map = '/Game/IslandStyle/Prototype14/L_WildlifeLab'
if ($Mode -eq 'ReviewVerify') {
    Invoke-Editor @(
        $project, $map, '-game', "-ExecutePythonScript=$PSScriptRoot\verify_review14.py",
        '-EnablePlugins=PythonScriptPlugin,Water,LandWildlife,AquaticLife', '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900'
    ) 'reviewverify.log'
    return
}
$env:LIFE14_TAG = $Mode.ToLower()
Invoke-Editor @(
    $project, $map, '-game', "-ExecutePythonScript=$PSScriptRoot\capture_life14.py",
    '-EnablePlugins=PythonScriptPlugin,Water,LandWildlife,AquaticLife', '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900'
) "$($env:LIFE14_TAG).log"

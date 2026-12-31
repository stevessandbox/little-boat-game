param(
    [ValidateSet('Inspect', 'Compile', 'Mesh', 'Build', 'Capture', 'Disturb', 'Perf', 'Diagnose', 'Runtime')] [string] $Mode = 'Capture',
    [string] $Engine = 'D:\UnrealEngine\UE_5.9\Engine'
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot\..\..\..").Path
$project = "$root\MyProject.uproject"
$saved = "$root\Saved\IslandStyle\Prototype14_2"
$editor = "$Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
New-Item -ItemType Directory -Force $saved | Out-Null
$common = @('-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash')
$map = '/Game/IslandStyle/Prototype14_2/L_WildlifeLab'

function Invoke-Editor([string[]] $flags, [string] $logName) {
    $log = Join-Path $saved $logName
    & $editor @flags @common "-abslog=$log" | Out-Null
    Select-String -CaseSensitive -Path $log -Pattern 'LogPython: LIFE142|LIFE142 |LogPython: Error|Fatal error|Failed to compile|LogLandWildlife' |
        ForEach-Object Line
    if ($LASTEXITCODE) { throw "Life14_2 $Mode failed ($LASTEXITCODE)" }
    if (Select-String -Quiet -CaseSensitive -Path $log -Pattern 'LogPython: Error') { throw "Life14_2 $Mode reported a script error" }
}

if ($Mode -eq 'Compile') {
    if (-not $env:UE_SDKS_ROOT -and (Test-Path "$root\Saved\LabSDK")) { $env:UE_SDKS_ROOT = "$root\Saved\LabSDK" }
    & "$Engine\Build\BatchFiles\Build.bat" UnrealEditor Win64 Development "-Project=$project" -Module=LandWildlife -NoHotReloadFromIDE -WaitMutex
    if ($LASTEXITCODE) { throw "Compile failed ($LASTEXITCODE)" }
    return
}
if ($Mode -eq 'Mesh') {
    python -B "$PSScriptRoot\make_print_mesh14_2.py"
    if ($LASTEXITCODE) { throw "Print mesh failed ($LASTEXITCODE)" }
    return
}
if ($Mode -eq 'Inspect') {
    Invoke-Editor @(
        $project, "-ExecutePythonScript=$PSScriptRoot\inspect_life14_2.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass,LandWildlife,AquaticLife', '-AllowCommandletRendering'
    ) 'inspect.log'
    return
}
if ($Mode -eq 'Build') {
    python -B "$PSScriptRoot\make_print_mesh14_2.py"
    $env:LIFE142_REBUILD = '1'
    Invoke-Editor @(
        $project, "-ExecutePythonScript=$PSScriptRoot\build_life14_2.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass,LandWildlife,AquaticLife', '-AllowCommandletRendering'
    ) 'build.log'
    return
}

if ($Mode -eq 'Runtime') {
    Invoke-Editor @(
        $project, $map, '-game', "-ExecutePythonScript=$PSScriptRoot\diagnose_life14_2.py",
        '-EnablePlugins=PythonScriptPlugin,Water,LandWildlife,AquaticLife', '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900'
    ) 'runtime.log'
    return
}

$env:LIFE142_TAG = $Mode.ToLower()
Invoke-Editor @(
    $project, $map, '-game', "-ExecutePythonScript=$PSScriptRoot\capture_life14_2.py",
    '-EnablePlugins=PythonScriptPlugin,Water,LandWildlife,AquaticLife', '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900'
) "$($env:LIFE142_TAG).log"

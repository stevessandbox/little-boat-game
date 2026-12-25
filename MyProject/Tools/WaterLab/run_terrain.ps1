param(
    [ValidateSet('Build','Capture','HideCapture','Play','HidePlay','Bench','HideBench','ContactOn','ContactOff')] [string] $Mode = 'Capture',
    [string] $Editor = 'D:\UnrealEngine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
)
$ErrorActionPreference = 'Stop'
$project = (Resolve-Path "$PSScriptRoot\..\..\MyProject.uproject").Path
$tools = $PSScriptRoot
$saved = Join-Path (Split-Path $project) 'Saved'
$map = '/Game/WaterLab_v07Terrain/L_WaterLab_v07Terrain'

function Invoke-Editor([string[]] $flags) {
    $report = & $Editor @flags | Select-String 'LogPython:|Terrain contact|Wrote |Error:|Failed to compile|Fatal error|cycle detected|ContactAmount'
    $report | ForEach-Object { $_.Line }
    $errors = $report | Where-Object { $_ -match 'Error:|Failed to compile|cycle detected' -and $_ -notmatch 'HttpListener unable to bind|MCP server listener could not start' }
    if ($LASTEXITCODE -or $errors) {
        throw "WaterLab v07Terrain $Mode failed ($LASTEXITCODE); inspect the Unreal log"
    }
}

if ($Mode -eq 'Build') {
    Invoke-Editor @($project, '-run=pythonscript', "-script=$tools\build_terrain.py",
        '-EnablePlugins=GeometryScripting,PythonScriptPlugin,EditorScriptingUtilities',
        '-AllowCommandletRendering', '-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash',
        '-stdout', '-FullStdOutLogOutput')
    return
}

if ($Mode -eq 'ContactOn' -or $Mode -eq 'ContactOff') {
    $extra = @()
    if ($Mode -eq 'ContactOff') { $extra = @('-TerrainHide') }
    Invoke-Editor (@($project, '-run=pythonscript', "-script=$tools\set_terrain_contact.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities',
        '-unattended', '-nosound', '-nop4', '-NoSplash', '-stdout', '-FullStdOutLogOutput') + $extra)
    return
}

if ($Mode -eq 'Capture' -or $Mode -eq 'HideCapture') {
    $extra = @()
    if ($Mode -eq 'HideCapture') { $extra = @('-TerrainHide') }
    Invoke-Editor (@($project, '-run=pythonscript', "-script=$tools\capture_terrain.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities',
        '-AllowCommandletRendering', '-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash',
        '-stdout', '-FullStdOutLogOutput', '-dpcvars=r.CustomDepth=2') + $extra)
    return
}

$playOut = Join-Path $saved $(if ($Mode -eq 'HidePlay') { 'WaterLab_v07Terrain_review\play_hide' } elseif ($Mode -eq 'Play') { 'WaterLab_v07Terrain_review\play_contact' } elseif ($Mode -eq 'HideBench') { 'WaterLab_v07Terrain_review\bench_hide' } else { 'WaterLab_v07Terrain_review\bench_contact' })
New-Item -ItemType Directory -Force -Path $playOut | Out-Null
$flags = @($project, $map, '-game', '-dx12', '-RenderOffscreen', '-Windowed', '-ForceRes',
    '-NoVSync', '-nosound', '-unattended', '-nop4', '-NoSplash', '-stdout', '-FullStdOutLogOutput',
    '-dpcvars=r.CustomDepth=2', '-DisablePlugins=SailorPrototype',
    '-ExecCmds=r.ScreenPercentage 100,t.MaxFPS 0,r.VSync 0',
    "-UserDir=$playOut\UserDir")
if ($Mode -eq 'Play' -or $Mode -eq 'HidePlay') {
    $flags += '-ResX=1920', '-ResY=1080', '-csvCaptureFrames=720', '-csvGpuStats', '-Benchmark', '-Seconds=24'
} else {
    $flags += '-ResX=1920', '-ResY=1080', '-Benchmark', '-Seconds=12'
}
& $Editor @flags | Out-Null
if ($LASTEXITCODE) { throw "WaterLab v07Terrain $Mode failed ($LASTEXITCODE)" }
if ($Mode -eq 'Play' -or $Mode -eq 'HidePlay') {
    $csv = Get-ChildItem -Recurse "$playOut\UserDir\Saved\Profiling\CSV" -Filter *.csv | Select-Object -First 1
    if (-not $csv) { throw "No Play CSV for $Mode" }
    Write-Output "CSV $($csv.FullName)"
}

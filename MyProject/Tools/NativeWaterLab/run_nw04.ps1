param(
    [ValidateSet('Build','Capture','Diag','Bench','BenchOcean')] [string] $Mode = 'Capture',
    [string] $Editor = 'D:\UnrealEngine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
)
$ErrorActionPreference = 'Stop'
$project = (Resolve-Path "$PSScriptRoot\..\..\MyProject.uproject").Path
$tools = $PSScriptRoot
$saved = Join-Path (Split-Path $project) 'Saved'
$map = '/Game/NativeWaterLab/L_NW04_NearshoreWash'

function Invoke-Editor([string[]] $flags) {
    $report = & $Editor @flags | Select-String 'LogPython:|NW04|Wrote |Error:|Failed to compile|Fatal error|cycle detected'
    $report | ForEach-Object { $_.Line }
    $errors = $report | Where-Object { $_ -match 'Error:|Failed to compile|cycle detected' -and $_ -notmatch 'HttpListener unable to bind|MCP server listener could not start' }
    if ($LASTEXITCODE -or $errors) {
        throw "NativeWaterLab NW04 $Mode failed ($LASTEXITCODE); inspect the Unreal log"
    }
}

if ($Mode -eq 'Build') {
    Invoke-Editor @($project, "-ExecutePythonScript=$tools\build_nw04.py",
        '-EnablePlugins=Water,NativeWaterLab,PythonScriptPlugin,EditorScriptingUtilities,GeometryScripting',
        '-AllowCommandletRendering', '-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash',
        '-stdout', '-FullStdOutLogOutput')
    return
}

if ($Mode -eq 'Diag') {
    Invoke-Editor @($project, "-ExecutePythonScript=$tools\diag_nw04.py",
        '-EnablePlugins=Water,NativeWaterLab,PythonScriptPlugin,EditorScriptingUtilities',
        '-AllowCommandletRendering', '-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash',
        '-stdout', '-FullStdOutLogOutput')
    return
}

if ($Mode -eq 'Capture') {
    $out = Join-Path $saved 'NativeWaterLab_NW04\captures'
    New-Item -ItemType Directory -Force -Path $out | Out-Null
    $started = Get-Date
    Invoke-Editor @($project, "-ExecutePythonScript=$tools\capture_nw04.py",
        '-EnablePlugins=Water,NativeWaterLab,PythonScriptPlugin,EditorScriptingUtilities',
        '-AllowCommandletRendering', '-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash',
        '-stdout', '-FullStdOutLogOutput')
    $shots = Get-ChildItem $out -Filter *.png -ErrorAction SilentlyContinue
    if (-not $shots -or ($shots | Where-Object { $_.LastWriteTime -lt $started })) {
        throw "NativeWaterLab NW04 Capture produced no fresh captures in $out"
    }
    Write-Output "Captures $($shots.Count) in $out"
    return
}

$playOut = Join-Path $saved ("NativeWaterLab_NW04\" + $(if ($Mode -eq 'BenchOcean') { 'bench_ocean' } else { 'bench' }))
New-Item -ItemType Directory -Force -Path $playOut | Out-Null
$exec = 'r.ScreenPercentage 100,t.MaxFPS 0,r.VSync 0,r.Water.OverrideWavesTime -1'
$flags = @($project, $map, '-game', '-dx12', '-RenderOffscreen', '-Windowed', '-ForceRes',
    '-NoVSync', '-nosound', '-unattended', '-nop4', '-NoSplash', '-stdout', '-FullStdOutLogOutput',
    "-ExecCmds=$exec",
    "-UserDir=$playOut\UserDir",
    '-ResX=1920', '-ResY=1080', '-csvCaptureFrames=300', '-csvGpuStats', '-Benchmark', '-Seconds=12')
if ($Mode -eq 'BenchOcean') {
    $flags += '-NW04DisableWash'
}
& $Editor @flags | Out-Null
if ($LASTEXITCODE) { throw "NativeWaterLab NW04 $Mode failed ($LASTEXITCODE)" }
$csv = Get-ChildItem -Recurse "$playOut\UserDir\Saved\Profiling\CSV" -Filter *.csv | Sort-Object LastWriteTime | Select-Object -Last 1
if (-not $csv) { throw 'No Bench CSV' }
Write-Output "CSV $($csv.FullName)"

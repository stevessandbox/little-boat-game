param(
    [ValidateSet('Probe','ProbeNW01','Build','Capture','Apply','Analyze','Bench','BenchNW01')] [string] $Mode = 'Capture',
    [string] $Experiment = 'baseline',
    [string] $Debug = '',
    [string] $Editor = 'D:\UnrealEngine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
)
$ErrorActionPreference = 'Stop'
$project = (Resolve-Path "$PSScriptRoot\..\..\MyProject.uproject").Path
$tools = $PSScriptRoot
$saved = Join-Path (Split-Path $project) 'Saved'
$map = '/Game/NativeWaterLab/L_NW05_Horizon'

function Invoke-Editor([string[]] $flags) {
    $report = & $Editor @flags | Select-String 'LogPython:|NW05|Wrote |Error:|Failed to compile|Fatal error|cycle detected'
    $report | ForEach-Object { $_.Line }
    $errors = $report | Where-Object { $_ -match 'Error:|Failed to compile|cycle detected' -and $_ -notmatch 'HttpListener unable to bind|MCP server listener could not start' }
    if ($LASTEXITCODE -or $errors) {
        throw "NativeWaterLab NW05 $Mode failed ($LASTEXITCODE); inspect the Unreal log"
    }
}

if ($Mode -eq 'ProbeNW01' -or $Mode -eq 'Probe') {
    $target = $(if ($Mode -eq 'ProbeNW01') { '/Game/NativeWaterLab/L_NW01_Ocean' } else { $map })
    Invoke-Editor @($project, "-ExecutePythonScript=$tools\probe_nw05.py",
        "-NW05Map=$target",
        '-EnablePlugins=Water,PythonScriptPlugin,EditorScriptingUtilities',
        '-unattended', '-nosound', '-nop4', '-NoSplash', '-stdout', '-FullStdOutLogOutput')
    return
}

if ($Mode -eq 'Build') {
    Invoke-Editor @($project, "-ExecutePythonScript=$tools\build_nw05.py",
        '-EnablePlugins=Water,PythonScriptPlugin,EditorScriptingUtilities',
        '-AllowCommandletRendering', '-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash',
        '-stdout', '-FullStdOutLogOutput')
    return
}

if ($Mode -eq 'Analyze') {
    python -B "$tools\analyze_nw05.py"
    if ($LASTEXITCODE) { throw "NativeWaterLab NW05 Analyze failed ($LASTEXITCODE)" }
    return
}

if ($Mode -eq 'Apply') {
    Invoke-Editor @($project, "-ExecutePythonScript=$tools\apply_nw05.py",
        '-EnablePlugins=Water,PythonScriptPlugin,EditorScriptingUtilities',
        '-AllowCommandletRendering', '-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash',
        '-stdout', '-FullStdOutLogOutput')
    return
}

if ($Mode -eq 'Capture') {
    $leaf = $(if ($Debug) { $Debug } else { 'lit' })
    $out = Join-Path $saved "NativeWaterLab_NW05\$Experiment\$leaf"
    New-Item -ItemType Directory -Force -Path $out | Out-Null
    $started = Get-Date
    $flags = @($project, "-ExecutePythonScript=$tools\capture_nw05.py",
        "-NW05Experiment=$Experiment",
        '-EnablePlugins=Water,PythonScriptPlugin,EditorScriptingUtilities',
        '-AllowCommandletRendering', '-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash',
        '-stdout', '-FullStdOutLogOutput')
    if ($Debug) { $flags += "-NW05Debug=$Debug" }
    Invoke-Editor $flags
    $shots = Get-ChildItem $out -Filter *.png -ErrorAction SilentlyContinue
    if (-not $shots -or ($shots | Where-Object { $_.LastWriteTime -lt $started })) {
        throw "NativeWaterLab NW05 Capture produced no fresh captures in $out"
    }
    Write-Output "Captures $($shots.Count) in $out"
    return
}

$benchMap = $(if ($Mode -eq 'BenchNW01') { '/Game/NativeWaterLab/L_NW01_Ocean' } else { $map })
$playOut = Join-Path $saved $(if ($Mode -eq 'BenchNW01') { 'NativeWaterLab_NW05\bench_nw01' } else { 'NativeWaterLab_NW05\bench' })
New-Item -ItemType Directory -Force -Path $playOut | Out-Null
$flags = @($project, $benchMap, '-game', '-dx12', '-RenderOffscreen', '-Windowed', '-ForceRes',
    '-NoVSync', '-nosound', '-unattended', '-nop4', '-NoSplash', '-stdout', '-FullStdOutLogOutput',
    '-ExecCmds=r.ScreenPercentage 100,t.MaxFPS 0,r.VSync 0,r.Water.OverrideWavesTime -1',
    "-UserDir=$playOut\UserDir",
    '-ResX=1920', '-ResY=1080', '-csvCaptureFrames=300', '-csvGpuStats', '-Benchmark', '-Seconds=12')
& $Editor @flags | Out-Null
if ($LASTEXITCODE) { throw "NativeWaterLab NW05 $Mode failed ($LASTEXITCODE)" }
$csv = Get-ChildItem -Recurse "$playOut\UserDir\Saved\Profiling\CSV" -Filter *.csv | Sort-Object LastWriteTime | Select-Object -Last 1
if (-not $csv) { throw 'No Bench CSV' }
Write-Output "CSV $($csv.FullName)"

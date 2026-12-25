param(
    [ValidateSet('Build','Rebuild','Capture','CaptureBaseline','Diag','Bench','Adjust')] [string] $Mode = 'Capture',
    [string] $Editor = 'D:\UnrealEngine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
)
$ErrorActionPreference = 'Stop'
$project = (Resolve-Path "$PSScriptRoot\..\..\MyProject.uproject").Path
$tools = $PSScriptRoot
$saved = Join-Path (Split-Path $project) 'Saved'
$map = '/Game/NativeWaterLab/L_NW01_Ocean'

function Invoke-Editor([string[]] $flags) {
    $report = & $Editor @flags | Select-String 'LogPython:|NW01|Wrote |Error:|Failed to compile|Fatal error|cycle detected'
    $report | ForEach-Object { $_.Line }
    $errors = $report | Where-Object { $_ -match 'Error:|Failed to compile|cycle detected' -and $_ -notmatch 'HttpListener unable to bind|MCP server listener could not start' }
    if ($LASTEXITCODE -or $errors) {
        throw "NativeWaterLab $Mode failed ($LASTEXITCODE); inspect the Unreal log"
    }
}

if ($Mode -eq 'Rebuild') {
    $content = Join-Path (Split-Path $project) 'Content\NativeWaterLab'
    if (Test-Path $content) {
        Remove-Item -Recurse -Force $content
    }
    $Mode = 'Build'
}

if ($Mode -eq 'Build') {
    # Water body mesh rebuilds require a rendering editor. The pythonscript
    # commandlet skips UpdateWaterBodyRenderData, which leaves the factory
    # 200 m ocean island hole in the saved map.
    Invoke-Editor @($project, "-ExecutePythonScript=$tools\build_nw01.py",
        '-EnablePlugins=Water,PythonScriptPlugin,EditorScriptingUtilities',
        '-AllowCommandletRendering', '-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash',
        '-stdout', '-FullStdOutLogOutput')
    return
}

if ($Mode -eq 'Adjust') {
    Invoke-Editor @($project, "-ExecutePythonScript=$tools\adjust_nw01.py",
        '-EnablePlugins=Water,PythonScriptPlugin,EditorScriptingUtilities',
        '-AllowCommandletRendering', '-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash',
        '-stdout', '-FullStdOutLogOutput')
    return
}

if ($Mode -eq 'Diag') {
    Invoke-Editor @($project, '-run=pythonscript', "-script=$tools\diag_nw01.py",
        '-EnablePlugins=Water,PythonScriptPlugin,EditorScriptingUtilities',
        '-unattended', '-nosound', '-nop4', '-NoSplash', '-stdout', '-FullStdOutLogOutput')
    return
}

if ($Mode -eq 'Capture' -or $Mode -eq 'CaptureBaseline') {
    $extra = @()
    $out = Join-Path $saved $(if ($Mode -eq 'CaptureBaseline') { 'NativeWaterLab_NW01\baseline' } else { 'NativeWaterLab_NW01\review' })
    if ($Mode -eq 'CaptureBaseline') { $extra = @('-NW01Baseline') }
    New-Item -ItemType Directory -Force -Path $out | Out-Null
    $started = Get-Date
    Invoke-Editor (@($project, "-ExecutePythonScript=$tools\capture_nw01.py",
        '-EnablePlugins=Water,PythonScriptPlugin,EditorScriptingUtilities',
        '-AllowCommandletRendering', '-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash',
        '-stdout', '-FullStdOutLogOutput') + $extra)
    $shots = Get-ChildItem $out -Filter *.png -ErrorAction SilentlyContinue
    if (-not $shots -or ($shots | Where-Object { $_.LastWriteTime -lt $started })) {
        throw "NativeWaterLab $Mode produced no fresh captures in $out"
    }
    Write-Output "Captures $($shots.Count) in $out"
    return
}

$playOut = Join-Path $saved 'NativeWaterLab_NW01\bench'
New-Item -ItemType Directory -Force -Path $playOut | Out-Null
$flags = @($project, $map, '-game', '-dx12', '-RenderOffscreen', '-Windowed', '-ForceRes',
    '-NoVSync', '-nosound', '-unattended', '-nop4', '-NoSplash', '-stdout', '-FullStdOutLogOutput',
    '-ExecCmds=r.ScreenPercentage 100,t.MaxFPS 0,r.VSync 0,r.Water.OverrideWavesTime -1',
    "-UserDir=$playOut\UserDir",
    '-ResX=1920', '-ResY=1080', '-csvCaptureFrames=300', '-csvGpuStats', '-Benchmark', '-Seconds=12')
& $Editor @flags | Out-Null
if ($LASTEXITCODE) { throw "NativeWaterLab Bench failed ($LASTEXITCODE)" }
$csv = Get-ChildItem -Recurse "$playOut\UserDir\Saved\Profiling\CSV" -Filter *.csv | Select-Object -First 1
if (-not $csv) { throw 'No Bench CSV' }
Write-Output "CSV $($csv.FullName)"

param(
    [ValidateSet('Build','RebuildMaterial','Capture','Motion','Query','PlayA','PlayD')] [string] $Mode = 'Capture',
    [string] $Editor = 'D:\UnrealEngine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
)
$ErrorActionPreference = 'Stop'
$project = (Resolve-Path "$PSScriptRoot\..\..\MyProject.uproject").Path
$tools = $PSScriptRoot
$saved = Join-Path (Split-Path $project) 'Saved'
$map = '/Game/WaterLab_v083ShallowWaves/L_WaterLab_v083ShallowWaves'
$experiments = @('A_baseline','B_vertical','C_horizontal','D_combined','E_runup')

function Invoke-Editor([string[]] $flags) {
    $report = & $Editor @flags | Select-String 'LogPython:|Shallow wave|Wrote |Error:|Failed to compile|Fatal error|cycle detected'
    $report | ForEach-Object { $_.Line }
    $errors = $report | Where-Object { $_ -match 'Error:|cycle detected' -and $_ -notmatch 'HttpListener unable to bind|MCP server listener could not start' }
    if ($LASTEXITCODE -or $errors) {
        throw "WaterLab v083ShallowWaves $Mode failed ($LASTEXITCODE); inspect the Unreal log"
    }
}

if ($Mode -eq 'Build') {
    Invoke-Editor @($project, '-run=pythonscript', "-script=$tools\build_shallow_waves.py",
        '-EnablePlugins=GeometryScripting,PythonScriptPlugin,EditorScriptingUtilities',
        '-AllowCommandletRendering', '-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash',
        '-stdout', '-FullStdOutLogOutput')
    return
}

if ($Mode -eq 'RebuildMaterial') {
    Invoke-Editor @($project, '-run=pythonscript', "-script=$tools\build_shallow_waves.py",
        '-ShallowRebuildMaterial',
        '-EnablePlugins=GeometryScripting,PythonScriptPlugin,EditorScriptingUtilities',
        '-AllowCommandletRendering', '-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash',
        '-stdout', '-FullStdOutLogOutput')
    return
}

if ($Mode -eq 'Query') {
    Invoke-Editor @($project, '-run=pythonscript', "-script=$tools\query_shallow_waves.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities',
        '-unattended', '-nosound', '-nop4', '-NoSplash', '-stdout', '-FullStdOutLogOutput')
    return
}

if ($Mode -eq 'Capture' -or $Mode -eq 'Motion') {
    foreach ($experiment in $experiments) {
        $extra = @()
        if ($Mode -eq 'Motion') { $extra = @('-ShallowMotion') }
        Invoke-Editor (@($project, '-run=pythonscript', "-script=$tools\capture_shallow_waves.py",
            "-ShallowExperiment=$experiment",
            '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities',
            '-AllowCommandletRendering', '-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash',
            '-stdout', '-FullStdOutLogOutput', '-dpcvars=r.CustomDepth=2') + $extra)
    }
    return
}

$playOut = Join-Path $saved $(if ($Mode -eq 'PlayD') { 'WaterLab_v083ShallowWaves\play_d' } else { 'WaterLab_v083ShallowWaves\play_a' })
New-Item -ItemType Directory -Force -Path $playOut | Out-Null
$flags = @($project, $map, '-game', '-dx12', '-RenderOffscreen', '-Windowed', '-ForceRes',
    '-NoVSync', '-nosound', '-unattended', '-nop4', '-NoSplash', '-stdout', '-FullStdOutLogOutput',
    '-dpcvars=r.CustomDepth=2', '-DisablePlugins=SailorPrototype',
    '-ExecCmds=r.ScreenPercentage 100,t.MaxFPS 0,r.VSync 0',
    "-UserDir=$playOut\UserDir",
    '-ResX=1920', '-ResY=1080', '-csvCaptureFrames=720', '-csvGpuStats', '-Benchmark', '-Seconds=24',
    '-ShoalDump')
if ($Mode -eq 'PlayD') {
    $flags += '-ShoalV=0.85'
    $flags += '-ShoalH=0.70'
}
& $Editor @flags | Out-Null
if ($LASTEXITCODE) { throw "WaterLab v083ShallowWaves $Mode failed ($LASTEXITCODE)" }
$csv = Get-ChildItem -Recurse "$playOut\UserDir\Saved\Profiling\CSV" -Filter *.csv |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $csv) { throw "No Play CSV for $Mode" }
Write-Output "CSV $($csv.FullName)"

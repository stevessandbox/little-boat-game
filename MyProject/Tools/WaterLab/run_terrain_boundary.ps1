param(
    [ValidateSet('Build','RebuildMaterial','CaptureBaseline','CaptureClip','CaptureClipOff','CaptureHidden','MotionBaseline','MotionClip','Play')] [string] $Mode = 'CaptureClip',
    [string] $Editor = 'D:\UnrealEngine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
)
$ErrorActionPreference = 'Stop'
$project = (Resolve-Path "$PSScriptRoot\..\..\MyProject.uproject").Path
$tools = $PSScriptRoot
$saved = Join-Path (Split-Path $project) 'Saved'
$map = '/Game/WaterLab_v084TerrainBoundary/L_WaterLab_v084TerrainBoundary'

function Invoke-Editor([string[]] $flags) {
    $report = & $Editor @flags | Select-String 'LogPython:|Terrain boundary|Wrote |Error:|Failed to compile|Fatal error|cycle detected'
    $report | ForEach-Object { $_.Line }
    $errors = $report | Where-Object { $_ -match 'Error:|cycle detected' -and $_ -notmatch 'HttpListener unable to bind|MCP server listener could not start' }
    if ($LASTEXITCODE -or $errors) {
        throw "WaterLab v084TerrainBoundary $Mode failed ($LASTEXITCODE); inspect the Unreal log"
    }
}

if ($Mode -eq 'Build') {
    Invoke-Editor @($project, '-run=pythonscript', "-script=$tools\build_terrain_boundary.py",
        '-EnablePlugins=GeometryScripting,PythonScriptPlugin,EditorScriptingUtilities',
        '-AllowCommandletRendering', '-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash',
        '-stdout', '-FullStdOutLogOutput')
    return
}

if ($Mode -eq 'RebuildMaterial') {
    Invoke-Editor @($project, '-run=pythonscript', "-script=$tools\build_terrain_boundary.py",
        '-BoundaryRebuildMaterial',
        '-EnablePlugins=GeometryScripting,PythonScriptPlugin,EditorScriptingUtilities',
        '-AllowCommandletRendering', '-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash',
        '-stdout', '-FullStdOutLogOutput')
    return
}

if ($Mode -like 'Capture*' -or $Mode -like 'Motion*') {
    $pass = 'clip'
    $extra = @()
    if ($Mode -eq 'CaptureBaseline' -or $Mode -eq 'MotionBaseline') { $pass = 'baseline' }
    if ($Mode -eq 'CaptureClipOff') { $pass = 'clipoff' }
    if ($Mode -eq 'CaptureHidden') { $pass = 'clip'; $extra += '-BoundaryHidden' }
    if ($Mode -like 'Motion*') { $extra += '-BoundaryMotion' }
    Invoke-Editor (@($project, '-run=pythonscript', "-script=$tools\capture_terrain_boundary.py",
        "-BoundaryPass=$pass",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities',
        '-AllowCommandletRendering', '-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash',
        '-stdout', '-FullStdOutLogOutput', '-dpcvars=r.CustomDepth=2') + $extra)
    return
}

$playOut = Join-Path $saved 'WaterLab_v084TerrainBoundary\play'
New-Item -ItemType Directory -Force -Path $playOut | Out-Null
$flags = @($project, $map, '-game', '-dx12', '-RenderOffscreen', '-Windowed', '-ForceRes',
    '-NoVSync', '-nosound', '-unattended', '-nop4', '-NoSplash', '-stdout', '-FullStdOutLogOutput',
    '-dpcvars=r.CustomDepth=2', '-DisablePlugins=SailorPrototype',
    '-ExecCmds=r.ScreenPercentage 100,t.MaxFPS 0,r.VSync 0',
    "-UserDir=$playOut\UserDir",
    '-ResX=1920', '-ResY=1080', '-csvCaptureFrames=720', '-csvGpuStats', '-Benchmark', '-Seconds=24')
& $Editor @flags | Out-Null
if ($LASTEXITCODE) { throw "WaterLab v084TerrainBoundary $Mode failed ($LASTEXITCODE)" }
$csv = Get-ChildItem -Recurse "$playOut\UserDir\Saved\Profiling\CSV" -Filter *.csv |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $csv) { throw "No Play CSV for $Mode" }
Write-Output "CSV $($csv.FullName)"

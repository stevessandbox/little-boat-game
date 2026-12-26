param(
    [ValidateSet('Build','Play','Probe')] [string] $Mode = 'Play',
    [string] $Editor = 'D:\UnrealEngine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
)
$ErrorActionPreference = 'Stop'
$project = (Resolve-Path "$PSScriptRoot\..\..\MyProject.uproject").Path
$tools = $PSScriptRoot
$saved = Join-Path (Split-Path $project) 'Saved'
$map = '/Game/WaterLab_v085HybridWater/L_WaterLab_v085HybridWater'

function Invoke-Editor([string[]] $flags) {
    $report = & $Editor @flags | Select-String 'LogPython:|Hybrid water|Wrote |Error:|Failed to compile|Fatal error|cycle detected'
    $report | ForEach-Object { $_.Line }
    $built = $report | Where-Object { $_ -match 'Hybrid water built:' }
    $errors = $report | Where-Object { $_ -match 'Error:|cycle detected' -and $_ -notmatch 'HttpListener unable to bind|MCP server listener could not start|GEngine not initialized' }
    if (($LASTEXITCODE -and -not $built) -or $errors) {
        throw "WaterLab v085HybridWater $Mode failed ($LASTEXITCODE); inspect the Unreal log"
    }
}

if ($Mode -eq 'Build') {
    Invoke-Editor @($project, '-run=pythonscript', "-script=$tools\build_hybrid_water.py",
        '-EnablePlugins=GeometryScripting,PythonScriptPlugin,EditorScriptingUtilities,Water,WaterLabHybrid',
        '-AllowCommandletRendering', '-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash',
        '-stdout', '-FullStdOutLogOutput')
    return
}

$playOut = Join-Path $saved 'WaterLab_v085HybridWater\play'
New-Item -ItemType Directory -Force -Path $playOut | Out-Null
$flags = @($project, $map, '-game', '-dx12', '-RenderOffscreen', '-Windowed', '-ForceRes',
    '-NoVSync', '-nosound', '-unattended', '-nop4', '-NoSplash', '-stdout', '-FullStdOutLogOutput',
    '-dpcvars=r.CustomDepth=2', '-DisablePlugins=SailorPrototype',
    '-ExecCmds=r.ScreenPercentage 100,t.MaxFPS 0,r.VSync 0',
    "-UserDir=$playOut\UserDir",
    '-ResX=1920', '-ResY=1080', '-csvCaptureFrames=720', '-csvGpuStats', '-Benchmark', '-Seconds=20')
& $Editor @flags | Out-Null
if ($LASTEXITCODE) { throw "WaterLab v085HybridWater $Mode failed ($LASTEXITCODE)" }
$csv = Get-ChildItem -Recurse "$playOut\UserDir\Saved\Profiling\CSV" -Filter *.csv |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $csv) { throw "No Play CSV for $Mode" }
Write-Output "CSV $($csv.FullName)"

param(
    [ValidateSet('Build','Capture','Bench')] [string] $Mode = 'Capture',
    [string] $Editor = 'D:\UnrealEngine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
)
$ErrorActionPreference = 'Stop'
$project = (Resolve-Path "$PSScriptRoot\..\..\MyProject.uproject").Path
$tools = $PSScriptRoot
$saved = Join-Path (Split-Path $project) 'Saved'
$map = '/Game/StylisedWaterLab/L_SW01_StylisedWater'

function Invoke-Editor([string[]] $flags) {
    $report = & $Editor @flags | Select-String 'LogPython:|SW01|Wrote |Error:|Failed to compile|Fatal error|cycle detected'
    $report | ForEach-Object { $_.Line }
    $errors = $report | Where-Object { $_ -match 'Error:|Failed to compile|cycle detected' -and $_ -notmatch 'HttpListener unable to bind|MCP server listener could not start' }
    if ($LASTEXITCODE -or $errors) {
        throw "StylisedWaterLab $Mode failed ($LASTEXITCODE); inspect the Unreal log"
    }
}

if ($Mode -eq 'Build') {
    Invoke-Editor @($project, "-ExecutePythonScript=$tools\build_sw01.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,GeometryScripting,StylisedWaterLab',
        '-AllowCommandletRendering', '-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash',
        '-stdout', '-FullStdOutLogOutput')
    return
}

if ($Mode -eq 'Capture') {
    $out = Join-Path $saved 'StylisedWaterLab_SW01\captures'
    New-Item -ItemType Directory -Force -Path $out | Out-Null
    $started = Get-Date
    Invoke-Editor @($project, "-ExecutePythonScript=$tools\capture_sw01.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,StylisedWaterLab',
        '-AllowCommandletRendering', '-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash',
        '-stdout', '-FullStdOutLogOutput')
    $shots = Get-ChildItem $out -Filter *.png -ErrorAction SilentlyContinue
    if (-not $shots -or ($shots | Where-Object { $_.LastWriteTime -lt $started })) {
        throw "StylisedWaterLab Capture produced no fresh captures in $out"
    }
    Write-Output "Captures $($shots.Count) in $out"
    return
}

$playOut = Join-Path $saved 'StylisedWaterLab_SW01\bench'
New-Item -ItemType Directory -Force -Path $playOut | Out-Null
$flags = @($project, $map, '-game', '-dx12', '-RenderOffscreen', '-Windowed', '-ForceRes',
    '-NoVSync', '-nosound', '-unattended', '-nop4', '-NoSplash', '-stdout', '-FullStdOutLogOutput',
    '-ExecCmds=r.ScreenPercentage 100,t.MaxFPS 0,r.VSync 0',
    "-UserDir=$playOut\UserDir",
    '-ResX=1920', '-ResY=1080', '-csvCaptureFrames=300', '-csvGpuStats', '-Benchmark', '-Seconds=12')
& $Editor @flags | Out-Null
if ($LASTEXITCODE) { throw "StylisedWaterLab Bench failed ($LASTEXITCODE)" }
python -B "$tools\summarize_sw01_bench.py"
if ($LASTEXITCODE) { throw "StylisedWaterLab Bench summary failed" }

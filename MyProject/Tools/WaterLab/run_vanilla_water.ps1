param(
    [ValidateSet('Build','Capture','Play','Dump')] [string] $Mode = 'Capture',
    [string] $Editor = 'D:\UnrealEngine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
)
$ErrorActionPreference = 'Stop'
$project = (Resolve-Path "$PSScriptRoot\..\..\MyProject.uproject").Path
$tools = $PSScriptRoot
$saved = Join-Path (Split-Path $project) 'Saved'
$map = '/Game/WaterLab_v086VanillaWater/L_WaterLab_v086VanillaWater'

function Invoke-Editor([string[]] $flags) {
    $report = & $Editor @flags | Select-String 'LogPython:|Vanilla water|Wrote |Error:|Failed to compile|Fatal error|cycle detected'
    $report | ForEach-Object { $_.Line }
    $built = $report | Where-Object { $_ -match 'Vanilla water built:|Vanilla water captures written|Vanilla water dump' }
    $errors = $report | Where-Object { $_ -match 'Error:|cycle detected' -and $_ -notmatch 'HttpListener unable to bind|MCP server listener could not start|GEngine not initialized' }
    if (($LASTEXITCODE -and -not $built) -or $errors) {
        throw "WaterLab v086VanillaWater $Mode failed ($LASTEXITCODE); inspect the Unreal log"
    }
}

if ($Mode -eq 'Build') {
    Invoke-Editor @($project, "-ExecutePythonScript=$tools\build_vanilla_water.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass',
        '-AllowCommandletRendering', '-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash',
        '-stdout', '-FullStdOutLogOutput')
    return
}

if ($Mode -eq 'Capture') {
    Invoke-Editor @($project, "-ExecutePythonScript=$tools\capture_vanilla_water.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass',
        '-AllowCommandletRendering', '-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash',
        '-stdout', '-FullStdOutLogOutput')
    return
}

if ($Mode -eq 'Dump') {
    Invoke-Editor @($project, "-ExecutePythonScript=$tools\dump_vanilla_water.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass',
        '-unattended', '-nosound', '-nop4', '-NoSplash',
        '-stdout', '-FullStdOutLogOutput')
    return
}

$playOut = Join-Path $saved 'WaterLab_v086VanillaWater\play'
New-Item -ItemType Directory -Force -Path $playOut | Out-Null
$flags = @($project, $map, '-game', '-dx12', '-RenderOffscreen', '-Windowed', '-ForceRes',
    '-NoVSync', '-nosound', '-unattended', '-nop4', '-NoSplash', '-stdout', '-FullStdOutLogOutput',
    '-DisablePlugins=SailorPrototype,WaterLabHybrid,WaterLabLagoon,WaterLabWaves',
    '-ExecCmds=r.ScreenPercentage 100,t.MaxFPS 0,r.VSync 0',
    "-UserDir=$playOut\UserDir",
    '-ResX=1920', '-ResY=1080', '-csvCaptureFrames=720', '-csvGpuStats', '-Benchmark', '-Seconds=20')
& $Editor @flags | Out-Null
if ($LASTEXITCODE) { throw "WaterLab v086VanillaWater $Mode failed ($LASTEXITCODE)" }
$csv = Get-ChildItem -Recurse "$playOut\UserDir\Saved\Profiling\CSV" -Filter *.csv |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $csv) { throw "No Play CSV for $Mode" }
Write-Output "CSV $($csv.FullName)"

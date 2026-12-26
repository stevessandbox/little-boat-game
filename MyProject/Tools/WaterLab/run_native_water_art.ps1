param(
    [ValidateSet('Dump087','Build','Dump088','Play')] [string] $Mode = 'Dump087',
    [string] $Editor = 'D:\UnrealEngine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
)
$ErrorActionPreference = 'Stop'
$project = (Resolve-Path "$PSScriptRoot\..\..\MyProject.uproject").Path
$tools = $PSScriptRoot
$saved = Join-Path (Split-Path $project) 'Saved'
$map = '/Game/WaterLab_v088NativeWaterArt/L_WaterLab_v088NativeWaterArt'

function Invoke-Editor([string[]] $flags) {
    $report = & $Editor @flags | Select-String 'LogPython:|Native water art|Error:|Failed to compile|Fatal error|cycle detected'
    $report | ForEach-Object { $_.Line }
    $built = $report | Where-Object { $_ -match 'Native water art' }
    $errors = $report | Where-Object { $_ -match 'Error:|cycle detected' -and $_ -notmatch 'HttpListener unable to bind|MCP server listener could not start|GEngine not initialized' }
    if (($LASTEXITCODE -and -not $built) -or $errors) {
        throw "WaterLab v088NativeWaterArt $Mode failed ($LASTEXITCODE); inspect the Unreal log"
    }
}

if ($Mode -eq 'Dump087') {
    $env:WATERLAB_ART_MAP = '/Game/WaterLab_v087NativeWaterReview/L_WaterLab_v087NativeWaterReview'
    $env:WATERLAB_ART_DUMP = 'v087_dump.txt'
    Invoke-Editor @($project, "-ExecutePythonScript=$tools\dump_native_water_art.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass',
        '-unattended', '-nosound', '-nop4', '-NoSplash',
        '-stdout', '-FullStdOutLogOutput')
    return
}

if ($Mode -eq 'Build') {
    Invoke-Editor @($project, "-ExecutePythonScript=$tools\build_native_water_art.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass',
        '-AllowCommandletRendering', '-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash',
        '-stdout', '-FullStdOutLogOutput')
    return
}

if ($Mode -eq 'Dump088') {
    $env:WATERLAB_ART_MAP = $map
    $env:WATERLAB_ART_DUMP = 'v088_dump.txt'
    Invoke-Editor @($project, "-ExecutePythonScript=$tools\dump_native_water_art.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass',
        '-unattended', '-nosound', '-nop4', '-NoSplash',
        '-stdout', '-FullStdOutLogOutput')
    return
}

$playOut = Join-Path $saved 'WaterLab_v088NativeWaterArt\play'
New-Item -ItemType Directory -Force -Path $playOut | Out-Null
$flags = @($project, $map, '-game', '-dx12', '-RenderOffscreen', '-Windowed', '-ForceRes',
    '-NoVSync', '-nosound', '-unattended', '-nop4', '-NoSplash', '-stdout', '-FullStdOutLogOutput',
    '-DisablePlugins=SailorPrototype,WaterLabHybrid,WaterLabLagoon,WaterLabWaves',
    '-ExecCmds=r.ScreenPercentage 100,t.MaxFPS 0,r.VSync 0',
    "-UserDir=$playOut\UserDir",
    '-ResX=1920', '-ResY=1080', '-csvCaptureFrames=720', '-csvGpuStats', '-Benchmark', '-Seconds=20')
& $Editor @flags | Out-Null
if ($LASTEXITCODE) { throw "WaterLab v088NativeWaterArt $Mode failed ($LASTEXITCODE)" }
$csv = Get-ChildItem -Recurse "$playOut\UserDir\Saved\Profiling\CSV" -Filter *.csv |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $csv) { throw "No Play CSV for $Mode" }
Write-Output "CSV $($csv.FullName)"

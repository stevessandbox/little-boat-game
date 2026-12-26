param(
    [ValidateSet('Build','RebuildMaterial','CaptureBaseline','Capture','MotionBaseline','Motion','Play','Bench')] [string] $Mode = 'Capture',
    [string] $Editor = 'D:\UnrealEngine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
)
$ErrorActionPreference = 'Stop'
$project = (Resolve-Path "$PSScriptRoot\..\..\MyProject.uproject").Path
$tools = $PSScriptRoot
$saved = Join-Path (Split-Path $project) 'Saved'
$v07 = '/Game/WaterLab_v07Terrain/L_WaterLab_v07Terrain'
$v08 = '/Game/WaterLab_v08LivingCoast/L_WaterLab_v08LivingCoast'

function Invoke-Editor([string[]] $flags) {
    $report = & $Editor @flags | Select-String 'LogPython:|Living coast|Wrote |Error:|Failed to compile|Fatal error|cycle detected|ContactAmount'
    $report | ForEach-Object { $_.Line }
    $errors = $report | Where-Object { $_ -match 'Error:|Failed to compile|cycle detected' -and $_ -notmatch 'HttpListener unable to bind|MCP server listener could not start' }
    if ($LASTEXITCODE -or $errors) {
        throw "WaterLab v08LivingCoast $Mode failed ($LASTEXITCODE); inspect the Unreal log"
    }
}

if ($Mode -eq 'Build' -or $Mode -eq 'RebuildMaterial') {
    $extra = @()
    if ($Mode -eq 'RebuildMaterial') { $extra = @('-LivingCoastRebuildMaterial') }
    Invoke-Editor (@($project, '-run=pythonscript', "-script=$tools\build_living_coast.py",
        '-EnablePlugins=GeometryScripting,PythonScriptPlugin,EditorScriptingUtilities',
        '-AllowCommandletRendering', '-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash',
        '-stdout', '-FullStdOutLogOutput') + $extra)
    return
}

if ($Mode -eq 'CaptureBaseline' -or $Mode -eq 'Capture' -or $Mode -eq 'MotionBaseline' -or $Mode -eq 'Motion') {
    $map = $v08
    $out = 'WaterLab_v08LivingCoast/after'
    $extra = @()
    if ($Mode -eq 'CaptureBaseline' -or $Mode -eq 'MotionBaseline') {
        $map = $v07
        $out = 'WaterLab_v08LivingCoast/baseline'
    }
    if ($Mode -eq 'Motion' -or $Mode -eq 'MotionBaseline') {
        $extra = @('-LivingCoastMotion')
        $out = $out + '_motion'
    }
    Invoke-Editor (@($project, '-run=pythonscript', "-script=$tools\capture_living_coast.py",
        "-LivingCoastMap=$map", "-LivingCoastOut=$out",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities',
        '-AllowCommandletRendering', '-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash',
        '-stdout', '-FullStdOutLogOutput', '-dpcvars=r.CustomDepth=2') + $extra)
    return
}

$map = $v08
$playOut = Join-Path $saved $(if ($Mode -eq 'Play') { 'WaterLab_v08LivingCoast\play' } else { 'WaterLab_v08LivingCoast\bench' })
New-Item -ItemType Directory -Force -Path $playOut | Out-Null
$flags = @($project, $map, '-game', '-dx12', '-RenderOffscreen', '-Windowed', '-ForceRes',
    '-NoVSync', '-nosound', '-unattended', '-nop4', '-NoSplash', '-stdout', '-FullStdOutLogOutput',
    '-dpcvars=r.CustomDepth=2', '-DisablePlugins=SailorPrototype',
    '-ExecCmds=r.ScreenPercentage 100,t.MaxFPS 0,r.VSync 0',
    "-UserDir=$playOut\UserDir")
if ($Mode -eq 'Play') {
    $flags += '-ResX=1920', '-ResY=1080', '-csvCaptureFrames=720', '-csvGpuStats', '-Benchmark', '-Seconds=24'
} else {
    $flags += '-ResX=1920', '-ResY=1080', '-Benchmark', '-Seconds=12'
}
& $Editor @flags | Out-Null
if ($LASTEXITCODE) { throw "WaterLab v08LivingCoast $Mode failed ($LASTEXITCODE)" }
if ($Mode -eq 'Play') {
    $csv = Get-ChildItem -Recurse "$playOut\UserDir\Saved\Profiling\CSV" -Filter *.csv | Select-Object -First 1
    if (-not $csv) { throw "No Play CSV for $Mode" }
    Write-Output "CSV $($csv.FullName)"
}

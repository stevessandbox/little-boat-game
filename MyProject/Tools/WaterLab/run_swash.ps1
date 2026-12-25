param(
    [ValidateSet('Build','RebuildMaterial','RebuildMesh','Capture','Play','HidePlay','Bench','HideBench','SheetOn','SheetOff')] [string] $Mode = 'Capture',
    [string] $Editor = 'D:\UnrealEngine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
)
$ErrorActionPreference = 'Stop'
$project = (Resolve-Path "$PSScriptRoot\..\..\MyProject.uproject").Path
$tools = $PSScriptRoot
$saved = Join-Path (Split-Path $project) 'Saved'
$map = '/Game/WaterLab_v09Swash/L_WaterLab_v09Swash'

function Invoke-Editor([string[]] $flags) {
    $report = & $Editor @flags | Select-String 'LogPython:|Beach swash|Wrote |Error:|Failed to compile|Fatal error|cycle detected|SheetAmount|WetAmount'
    $report | ForEach-Object { $_.Line }
    $errors = $report | Where-Object { $_ -match 'Error:|Failed to compile|cycle detected' -and $_ -notmatch 'HttpListener unable to bind|MCP server listener could not start' }
    if ($LASTEXITCODE -or $errors) {
        throw "WaterLab v09Swash $Mode failed ($LASTEXITCODE); inspect the Unreal log"
    }
}

if ($Mode -eq 'Build') {
    Invoke-Editor @($project, '-run=pythonscript', "-script=$tools\build_swash.py",
        '-EnablePlugins=GeometryScripting,PythonScriptPlugin,EditorScriptingUtilities',
        '-AllowCommandletRendering', '-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash',
        '-stdout', '-FullStdOutLogOutput')
    return
}

if ($Mode -eq 'RebuildMaterial') {
    Invoke-Editor @($project, '-run=pythonscript', "-script=$tools\build_swash.py",
        '-EnablePlugins=GeometryScripting,PythonScriptPlugin,EditorScriptingUtilities',
        '-AllowCommandletRendering', '-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash',
        '-stdout', '-FullStdOutLogOutput', '-SwashRebuildMaterial')
    return
}

if ($Mode -eq 'RebuildMesh') {
    Invoke-Editor @($project, '-run=pythonscript', "-script=$tools\build_swash.py",
        '-EnablePlugins=GeometryScripting,PythonScriptPlugin,EditorScriptingUtilities',
        '-AllowCommandletRendering', '-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash',
        '-stdout', '-FullStdOutLogOutput', '-SwashRebuildMesh')
    return
}

if ($Mode -eq 'SheetOn' -or $Mode -eq 'SheetOff') {
    $extra = @()
    if ($Mode -eq 'SheetOff') { $extra = @('-SwashHide') }
    Invoke-Editor (@($project, '-run=pythonscript', "-script=$tools\set_swash.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities',
        '-unattended', '-nosound', '-nop4', '-NoSplash', '-stdout', '-FullStdOutLogOutput') + $extra)
    return
}

if ($Mode -eq 'Capture') {
    Invoke-Editor @($project, '-run=pythonscript', "-script=$tools\capture_swash.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities',
        '-AllowCommandletRendering', '-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash',
        '-stdout', '-FullStdOutLogOutput', '-dpcvars=r.CustomDepth=2')
    return
}

$playOut = Join-Path $saved $(if ($Mode -eq 'HidePlay') { 'WaterLab_v09Swash_review\play_hide' } elseif ($Mode -eq 'Play') { 'WaterLab_v09Swash_review\play_both' } elseif ($Mode -eq 'HideBench') { 'WaterLab_v09Swash_review\bench_hide' } else { 'WaterLab_v09Swash_review\bench_both' })
New-Item -ItemType Directory -Force -Path $playOut | Out-Null
$flags = @($project, $map, '-game', '-dx12', '-RenderOffscreen', '-Windowed', '-ForceRes',
    '-NoVSync', '-nosound', '-unattended', '-nop4', '-NoSplash', '-stdout', '-FullStdOutLogOutput',
    '-dpcvars=r.CustomDepth=2', '-DisablePlugins=SailorPrototype',
    '-ExecCmds=r.ScreenPercentage 100,t.MaxFPS 0,r.VSync 0',
    "-UserDir=$playOut\UserDir")
if ($Mode -eq 'HidePlay' -or $Mode -eq 'HideBench') {
    & $PSCommandPath -Mode SheetOff -Editor $Editor
    $flags += '-SwashHide', '-WashHide'
}
if ($Mode -eq 'Play' -or $Mode -eq 'HidePlay') {
    $flags += '-ResX=1920', '-ResY=1080', '-csvCaptureFrames=720', '-csvGpuStats', '-Benchmark', '-Seconds=24'
} else {
    $flags += '-ResX=1920', '-ResY=1080', '-csvCaptureFrames=300', '-csvGpuStats', '-Benchmark', '-Seconds=12'
}
& $Editor @flags | Out-Null
$playFailed = $LASTEXITCODE
if ($Mode -eq 'HidePlay' -or $Mode -eq 'HideBench') {
    & $PSCommandPath -Mode SheetOn -Editor $Editor
}
if ($playFailed) { throw "WaterLab v09Swash $Mode failed ($playFailed)" }
if ($Mode -eq 'Play' -or $Mode -eq 'HidePlay') {
    $csv = Get-ChildItem -Recurse "$playOut\UserDir\Saved\Profiling\CSV" -Filter *.csv | Select-Object -First 1
    if (-not $csv) { throw "No Play CSV for $Mode" }
    Write-Output "CSV $($csv.FullName)"
}

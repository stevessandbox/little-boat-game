param(
    [ValidateSet('Build','Capture','Play','Dump','Compare')] [string] $Mode = 'Capture',
    [string] $Editor = 'D:\UnrealEngine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
)
$ErrorActionPreference = 'Stop'
$project = 'D:\GitHubRepos\little-boat-game\MyProject\MyProject.uproject'
$tools = $PSScriptRoot
$saved = 'D:\GitHubRepos\little-boat-game\MyProject\Saved\IslandStyle\Prototype02'
$map = '/Game/IslandStyle/Prototype02/L_ShelteredIsle'
New-Item -ItemType Directory -Force -Path $saved | Out-Null

function Invoke-Editor([string[]] $flags, [string] $logName) {
    $log = Join-Path $saved $logName
    & $Editor @flags "-abslog=$log" | Out-Null
    Select-String -Path $log -Pattern 'ShelteredIsle |ISLAND02 |LogPython: Error|Fatal error|Failed to compile' |
        ForEach-Object Line
    if ($LASTEXITCODE) { throw "ShelteredIsle $Mode failed ($LASTEXITCODE)" }
}

if ($Mode -eq 'Build') {
    $env:SHELTEREDISLE_REBUILD = '1'
    Invoke-Editor @(
        $project, "-ExecutePythonScript=$tools\build_sheltered_isle.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass,GeometryScripting',
        '-AllowCommandletRendering', '-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash'
    ) 'build.log'
    return
}

if ($Mode -eq 'Capture') {
    Invoke-Editor @(
        $project, $map, '-game', "-ExecutePythonScript=$tools\capture_sheltered_isle.py",
        '-EnablePlugins=PythonScriptPlugin,Water',
        '-RenderOffscreen', '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900',
        '-unattended', '-nosound', '-nop4', '-NoSplash'
    ) 'capture.log'
    return
}

if ($Mode -eq 'Compare') {
    Invoke-Editor @(
        $project, '/Game/IslandStyle/Prototype01/L_IslandStyle_01', '-game',
        "-ExecutePythonScript=$tools\capture_compare_prototype01.py",
        '-EnablePlugins=PythonScriptPlugin,Water',
        '-RenderOffscreen', '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900',
        '-unattended', '-nosound', '-nop4', '-NoSplash'
    ) 'compare.log'
    return
}

if ($Mode -eq 'Play') {
    Invoke-Editor @(
        $project, $map, '-game', "-ExecutePythonScript=$tools\verify_play_02.py",
        '-EnablePlugins=PythonScriptPlugin,Water',
        '-RenderOffscreen', '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900',
        '-unattended', '-nosound', '-nop4', '-NoSplash'
    ) 'play.log'
    return
}

Invoke-Editor @(
    $project, "-ExecutePythonScript=$tools\dump_sheltered_isle.py",
    '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass',
    '-unattended', '-nosound', '-nop4', '-NoSplash'
) 'dump.log'

param(
    [ValidateSet('Build', 'Before', 'After')] [string] $Mode = 'After',
    [string[]] $Views = @(),
    [string] $Editor = 'D:\UnrealEngine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
)
$ErrorActionPreference = 'Stop'
$project = 'D:\GitHubRepos\little-boat-game\MyProject\MyProject.uproject'
$tools = $PSScriptRoot
$saved = 'D:\GitHubRepos\little-boat-game\MyProject\Saved\IslandStyle\Prototype05'

function Invoke-Editor([string[]] $flags, [string] $logName) {
    $log = Join-Path $saved $logName
    & $Editor @flags "-abslog=$log" | Out-Null
    Select-String -Path $log -Pattern 'Rock05 |ROCK05 (ERROR|CAPTURE)|LogPython: Error|Fatal error|Failed to compile' |
        ForEach-Object Line
    if ($LASTEXITCODE) { throw "Rock05 $Mode failed ($LASTEXITCODE)" }
}

if ($Mode -eq 'Build') {
    $env:ROCK05_REBUILD = '1'
    Invoke-Editor @(
        $project, "-ExecutePythonScript=$tools\build_rock05.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass,GeometryScripting',
        '-AllowCommandletRendering', '-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash'
    ) 'build.log'
    return
}

$env:ROCK05_TAG = $Mode.ToLower()
$env:ROCK05_VIEWS = $Views -join ','
$map = if ($Mode -eq 'Before') { '/Game/IslandStyle/Prototype04/L_ShelteredIsle_RockPolish' } else { '/Game/IslandStyle/Prototype05/L_ShelteredIsle_Fractures' }
Invoke-Editor @(
    $project, $map, '-game', "-ExecutePythonScript=$tools\capture_rock05.py",
    '-EnablePlugins=PythonScriptPlugin,Water',
    '-RenderOffscreen', '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900',
    '-unattended', '-nosound', '-nop4', '-NoSplash'
) "capture_$($env:ROCK05_TAG).log"

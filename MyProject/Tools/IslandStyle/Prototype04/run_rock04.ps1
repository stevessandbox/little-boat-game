param(
    [ValidateSet('Build', 'Before', 'After')] [string] $Mode = 'After',
    [string[]] $Views = @(),
    [string] $Editor = 'D:\UnrealEngine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
)
$ErrorActionPreference = 'Stop'
$project = 'D:\GitHubRepos\little-boat-game\MyProject\MyProject.uproject'
$tools = $PSScriptRoot
$saved = 'D:\GitHubRepos\little-boat-game\MyProject\Saved\IslandStyle\Prototype04'

function Invoke-Editor([string[]] $flags, [string] $logName) {
    $log = Join-Path $saved $logName
    & $Editor @flags "-abslog=$log" | Out-Null
    Select-String -Path $log -Pattern 'Rock04 |ROCK04 (ERROR|CAPTURE)|LogPython: Error|Fatal error|Failed to compile' |
        ForEach-Object Line
    if ($LASTEXITCODE) { throw "Rock04 $Mode failed ($LASTEXITCODE)" }
}

if ($Mode -eq 'Build') {
    $env:ROCK04_REBUILD = '1'
    Invoke-Editor @(
        $project, "-ExecutePythonScript=$tools\build_rock04.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass,GeometryScripting',
        '-AllowCommandletRendering', '-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash'
    ) 'build.log'
    return
}

$env:ROCK04_TAG = $Mode.ToLower()
$env:ROCK04_VIEWS = $Views -join ','
$map = if ($Mode -eq 'Before') { '/Game/IslandStyle/Prototype03/L_ShelteredIsle_Art03' } else { '/Game/IslandStyle/Prototype04/L_ShelteredIsle_RockPolish' }
Invoke-Editor @(
    $project, $map, '-game', "-ExecutePythonScript=$tools\capture_rock04.py",
    '-EnablePlugins=PythonScriptPlugin,Water',
    '-RenderOffscreen', '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900',
    '-unattended', '-nosound', '-nop4', '-NoSplash'
) "capture_$($env:ROCK04_TAG).log"

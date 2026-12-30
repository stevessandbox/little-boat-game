param(
    [ValidateSet('Inspect', 'InspectAfter', 'Build', 'Before', 'After')] [string] $Mode = 'After',
    [string[]] $Views = @(),
    [string] $Editor = 'D:\UnrealEngine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
)
$ErrorActionPreference = 'Stop'
$project = 'D:\GitHubRepos\little-boat-game\MyProject\MyProject.uproject'
$tools = $PSScriptRoot
$saved = 'D:\GitHubRepos\little-boat-game\MyProject\Saved\IslandStyle\Prototype07'

function Invoke-Editor([string[]] $flags, [string] $logName) {
    $log = Join-Path $saved $logName
    & $Editor @flags "-abslog=$log" | Out-Null
    Select-String -Path $log -Pattern 'LogPython: Ground07 |GROUND07 (ERROR|CAPTURE)|LogPython: Error|Fatal error|Failed to compile' |
        ForEach-Object Line
    if ($LASTEXITCODE) { throw "Ground07 $Mode failed ($LASTEXITCODE)" }
}

if ($Mode -in 'Build', 'Inspect', 'InspectAfter') {
    $script = 'build_ground07.py'
    $env:GROUND07_REBUILD = '1'
    if ($Mode -ne 'Build') {
        $script = 'inspect_ground07.py'
        $env:GROUND07_TAG = if ($Mode -eq 'Inspect') { 'before' } else { 'after' }
    }
    Invoke-Editor @(
        $project, "-ExecutePythonScript=$tools\$script",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass,GeometryScripting',
        '-AllowCommandletRendering', '-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash'
    ) "$($Mode.ToLower()).log"
    return
}

$env:GROUND07_TAG = $Mode.ToLower()
$env:GROUND07_VIEWS = $Views -join ','
$map = if ($Mode -eq 'Before') { '/Game/IslandStyle/Prototype06/L_ShelteredIsle_GroundPolish' } else { '/Game/IslandStyle/Prototype07/L_ShelteredIsle_GroundIntegration' }
Invoke-Editor @(
    $project, $map, '-game', "-ExecutePythonScript=$tools\capture_ground07.py",
    '-EnablePlugins=PythonScriptPlugin,Water',
    '-RenderOffscreen', '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900',
    '-unattended', '-nosound', '-nop4', '-NoSplash'
) "capture_$($env:GROUND07_TAG).log"

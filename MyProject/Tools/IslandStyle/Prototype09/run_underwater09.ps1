param(
    [ValidateSet('Inspect', 'Build', 'Before', 'After', 'Diagnose')] [string] $Mode = 'After',
    [string[]] $Views = @(),
    [string] $Editor = 'D:\UnrealEngine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
)
$ErrorActionPreference = 'Stop'
$project = 'D:\GitHubRepos\little-boat-game\MyProject\MyProject.uproject'
$tools = $PSScriptRoot
$saved = 'D:\GitHubRepos\little-boat-game\MyProject\Saved\IslandStyle\Prototype09'

function Invoke-Editor([string[]] $flags, [string] $logName) {
    $log = Join-Path $saved $logName
    & $Editor @flags "-abslog=$log" | Out-Null
    Select-String -CaseSensitive -Path $log -Pattern 'LogPython: UW09 |LogPython: Error|Fatal error|Failed to compile' |
        ForEach-Object Line
    if ($LASTEXITCODE) { throw "Underwater09 $Mode failed ($LASTEXITCODE)" }
}

if ($Mode -in 'Build', 'Inspect') {
    $script = if ($Mode -eq 'Build') { 'build_underwater09.py' } else { 'inspect_underwater09.py' }
    $env:UW09_REBUILD = '1'
    Invoke-Editor @(
        $project, "-ExecutePythonScript=$tools\$script",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass,GeometryScripting',
        '-AllowCommandletRendering', '-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash'
    ) "$($Mode.ToLower()).log"
    return
}

$env:UW09_TAG = $Mode.ToLower()
$env:UW09_VIEWS = $Views -join ','
$map = if ($Mode -eq 'After') { '/Game/IslandStyle/Prototype09/L_ShelteredIsle_UnderwaterLife' } else { '/Game/IslandStyle/Prototype08/L_ShelteredIsle_RootIntegration' }
Invoke-Editor @(
    $project, $map, '-game', "-ExecutePythonScript=$tools\capture_underwater09.py",
    '-EnablePlugins=PythonScriptPlugin,Water',
    '-RenderOffscreen', '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900',
    '-unattended', '-nosound', '-nop4', '-NoSplash'
) "capture_$($env:UW09_TAG).log"

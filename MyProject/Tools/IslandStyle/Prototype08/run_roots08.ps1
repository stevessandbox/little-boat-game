param(
    [ValidateSet('Build', 'Before', 'After')] [string] $Mode = 'After',
    [string[]] $Views = @(),
    [string] $Editor = 'D:\UnrealEngine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
)
$ErrorActionPreference = 'Stop'
$project = 'D:\GitHubRepos\little-boat-game\MyProject\MyProject.uproject'
$tools = $PSScriptRoot
$saved = 'D:\GitHubRepos\little-boat-game\MyProject\Saved\IslandStyle\Prototype08'

function Invoke-Editor([string[]] $flags, [string] $logName) {
    $log = Join-Path $saved $logName
    & $Editor @flags "-abslog=$log" | Out-Null
    Select-String -Path $log -Pattern 'LogPython: Roots08 built|ROOTS08 (ERROR|ROOTS08 CAPTURE DONE)|LogPython: Error|Fatal error|Failed to compile' |
        ForEach-Object Line
    if ($LASTEXITCODE) { throw "Roots08 $Mode failed ($LASTEXITCODE)" }
}

if ($Mode -in 'Build') {
    $script = 'build_roots08.py'
    $env:ROOTS08_REBUILD = '1'
    Invoke-Editor @(
        $project, "-ExecutePythonScript=$tools\$script",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass,GeometryScripting',
        '-AllowCommandletRendering', '-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash'
    ) "$($Mode.ToLower()).log"
    return
}

$env:ROOTS08_TAG = $Mode.ToLower()
$env:ROOTS08_VIEWS = $Views -join ','
$map = if ($Mode -eq 'Before') { '/Game/IslandStyle/Prototype07/L_ShelteredIsle_GroundIntegration' } else { '/Game/IslandStyle/Prototype08/L_ShelteredIsle_RootIntegration' }
Invoke-Editor @(
    $project, $map, '-game', "-ExecutePythonScript=$tools\capture_roots08.py",
    '-EnablePlugins=PythonScriptPlugin,Water',
    '-RenderOffscreen', '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900',
    '-unattended', '-nosound', '-nop4', '-NoSplash'
) "capture_$($env:ROOTS08_TAG).log"

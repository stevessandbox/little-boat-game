param(
    [ValidateSet('Build', 'Before', 'After')] [string] $Mode = 'After',
    [string[]] $Views = @(),
    [string] $Editor = 'D:\UnrealEngine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
)
$ErrorActionPreference = 'Stop'
$project = 'D:\GitHubRepos\little-boat-game\MyProject\MyProject.uproject'
$tools = $PSScriptRoot
$saved = 'D:\GitHubRepos\little-boat-game\MyProject\Saved\IslandStyle\Prototype10'

function Invoke-Editor([string[]] $flags, [string] $logName) {
    $log = Join-Path $saved $logName
    & $Editor @flags "-abslog=$log" | Out-Null
    Select-String -CaseSensitive -Path $log -Pattern 'LogPython: UW10 |LogPython: Error|Fatal error|Failed to compile' |
        ForEach-Object Line
    if ($LASTEXITCODE) { throw "Underwater10 $Mode failed ($LASTEXITCODE)" }
}

if ($Mode -eq 'Build') {
    $script = 'build_reef10.py'
    $env:UW10_REBUILD = '1'
    Invoke-Editor @(
        $project, "-ExecutePythonScript=$tools\$script",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass,GeometryScripting',
        '-AllowCommandletRendering', '-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash'
    ) "$($Mode.ToLower()).log"
    return
}

$env:UW10_TAG = $Mode.ToLower()
$env:UW10_VIEWS = $Views -join ','
$map = if ($Mode -eq 'After') { '/Game/IslandStyle/Prototype10/L_ShelteredIsle_ReefComposition' } else { '/Game/IslandStyle/Prototype09/L_ShelteredIsle_UnderwaterLife' }
Invoke-Editor @(
    $project, $map, '-game', "-ExecutePythonScript=$tools\capture_reef10.py",
    '-EnablePlugins=PythonScriptPlugin,Water',
    '-RenderOffscreen', '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900',
    '-unattended', '-nosound', '-nop4', '-NoSplash'
) "capture_$($env:UW10_TAG).log"

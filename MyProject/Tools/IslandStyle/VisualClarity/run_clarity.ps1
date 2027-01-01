param(
    [ValidateSet('Inspect', 'InspectMap', 'Capture', 'Perf')] [string] $Mode = 'Inspect',
    [string] $Engine = 'D:\UnrealEngine\UE_5.9\Engine'
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot\..\..\..").Path
$project = "$root\MyProject.uproject"
$saved = "$root\Saved\IslandStyle\VisualClarity"
$editor = "$Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
New-Item -ItemType Directory -Force $saved | Out-Null
$common = @('-unattended', '-nosound', '-nop4', '-NoSplash')
$map = '/Game/IslandStyle/Prototype14_4/L_WildlifeLab'

function Invoke-Editor([string[]] $flags, [string] $logName) {
    $log = Join-Path $saved $logName
    & $editor @flags @common "-abslog=$log" | Out-Null
    Select-String -CaseSensitive -Path $log -Pattern 'LogPython: CLARITY|CLARITY |LogPython: Error|Fatal error' |
        ForEach-Object Line
    if ($LASTEXITCODE) { throw "Clarity $Mode failed ($LASTEXITCODE)" }
    if (Select-String -Quiet -CaseSensitive -Path $log -Pattern 'LogPython: Error') { throw "Clarity $Mode reported a script error" }
}

if ($Mode -eq 'InspectMap') {
    Invoke-Editor @(
        $project, "-ExecutePythonScript=$PSScriptRoot\inspect_map_clarity.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass,LandWildlife,AquaticLife', '-AllowCommandletRendering'
    ) 'inspect_map.log'
    return
}

$env:CLARITY_TAG = $Mode.ToLower()
$script = if ($Mode -eq 'Inspect') { 'inspect_clarity.py' } else { 'capture_clarity.py' }
Invoke-Editor @(
    $project, $map, '-game', "-ExecutePythonScript=$PSScriptRoot\$script",
    '-EnablePlugins=PythonScriptPlugin,Water,LandWildlife,AquaticLife', '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900'
) "$($env:CLARITY_TAG).log"

param(
    [ValidateSet('Inspect', 'InspectPIE', 'Capture', 'Perf')] [string] $Mode = 'Inspect',
    [string] $Engine = 'D:\UnrealEngine\UE_5.9\Engine'
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot\..\..\..").Path
$project = "$root\MyProject.uproject"
$saved = "$root\Saved\IslandStyle\VisualClarity\Native100"
$editor = "$Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
New-Item -ItemType Directory -Force $saved | Out-Null
$common = @('-unattended', '-nosound', '-nop4', '-NoSplash')
$map = '/Game/IslandStyle/Prototype14_4/L_WildlifeLab'

function Invoke-Editor([string[]] $flags, [string] $logName) {
    $log = Join-Path $saved $logName
    & $editor @flags @common "-abslog=$log" | Out-Null
    Select-String -CaseSensitive -Path $log -Pattern 'LogPython: NATIVE100|NATIVE100 |LogPython: Error|Fatal error' |
        ForEach-Object Line
    if ($LASTEXITCODE) { throw "Native100 $Mode failed ($LASTEXITCODE)" }
    if (Select-String -Quiet -CaseSensitive -Path $log -Pattern 'LogPython: Error') { throw "Native100 $Mode reported a script error" }
}

if ($Mode -eq 'InspectPIE') {
    Invoke-Editor @(
        $project, "-ExecutePythonScript=$PSScriptRoot\inspect_pie_native100.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass,LandWildlife,AquaticLife'
    ) 'inspect_pie.log'
    return
}

$env:NATIVE100_TAG = $Mode.ToLower()
$script = if ($Mode -eq 'Inspect') { 'inspect_native100.py' } else { 'capture_native100.py' }
Invoke-Editor @(
    $project, $map, '-game', "-ExecutePythonScript=$PSScriptRoot\$script",
    '-EnablePlugins=PythonScriptPlugin,Water,LandWildlife,AquaticLife', '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900'
) "$($env:NATIVE100_TAG).log"

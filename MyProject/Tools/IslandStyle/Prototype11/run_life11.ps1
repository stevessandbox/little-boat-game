param(
    [ValidateSet('Compile', 'Build', 'Before', 'After', 'Motion', 'Test', 'Perf')] [string] $Mode = 'After',
    [string[]] $Only = @(),
    [string] $Engine = 'D:\UnrealEngine\UE_5.9\Engine'
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot\..\..\..").Path
$project = "$root\MyProject.uproject"
$saved = "$root\Saved\IslandStyle\Prototype11"
$editor = "$Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$tag = $Mode.ToLower()

if ($Mode -eq 'Compile') {
    if (-not $env:UE_SDKS_ROOT -and (Test-Path "$root\Saved\LabSDK")) { $env:UE_SDKS_ROOT = "$root\Saved\LabSDK" }
    & "$Engine\Build\BatchFiles\Build.bat" UnrealEditor Win64 Development "-Project=$project" -NoHotReloadFromIDE -WaitMutex
    if ($LASTEXITCODE) { throw "Compile failed ($LASTEXITCODE)" }
    return
}

$common = @('-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash')
if ($Mode -eq 'Build') {
    $env:UW11_REBUILD = '1'
    $flags = @($project, "-ExecutePythonScript=$PSScriptRoot\build_life11.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass,GeometryScripting', '-AllowCommandletRendering')
} else {
    $env:UW11_TAG = $tag
    $env:UW11_ONLY = $Only -join ','
    $map = if ($Mode -eq 'Before') { '/Game/IslandStyle/Prototype10/L_ShelteredIsle_ReefComposition' } else { '/Game/IslandStyle/Prototype11/L_ShelteredIsle_ReefLife' }
    $res = if ($Mode -eq 'Motion') { @('-ResX=960', '-ResY=540') } else { @('-ResX=1600', '-ResY=900') }
    $flags = @($project, $map, '-game', "-ExecutePythonScript=$PSScriptRoot\capture_life11.py",
        '-EnablePlugins=PythonScriptPlugin,Water', '-Windowed', '-ForceRes') + $res
}
$log = "$saved\$tag.log"
& $editor @flags @common "-abslog=$log" | Out-Null
Select-String -CaseSensitive -Path $log -Pattern 'LogPython: UW11 |LogPython: Error|Fatal error|Failed to compile|LogAquaticLife' | ForEach-Object Line
if ($LASTEXITCODE) { throw "Life11 $Mode failed ($LASTEXITCODE)" }
if (Select-String -Quiet -CaseSensitive -Path $log -Pattern 'LogPython: Error') { throw "Life11 $Mode reported a script error" }

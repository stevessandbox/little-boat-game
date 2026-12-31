param(
    [ValidateSet('Dump', 'Build', 'ReviewBuild', 'ReviewVerify', 'Capture', 'Motion', 'Perf', 'AA', 'Lighting')] [string] $Mode = 'Capture',
    [string[]] $Only = @(),
    [string] $Engine = 'D:\UnrealEngine\UE_5.9\Engine'
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot\..\..\..").Path
$project = "$root\MyProject.uproject"
$saved = "$root\Saved\IslandStyle\Prototype12_4"
$editor = "$Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$tag = $Mode.ToLower()
New-Item -ItemType Directory -Force $saved | Out-Null

$common = @('-RenderOffscreen', '-unattended', '-nosound', '-nop4', '-NoSplash')
if ($Mode -eq 'Dump') {
    $script = if ($env:UW124_DUMPLINKS -eq '1') { 'dump_links12_4.py' } else { 'dump_graph12_4.py' }
    $flags = @($project, "-ExecutePythonScript=$PSScriptRoot\$script",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass', '-AllowCommandletRendering')
} elseif ($Mode -eq 'Build') {
    $env:UW124_REBUILD = '1'
    $flags = @($project, "-ExecutePythonScript=$PSScriptRoot\build_pattern12_4.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass,GeometryScripting', '-AllowCommandletRendering')
    $log = "$saved\$tag.log"
    & $editor @flags @common "-abslog=$log" | Out-Null
    Select-String -CaseSensitive -Path $log -Pattern 'LogPython: UW124|LogPython: Error|Fatal error|Failed to compile' | ForEach-Object Line
    if ($LASTEXITCODE) { throw "Pattern12_4 $Mode failed ($LASTEXITCODE)" }
    if (Select-String -Quiet -CaseSensitive -Path $log -Pattern 'LogPython: Error') { throw "Pattern12_4 $Mode reported a script error" }
    $Mode = 'ReviewBuild'
    $tag = 'reviewbuild'
    $flags = @($project, "-ExecutePythonScript=$PSScriptRoot\build_review12_4.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass', '-AllowCommandletRendering')
} elseif ($Mode -eq 'ReviewBuild') {
    $flags = @($project, "-ExecutePythonScript=$PSScriptRoot\build_review12_4.py",
        '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass', '-AllowCommandletRendering')
} elseif ($Mode -eq 'ReviewVerify') {
    $env:UW124_TAG = 'review'
    $map = '/Game/IslandStyle/Prototype12_4/L_WaterPatternLab'
    $flags = @($project, $map, '-game', "-ExecutePythonScript=$PSScriptRoot\verify_review12_4.py",
        '-EnablePlugins=PythonScriptPlugin,Water', '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900')
} else {
    $env:UW124_TAG = $tag
    $env:UW124_ONLY = $Only -join ','
    $map = '/Game/IslandStyle/Prototype12_4/L_WaterPatternLab'
    $script = 'capture_pattern12_4.py'
    $flags = @($project, $map, '-game', "-ExecutePythonScript=$PSScriptRoot\$script",
        '-EnablePlugins=PythonScriptPlugin,Water', '-Windowed', '-ForceRes', '-ResX=1600', '-ResY=900')
}
$log = "$saved\$tag.log"
& $editor @flags @common "-abslog=$log" | Out-Null
Select-String -CaseSensitive -Path $log -Pattern 'LogPython: UW124|LogPython: Error|Fatal error|Failed to compile' | ForEach-Object Line
if ($LASTEXITCODE) { throw "Pattern12_4 $Mode failed ($LASTEXITCODE)" }
if (Select-String -Quiet -CaseSensitive -Path $log -Pattern 'LogPython: Error') { throw "Pattern12_4 $Mode reported a script error" }

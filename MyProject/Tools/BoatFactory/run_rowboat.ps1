param(
    [ValidateSet('Build','Refresh','Tank','Review','Simulate','Inspect')] [string] $Mode = 'Review',
    [ValidatePattern('^[A-Za-z][A-Za-z0-9_]{0,39}$')] [string] $Name = 'Tern',
    [ValidateRange(340,460)] [double] $Length = 400,
    [ValidateRange(145,185)] [double] $Beam = 164,
    [ValidateRange(60,80)] [double] $Depth = 68,
    [string] $Editor = 'D:\UnrealEngine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
)
$ErrorActionPreference = 'Stop'
$project = (Resolve-Path "$PSScriptRoot\..\..\MyProject.uproject").Path
$env:TERN_NAME = $Name
$env:TERN_MODE = $Mode
$env:TERN_LENGTH = [string] $Length
$env:TERN_BEAM = [string] $Beam
$env:TERN_DEPTH = [string] $Depth
$script = if ($Mode -in 'Build','Refresh') { 'build_rowboat.py' } else { 'review_rowboat.py' }
$flags = @($project, "-ExecutePythonScript=$PSScriptRoot\$script",
    '-EnablePlugins=GeometryScripting,PythonScriptPlugin,EditorScriptingUtilities,Water',
    '-nosound','-nop4','-NoSplash','-stdout','-FullStdOutLogOutput')
if ($Mode -ne 'Inspect') { $flags += @('-unattended','-RenderOffscreen') }
$ok = $false
& $Editor @flags | ForEach-Object {
    if ($_ -match 'TERN OK:') { $ok = $true }
    if ($_ -match 'TERN |LogPython: (Error|Warning)|Fatal error|Failed to compile|LogBlueprint: Error|LogGeometry.*Error|LogPhysics: Warning') {
        Write-Output $_
    }
}
if ($LASTEXITCODE -or !$ok) { throw "Tern $Mode failed. Inspect MyProject/Saved/Logs." }

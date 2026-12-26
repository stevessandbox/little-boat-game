param(
    [string] $Editor = 'D:\UnrealEngine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
)
$ErrorActionPreference = 'Stop'
$project = (Resolve-Path "$PSScriptRoot\..\..\MyProject.uproject").Path
$tools = $PSScriptRoot
$report = & $Editor $project '-run=pythonscript' "-script=$tools\diag_simple_beach.py" `
    '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities' `
    '-AllowCommandletRendering' '-RenderOffscreen' '-unattended' '-nosound' '-nop4' '-NoSplash' `
    '-stdout' '-FullStdOutLogOutput' '-dpcvars=r.CustomDepth=2' |
    Select-String 'LogPython:|Beach diagnostics|Wrote |Error:|Failed to compile|Fatal error'
$report | ForEach-Object { $_.Line }
$errors = $report | Where-Object { $_ -match 'Error:|Failed to compile' -and $_ -notmatch 'HttpListener unable to bind|MCP server listener could not start' }
if ($LASTEXITCODE -or $errors) {
    throw "WaterLab v082 beach diagnostics failed ($LASTEXITCODE); inspect the Unreal log"
}

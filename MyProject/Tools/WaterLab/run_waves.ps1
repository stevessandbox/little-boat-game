param(
    [ValidateSet('Check','Bench','Film')] [string] $Mode = 'Check',
    [ValidateSet(25,50)] [int] $Grid = 25,
    [string] $Editor = 'D:\UnrealEngine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
)
$ErrorActionPreference = 'Stop'
$project = (Resolve-Path "$PSScriptRoot\..\..\MyProject.uproject").Path
$folder = Join-Path (Split-Path $project) "Saved\WaterLab_v03\$Grid"
$flags = @($project, '/Game/WaterLab_v03/L_WaterLab_v03', '-game', '-dx12',
    '-RenderOffscreen', '-Windowed', '-ForceRes', '-NoVSync', '-nosound',
    '-unattended', '-nop4', '-NoSplash', '-stdout', '-FullStdOutLogOutput',
    '-ExecCmds=r.ScreenPercentage 100,t.MaxFPS 0,r.VSync 0', "-LabRun=$Mode")
if ($Grid -eq 50) { $flags += '-LabGrid50' }
if ($Mode -eq 'Bench') { $flags += '-ResX=1920','-ResY=1080' }
elseif ($Mode -eq 'Film') { $flags += '-ResX=1280','-ResY=720' }
else { $flags += '-ResX=1600','-ResY=900' }

$started = Get-Date
$report = & $Editor @flags | Select-String 'WaterLab |Error:|Failed to compile|Fatal error|LogRHI:.*Name:'
$report | ForEach-Object { $_.Line }
if ($LASTEXITCODE -or !($report -match 'WaterLab result PASS')) {
    throw "Unreal $Mode failed or did not report success ($LASTEXITCODE)"
}
if ($Mode -eq 'Bench') { return }

function Confirm-Shot($name) {
    if ((Get-Item "$folder\$name.png").LastWriteTime -lt $started) {
        throw "No fresh $name capture"
    }
}
if ($Mode -eq 'Check') {
    foreach ($name in 'Gameplay','Low','Overhead','Probes') { Confirm-Shot $name }
} else {
    foreach ($name in 'Gameplay','Low') {
        0..149 | ForEach-Object { Confirm-Shot ('{0}_{1:D3}' -f $name,$_) }
        & ffmpeg -hide_banner -loglevel error -y -framerate 30 -i "$folder\${name}_%03d.png" `
            -frames:v 150 -c:v libx264 -crf 16 -pix_fmt yuv420p -movflags +faststart "$folder\$name.mp4"
        if ($LASTEXITCODE) { throw "Could not encode $name" }
    }
}

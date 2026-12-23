param(
    [ValidateSet('Check','Bench','Film')] [string] $Mode = 'Check',
    [ValidateSet(25,50)] [int] $Grid = 25,
    [string] $Editor = 'D:\UnrealEngine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
)
$ErrorActionPreference = 'Stop'
$project = (Resolve-Path "$PSScriptRoot\..\..\MyProject.uproject").Path
$folder = Join-Path (Split-Path $project) "Saved\WaterLab_v031\$Grid"
$shapes = 'Sinusoidal','Sharpened','Gerstner'
$flags = @($project, '/Game/WaterLab_v031/L_WaterLab_v031', '-game', '-dx12',
    '-RenderOffscreen', '-Windowed', '-ForceRes', '-NoVSync', '-nosound',
    '-unattended', '-nop4', '-NoSplash', '-stdout', '-FullStdOutLogOutput',
    '-ExecCmds=r.ScreenPercentage 100,t.MaxFPS 0,r.VSync 0', "-LagoonRun=$Mode")
if ($Grid -eq 50) { $flags += '-LabGrid50' }
if ($Mode -eq 'Bench') { $flags += '-ResX=1920','-ResY=1080' }
elseif ($Mode -eq 'Film') { $flags += '-ResX=1280','-ResY=720' }
else { $flags += '-ResX=1600','-ResY=900' }

$started = Get-Date
$report = & $Editor @flags | Select-String 'LogTemp: .*Lagoon |Error:|Failed to compile|Fatal error|LogRHI:.*Name:'
$report | ForEach-Object { $_.Line }
if ($LASTEXITCODE -or !($report -match 'Lagoon result PASS') -or ($report -match 'Error:|Failed to compile')) {
    throw "Lagoon $Mode failed or missing success marker ($LASTEXITCODE)"
}
if ($Mode -eq 'Bench') { return }

function Confirm-Shot($name) {
    if ((Get-Item "$folder\$name.png").LastWriteTime -lt $started) {
        throw "Missing fresh $name capture"
    }
}
if ($Mode -eq 'Check') {
    foreach ($shape in $shapes) {
        foreach ($view in 'Gameplay','Overhead','Low','Crest','Probes','Normal') {
            Confirm-Shot "${shape}_$view"
        }
    }
    return
}

$codec = '-c:v','libx264','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart'
$font = "$env:WINDIR\Fonts\arial.ttf".Replace('\','/').Replace(':','\:')
foreach ($view in 'Low','Crest') {
    $clips = @()
    $filters = @()
    # Include the fixed hull as a reference for the moving waterline.
    $top = if ($view -eq 'Crest') { 138 } else { 260 }
    foreach ($shape in $shapes) {
        $name = "${shape}_$view"
        0..149 | ForEach-Object { Confirm-Shot ('{0}_{1:D3}' -f $name,$_) }
        & ffmpeg -hide_banner -loglevel error -y -framerate 30 -i "$folder\${name}_%03d.png" `
            -frames:v 150 @codec "$folder\$name.mp4"
        if ($LASTEXITCODE) { throw "Could not encode $name" }
        $clips += '-i',"$folder\$name.mp4"
        $i = $filters.Count
        $filters += "[${i}:v]crop=1280:360:0:${top},drawtext=fontfile='$font':text=${shape}:fontsize=23:fontcolor=white:box=1:boxcolor=black@0.55:boxborderw=8:x=20:y=18[v$i]"
    }
    $filter = ($filters -join ';') + ';[v0][v1][v2]vstack=inputs=3'
    & ffmpeg -hide_banner -loglevel error -y @clips -filter_complex $filter @codec "$folder\Compare_$view.mp4"
    if ($LASTEXITCODE) { throw "Could not stack $view comparison" }
    & ffmpeg -hide_banner -loglevel error -y -ss 1.97 -i "$folder\Compare_$view.mp4" -frames:v 1 "$folder\Compare_$view.png"
    if ($LASTEXITCODE) { throw "Could not extract $view comparison frame" }
}

param(
    [ValidateSet('Check','Film','Bench','Boat','Depth','Cases')] [string] $Mode = 'Check',
    [string] $Editor = 'D:\UnrealEngine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
)
$ErrorActionPreference = 'Stop'
$project = (Resolve-Path "$PSScriptRoot\..\..\MyProject.uproject").Path
$folder = Join-Path (Split-Path $project) 'Saved\WaterLab_v05'
$flags = @($project,'/Game/WaterLab_v05/L_WaterLab_v05','-game','-dx12','-RenderOffscreen',
    '-Windowed','-ForceRes','-NoVSync','-nosound','-unattended','-nop4','-NoSplash',
    '-stdout','-FullStdOutLogOutput','-ExecCmds=r.ScreenPercentage 100,t.MaxFPS 0,r.VSync 0')
if ($Mode -eq 'Depth') {
    $flags += '-LagoonRun=Check',"-UserDir=$folder\Depth",'-ResX=1600','-ResY=900'
    $success = 'Lagoon result PASS'
} elseif ($Mode -eq 'Boat') {
    $flags += '-BoatRun=Check','-BoatRunDir=WaterLab_v05','-ResX=1280','-ResY=720'
    $success = 'BoatRun Check result PASS'
} elseif ($Mode -eq 'Bench') {
    $flags += '-ShoreRun=Bench','-ResX=1920','-ResY=1080'
    $success = 'ShoreRun Bench result PASS'
} else {
    $flags += "-ShoreRun=$Mode",'-ResX=1280','-ResY=720'
    $success = "ShoreRun $Mode result PASS"
}
$started = Get-Date
$report = & $Editor @flags | Select-String 'LogTemp: .*(ShoreRun|Shore |BoatRun|Lagoon )|Error:|Failed to compile|Fatal error|cycle detected'
$report | ForEach-Object { $_.Line }
$errors = $report | Where-Object { $_ -match 'Error:|Failed to compile|cycle detected' -and $_ -notmatch 'HttpListener unable to bind|MCP server listener could not start' }
if ($LASTEXITCODE -or !($report -match $success) -or $errors) {
    throw "WaterLab v0.5 $Mode failed ($LASTEXITCODE); inspect the Unreal log"
}
if ($Mode -eq 'Depth' -or $Mode -eq 'Bench') { return }
function Confirm-Fresh($file) {
    if ((Get-Item "$folder\$file").LastWriteTime -lt $started) { throw "Stale output: $file" }
}
if ($Mode -eq 'Cases') {
    Confirm-Fresh 'Cases.csv'
    foreach ($case in 'Flat','Lagoon','Reduced','Increased','Rotated','Fast') {
        foreach ($view in 'Shore','Overhead') {
            foreach ($shot in '000','045','090') {
                Confirm-Fresh "${case}_${view}_$shot.png"
            }
        }
    }
    & python -B "$PSScriptRoot\verify_shore.py" "$folder\Cases.csv"
    if ($LASTEXITCODE) { throw 'Shore verification failed' }
    return
}
if ($Mode -eq 'Boat') {
    Confirm-Fresh 'Check.csv'
    & python -B "$PSScriptRoot\verify_float.py" "$folder\Check.csv"
    if ($LASTEXITCODE) { throw 'Boat verification failed' }
    Copy-Item "$folder\Check.csv" "$folder\BoatCheck.csv" -Force
    return
}
Confirm-Fresh "$Mode.csv"
& python -B "$PSScriptRoot\verify_shore.py" "$folder\$Mode.csv"
if ($LASTEXITCODE) { throw 'Shore verification failed' }
if ($Mode -ne 'Film') { return }

foreach ($view in 'Overhead','Low','Gameplay','Shore') {
    Confirm-Fresh "${view}_060.png"
    Copy-Item "$folder\${view}_060.png" "$folder\$view.png" -Force
    if ($view -eq 'Overhead') {
        & python -B -c "from PIL import Image; import numpy as np; im=np.asarray(Image.open(r'$folder\Overhead_000.png').convert('L')); raise SystemExit(0 if im.mean()>80 else 1)"
        if ($LASTEXITCODE) { throw 'Overhead_000.png is still unsettled; lighting warmup failed' }
    }
    0..179 | ForEach-Object { Confirm-Fresh ('{0}_{1:D3}.png' -f $view,$_) }
    & ffmpeg -hide_banner -loglevel error -y -framerate 30 -i "$folder\${view}_%03d.png" `
        -frames:v 180 -c:v libx264 -crf 16 -pix_fmt yuv420p -movflags +faststart "$folder\$view.mp4"
    if ($LASTEXITCODE) { throw "Could not encode $view" }
}

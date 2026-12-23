param(
    [ValidateSet('Check','Live','Depth','Film')] [string] $Mode = 'Check',
    [string] $Editor = 'D:\UnrealEngine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
)
$ErrorActionPreference = 'Stop'
$project = (Resolve-Path "$PSScriptRoot\..\..\MyProject.uproject").Path
$folder = Join-Path (Split-Path $project) 'Saved\WaterLab_v04'
$flags = @($project,'/Game/WaterLab_v04/L_WaterLab_v04','-game','-dx12','-RenderOffscreen',
    '-Windowed','-ForceRes','-NoVSync','-nosound','-unattended','-nop4','-NoSplash',
    '-stdout','-FullStdOutLogOutput','-ExecCmds=r.ScreenPercentage 100,t.MaxFPS 0,r.VSync 0')
if ($Mode -eq 'Depth') {
    # Never share the older verification driver's hardcoded Saved/WaterLab_v031 folder.
    $flags += '-LagoonRun=Check',"-UserDir=$folder\Depth",'-ResX=1600','-ResY=900'
    $success = 'Lagoon result PASS'
} else {
    $flags += "-BoatRun=$Mode",'-ResX=1280','-ResY=720'
    $success = "BoatRun $Mode result PASS"
}
$started = Get-Date
$report = & $Editor @flags | Select-String 'LogTemp: .*(BoatRun|Lagoon )|Error:|Failed to compile|Fatal error|cycle detected'
$report | ForEach-Object { $_.Line }
if ($LASTEXITCODE -or !($report -match $success) -or ($report -match 'Error:|Failed to compile|cycle detected')) {
    throw "WaterLab v0.4 $Mode failed ($LASTEXITCODE); inspect the Unreal log"
}
if ($Mode -eq 'Depth') { return }
function Confirm-Fresh($file) {
    if ((Get-Item "$folder\$file").LastWriteTime -lt $started) { throw "Stale output: $file" }
}
Confirm-Fresh "$Mode.csv"
& python -B "$PSScriptRoot\verify_float.py" "$folder\$Mode.csv"
if ($LASTEXITCODE) { throw 'Motion verification failed' }
if ($Mode -ne 'Film') { return }

foreach ($view in 'Crest','Low','Gameplay','Overhead') {
    Confirm-Fresh "${view}_060.png"
    Copy-Item "$folder\${view}_060.png" "$folder\$view.png" -Force
    if ($view -eq 'Overhead') { continue }
    0..179 | ForEach-Object { Confirm-Fresh ('{0}_{1:D3}.png' -f $view,$_) }
    & ffmpeg -hide_banner -loglevel error -y -framerate 30 -i "$folder\${view}_%03d.png" `
        -frames:v 180 -c:v libx264 -crf 16 -pix_fmt yuv420p -movflags +faststart "$folder\$view.mp4"
    if ($LASTEXITCODE) { throw "Could not encode $view" }
}

param(
    [ValidateSet('Check','Film','Bench','Retreat','HideRetreat','HideBench')] [string] $Mode = 'Check',
    [string] $Editor = 'D:\UnrealEngine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe',
    [string] $WashRunDir = ''
)
$ErrorActionPreference = 'Stop'
$project = (Resolve-Path "$PSScriptRoot\..\..\MyProject.uproject").Path
$folder = Join-Path (Split-Path $project) 'Saved\WaterLab_v06ALine'
if ($WashRunDir) { $folder = Join-Path (Split-Path $project) "Saved\$WashRunDir" }
elseif ($Mode -eq 'Retreat') { $folder = Join-Path (Split-Path $project) 'Saved\WaterLab_v06ALine_retreat' }
elseif ($Mode -eq 'HideRetreat') { $folder = Join-Path (Split-Path $project) 'Saved\WaterLab_v06ALine_hide' }
if (-not $WashRunDir) {
    $WashRunDir = if ($Mode -eq 'Retreat') { 'WaterLab_v06ALine_retreat' }
        elseif ($Mode -eq 'HideRetreat') { 'WaterLab_v06ALine_hide' }
        else { 'WaterLab_v06ALine' }
}
$flags = @($project,'/Game/WaterLab_v06ALine/L_WaterLab_v06ALine','-game','-dx12','-RenderOffscreen',
    '-Windowed','-ForceRes','-NoVSync','-nosound','-unattended','-nop4','-NoSplash',
    '-stdout','-FullStdOutLogOutput','-dpcvars=r.CustomDepth=2',
    '-DisablePlugins=SailorPrototype',
    '-ExecCmds=r.ScreenPercentage 100,t.MaxFPS 0,r.VSync 0')
$flags += "-WashRunDir=$WashRunDir"
if ($Mode -eq 'Bench') {
    $flags += '-WashRun=Bench','-ResX=1920','-ResY=1080'
    $success = 'WashRun Bench result PASS'
} elseif ($Mode -eq 'HideBench') {
    $flags += '-WashRun=Bench','-WashHide','-ResX=1920','-ResY=1080'
    $success = 'WashRun Bench result PASS'
} elseif ($Mode -eq 'HideRetreat') {
    $flags += '-WashRun=Retreat','-WashHide','-ResX=1280','-ResY=720'
    $success = 'WashRun Retreat result PASS'
} else {
    $flags += "-WashRun=$Mode",'-ResX=1280','-ResY=720'
    $success = "WashRun $Mode result PASS"
}
$started = Get-Date
$report = & $Editor @flags | Select-String 'LogTemp: .*(WashRun|Wash |BoatRun|Lagoon )|Error:|Failed to compile|Fatal error|cycle detected'
$report | ForEach-Object { $_.Line }
$errors = $report | Where-Object { $_ -match 'Error:|Failed to compile|cycle detected' -and $_ -notmatch 'HttpListener unable to bind|MCP server listener could not start' }
if ($LASTEXITCODE -or !($report -match $success) -or $errors) {
    throw "WaterLab v0.6ALine $Mode failed ($LASTEXITCODE); inspect the Unreal log"
}
if ($Mode -eq 'Bench' -or $Mode -eq 'HideBench') { return }
function Confirm-Fresh($file) {
    if ((Get-Item "$folder\$file").LastWriteTime -lt $started) { throw "Stale output: $file" }
}
if ($Mode -eq 'Retreat') {
    foreach ($view in 'CloseSouth','CloseNorth','CloseSteepNorth','OverheadSouth') {
        Confirm-Fresh "${view}_t0.00_wash.png"
        Confirm-Fresh "${view}_t5.50_wash.png"
    }
    return
}
if ($Mode -eq 'HideRetreat') {
    foreach ($view in 'CloseSouth','CloseNorth','CloseSteepNorth','OverheadSouth') {
        Confirm-Fresh "${view}_t0.00_hide.png"
        Confirm-Fresh "${view}_t5.50_hide.png"
    }
    return
}
Confirm-Fresh "$Mode.csv"
& python -B "$PSScriptRoot\verify_wash.py" "$folder\$Mode.csv"
if ($LASTEXITCODE) { throw 'Wash verification failed' }
if ($Mode -ne 'Film') { return }

foreach ($view in 'Overhead','Low','Gameplay','Shore') {
    Confirm-Fresh "${view}_060.png"
    Copy-Item "$folder\${view}_060.png" "$folder\$view.png" -Force
    0..179 | ForEach-Object { Confirm-Fresh ('{0}_{1:D3}.png' -f $view,$_) }
    & ffmpeg -hide_banner -loglevel error -y -framerate 30 -i "$folder\${view}_%03d.png" `
        -frames:v 180 -c:v libx264 -crf 16 -pix_fmt yuv420p -movflags +faststart "$folder\$view.mp4"
    if ($LASTEXITCODE) { throw "Could not encode $view" }
}

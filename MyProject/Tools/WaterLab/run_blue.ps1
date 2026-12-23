param(
    [ValidateSet('Check','Film','Foam')] [string] $Mode = 'Check',
    [ValidateSet(25,50)] [int] $Grid = 25,
    [string] $Editor = 'D:\UnrealEngine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
)
$ErrorActionPreference = 'Stop'
$project = (Resolve-Path "$PSScriptRoot\..\..\MyProject.uproject").Path
$saved = Join-Path (Split-Path $project) 'Saved'
$root = "$saved\WaterLab_v032"
# The unmodified v0.3.1 test driver has a fixed output name. Redirect the
# entire game process so it cannot overwrite a single reference capture.
$userDir = "$root\Runs\$Mode"
$raw = "$userDir\Saved\WaterLab_v031\$Grid"
$out = "$root\$Grid"
$run = if ($Mode -eq 'Film') { 'Film' } else { 'Check' }
$flags = @($project, '/Game/WaterLab_v032/L_WaterLab_v032', '-game','-dx12',
    '-RenderOffscreen','-Windowed','-ForceRes','-NoVSync','-nosound','-unattended',
    '-nop4','-NoSplash','-stdout','-FullStdOutLogOutput',"-UserDir=$userDir","-LagoonRun=$run")
if ($Grid -eq 50) { $flags += '-LabGrid50' }
if ($run -eq 'Film') { $flags += '-ResX=1280','-ResY=720' }
else { $flags += '-ResX=1600','-ResY=900' }
$cmd = 'r.ScreenPercentage 100,t.MaxFPS 0,r.VSync 0'
if ($Mode -eq 'Foam') {
    # The driver clears MID overrides between shapes. Reapply only in this
    # disposable process; never write diagnostic values to a material asset.
    $flags += '-EnablePlugins=PythonScriptPlugin','-ForceEnablePython'
    $cmd += ",py import unreal as u; a=next(x for x in u.ObjectIterator(u.LagoonSurface) if not x.get_name().startswith('Default__')); m=a.get_component_by_class(u.StaticMeshComponent).get_material(0); preview=lambda dt:m.set_scalar_parameter_value(*(['CrestFoamIntensity']+[1.])); preview(0); handle=u.register_slate_pre_tick_callback(preview); u.log('Foam preview '+str(m.get_scalar_parameter_value('CrestFoamIntensity')))"
}
$flags += "-ExecCmds=$cmd"
$started = Get-Date
$report = & $Editor @flags | Select-String 'LogTemp: .*Lagoon |LogPython: Foam preview|Error:|Failed to compile|Fatal error'
$report | ForEach-Object { $_.Line }
if ($LASTEXITCODE -or !($report -match 'Lagoon result PASS') -or ($report -match 'Error:|Failed to compile')) {
    throw "Blue lagoon $Mode failed ($LASTEXITCODE)"
}
if ($Mode -eq 'Foam' -and !($report -match 'Foam preview 1.0')) { throw 'Missing foam preview override' }

New-Item -ItemType Directory -Force -Path $out | Out-Null
function Confirm-Shot($name) {
    if ((Get-Item "$raw\$name.png").LastWriteTime -lt $started) { throw "Stale shot: $name" }
}
if ($run -eq 'Check') {
    foreach ($view in 'Gameplay','Overhead','Low','Crest','Normal','Probes') {
        Confirm-Shot "Gerstner_$view"
        $name = if ($Mode -eq 'Foam') { "Foam_$view" } else { "Gerstner_$view" }
        Copy-Item "$raw\Gerstner_$view.png" "$out\$name.png" -Force
    }
    return
}

foreach ($view in 'Crest','Low') {
    $name = "Gerstner_$view"
    0..149 | ForEach-Object { Confirm-Shot ('{0}_{1:D3}' -f $name,$_) }
    & ffmpeg -hide_banner -loglevel error -y -framerate 30 -i "$raw\${name}_%03d.png" `
        -frames:v 150 -c:v libx264 -crf 16 -pix_fmt yuv420p -movflags +faststart "$out\$name.mp4"
    if ($LASTEXITCODE) { throw "Could not encode $name" }
}

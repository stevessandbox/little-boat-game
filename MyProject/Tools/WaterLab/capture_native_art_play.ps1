param(
    [string] $Cameras = 'Gameplay,Overhead,BeachGentle,BeachCurved,RockShore,SteepCoast,InletClose,InletOcean,LakeClose,Underwater,UnderwaterUp,SurfaceCross,BoatOcean,BoatShallow,BoatInlet,BoatLake',
    [int] $WaitSeconds = 16,
    [string] $OutDir = 'D:\GitHubRepos\little-boat-game\MyProject\Saved\WaterLab_v088NativeWaterArt\play_capture'
)
$ErrorActionPreference = 'Stop'
$project = 'D:\GitHubRepos\little-boat-game\MyProject\MyProject.uproject'
$map = '/Game/WaterLab_v088NativeWaterArt/L_WaterLab_v088NativeWaterArt'
$editor = 'D:\UnrealEngine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$tools = $PSScriptRoot
$userDir = 'D:\GitHubRepos\little-boat-game\MyProject\Saved\WaterLab_v088NativeWaterArt\play_shared\UserDir'
New-Item -ItemType Directory -Force -Path $OutDir, $userDir | Out-Null

Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public static class NativePrintWinArt {
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr hWnd, out RECT lpRect);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr hWnd, IntPtr hdcBlt, uint nFlags);
    [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
    public struct RECT { public int Left; public int Top; public int Right; public int Bottom; }
}
"@
[NativePrintWinArt]::SetProcessDPIAware() | Out-Null

function Save-GameWindow([string] $path) {
    $proc = Get-Process | Where-Object {
        $_.ProcessName -like 'UnrealEditor*' -and
        $_.MainWindowTitle -like 'MyProject*' -and
        $_.MainWindowTitle -notlike '*Unreal Editor*'
    } | Select-Object -First 1
    if (-not $proc) { throw "Game window not found for $path" }
    $rect = New-Object NativePrintWinArt+RECT
    [NativePrintWinArt]::GetClientRect($proc.MainWindowHandle, [ref] $rect) | Out-Null
    $width = [Math]::Max(1, $rect.Right - $rect.Left)
    $height = [Math]::Max(1, $rect.Bottom - $rect.Top)
    $bmp = New-Object System.Drawing.Bitmap $width, $height
    $gfx = [System.Drawing.Graphics]::FromImage($bmp)
    $hdc = $gfx.GetHdc()
    [NativePrintWinArt]::PrintWindow($proc.MainWindowHandle, $hdc, 2) | Out-Null
    $gfx.ReleaseHdc($hdc)
    $maxX = 0
    $maxY = 0
    for ($y = 0; $y -lt $height; $y += 3) {
        for ($x = 0; $x -lt $width; $x += 3) {
            $c = $bmp.GetPixel($x, $y)
            if ($c.R -gt 8 -or $c.G -gt 8 -or $c.B -gt 8) {
                if ($x -gt $maxX) { $maxX = $x }
                if ($y -gt $maxY) { $maxY = $y }
            }
        }
    }
    $cropW = [Math]::Min($width, [Math]::Max(1, $maxX + 3))
    $cropH = [Math]::Min($height, [Math]::Max(1, $maxY + 3))
    if ($cropH -lt 400) {
        $gfx.Dispose()
        $bmp.Dispose()
        throw "PrintWindow capture was too small (${cropW}x${cropH}) for $path"
    }
    $crop = $bmp.Clone((New-Object System.Drawing.Rectangle 0, 0, $cropW, $cropH), $bmp.PixelFormat)
    $crop.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
    $crop.Dispose()
    $gfx.Dispose()
    $bmp.Dispose()
}

$cameraList = @($Cameras.Split(',') | ForEach-Object { $_.Trim() } | Where-Object { $_ })
foreach ($camera in $cameraList) {
    $env:WATERLAB_PLAY_CAMERA = $camera
    & $editor $project "-ExecutePythonScript=$tools\set_native_art_play_camera.py" '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass' '-unattended' '-nosound' '-nop4' '-NoSplash' '-stdout' '-FullStdOutLogOutput' | Out-Null
    if ($LASTEXITCODE) { throw "Could not select camera $camera" }
    $game = Start-Process -FilePath $editor -ArgumentList @(
        $project, $map, '-game', '-dx12', '-Windowed', '-ForceRes',
        '-ResX=1920', '-ResY=1080', '-nosound', '-nosplash',
        '-DisablePlugins=SailorPrototype,WaterLabHybrid,WaterLabLagoon,WaterLabWaves',
        "-UserDir=$userDir"
    ) -PassThru
    $ready = $false
    for ($i = 0; $i -lt 40 -and -not $ready; $i++) {
        Start-Sleep -Seconds 1
        $game.Refresh()
        if ($game.MainWindowTitle) { $ready = $true }
    }
    Start-Sleep -Seconds $WaitSeconds
    $dest = Join-Path $OutDir "$camera.png"
    $saved = $false
    for ($attempt = 1; $attempt -le 3 -and -not $saved; $attempt++) {
        try {
            Save-GameWindow $dest
            $saved = $true
        } catch {
            if ($attempt -eq 3) { throw }
            Start-Sleep -Seconds 3
        }
    }
    if ($camera -in @('BeachGentle', 'BoatOcean', 'InletClose', 'LakeClose')) {
        Start-Sleep -Seconds 5
        Save-GameWindow (Join-Path $OutDir "${camera}_later.png")
    }
    Stop-Process -Id $game.Id -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 2
    Write-Output "Captured $dest"
}

$env:WATERLAB_PLAY_CAMERA = 'Gameplay'
& $editor $project "-ExecutePythonScript=$tools\set_native_art_play_camera.py" '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass' '-unattended' '-nosound' '-nop4' '-NoSplash' '-stdout' '-FullStdOutLogOutput' | Out-Null
Write-Output "Play captures written to $OutDir"

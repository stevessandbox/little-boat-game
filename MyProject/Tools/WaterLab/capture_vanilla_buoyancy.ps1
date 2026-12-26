$ErrorActionPreference = 'Stop'
$project = 'D:\GitHubRepos\little-boat-game\MyProject\MyProject.uproject'
$map = '/Game/WaterLab_v086VanillaWater/L_WaterLab_v086VanillaWater'
$editor = 'D:\UnrealEngine\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$tools = $PSScriptRoot
$outDir = 'D:\GitHubRepos\little-boat-game\MyProject\Saved\WaterLab_v086VanillaWater\play_capture'
$userDir = 'D:\GitHubRepos\little-boat-game\MyProject\Saved\WaterLab_v086VanillaWater\play_shared\UserDir'
New-Item -ItemType Directory -Force -Path $outDir, $userDir | Out-Null

Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public static class VanillaPrintWin {
    [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr hWnd, out RECT lpRect);
    [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr hWnd, IntPtr hdcBlt, uint nFlags);
    [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
    public struct RECT { public int Left; public int Top; public int Right; public int Bottom; }
}
"@
[VanillaPrintWin]::SetProcessDPIAware() | Out-Null

function Save-GameWindow([string] $path) {
    $proc = Get-Process | Where-Object { $_.MainWindowTitle -like 'MyProject*' -and $_.ProcessName -like 'UnrealEditor*' } | Select-Object -First 1
    if (-not $proc) { throw "Game window not found for $path" }
    $rect = New-Object VanillaPrintWin+RECT
    [VanillaPrintWin]::GetClientRect($proc.MainWindowHandle, [ref] $rect) | Out-Null
    $width = [Math]::Max(1, $rect.Right - $rect.Left)
    $height = [Math]::Max(1, $rect.Bottom - $rect.Top)
    $bmp = New-Object System.Drawing.Bitmap $width, $height
    $gfx = [System.Drawing.Graphics]::FromImage($bmp)
    $hdc = $gfx.GetHdc()
    [VanillaPrintWin]::PrintWindow($proc.MainWindowHandle, $hdc, 2) | Out-Null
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
    if ($cropH -lt 400) { throw "PrintWindow capture was too small for $path" }
    $crop = $bmp.Clone((New-Object System.Drawing.Rectangle 0, 0, $cropW, $cropH), $bmp.PixelFormat)
    $crop.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
    $crop.Dispose()
    $gfx.Dispose()
    $bmp.Dispose()
}

$env:WATERLAB_PLAY_CAMERA = 'BuoyancyOcean'
& $editor $project "-ExecutePythonScript=$tools\set_vanilla_play_camera.py" '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass' '-unattended' '-nosound' '-nop4' '-NoSplash' '-stdout' '-FullStdOutLogOutput' | Out-Null
$game = Start-Process -FilePath $editor -ArgumentList @(
    $project, $map, '-game', '-dx12', '-Windowed', '-ForceRes',
    '-ResX=1920', '-ResY=1080', '-nosound', '-nosplash',
    '-DisablePlugins=SailorPrototype,WaterLabHybrid,WaterLabLagoon,WaterLabWaves',
    "-UserDir=$userDir"
) -PassThru
$deadline = (Get-Date).AddSeconds(40)
do {
    Start-Sleep -Seconds 1
    $proc = Get-Process -Id $game.Id -ErrorAction SilentlyContinue
} while ((-not $proc -or -not $proc.MainWindowTitle) -and (Get-Date) -lt $deadline)
Start-Sleep -Seconds 10
foreach ($seconds in 10, 14, 18, 22) {
    if ($seconds -ne 10) { Start-Sleep -Seconds 4 }
    $dest = Join-Path $outDir "BuoyancyOcean_t$seconds.png"
    $saved = $false
    for ($attempt = 1; $attempt -le 3 -and -not $saved; $attempt++) {
        try {
            Save-GameWindow $dest
            $saved = $true
        } catch {
            if ($attempt -eq 3) { throw }
            Start-Sleep -Seconds 2
        }
    }
    Write-Output "Captured BuoyancyOcean_t$seconds.png"
}
Stop-Process -Id $game.Id -Force -ErrorAction SilentlyContinue
$env:WATERLAB_PLAY_CAMERA = 'Gameplay'
& $editor $project "-ExecutePythonScript=$tools\set_vanilla_play_camera.py" '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass' '-unattended' '-nosound' '-nop4' '-NoSplash' '-stdout' '-FullStdOutLogOutput' | Out-Null
Write-Output 'Buoyancy sequence written'

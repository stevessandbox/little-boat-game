param(
    [string] $Camera = 'Gameplay',
    [int] $WaitSeconds = 16
)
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

$env:WATERLAB_PLAY_CAMERA = $Camera
& $editor $project "-ExecutePythonScript=$tools\set_vanilla_play_camera.py" '-EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities,Water,Landmass' '-unattended' '-nosound' '-nop4' '-NoSplash' '-stdout' '-FullStdOutLogOutput' | Out-Null
if ($LASTEXITCODE) { throw "Could not select camera $Camera" }

$game = Start-Process -FilePath $editor -ArgumentList @(
    $project, $map, '-game', '-dx12', '-Windowed', '-ForceRes',
    '-ResX=1920', '-ResY=1080', '-nosound', '-nosplash',
    '-DisablePlugins=SailorPrototype,WaterLabHybrid,WaterLabLagoon,WaterLabWaves',
    "-UserDir=$userDir"
) -PassThru
Start-Sleep -Seconds $WaitSeconds
$proc = Get-Process -Id $game.Id
$rect = New-Object VanillaPrintWin+RECT
[VanillaPrintWin]::GetClientRect($proc.MainWindowHandle, [ref] $rect) | Out-Null
$width = [Math]::Max(1, $rect.Right - $rect.Left)
$height = [Math]::Max(1, $rect.Bottom - $rect.Top)
$bmp = New-Object System.Drawing.Bitmap $width, $height
$gfx = [System.Drawing.Graphics]::FromImage($bmp)
$hdc = $gfx.GetHdc()
$ok = [VanillaPrintWin]::PrintWindow($proc.MainWindowHandle, $hdc, 2)
$gfx.ReleaseHdc($hdc)
$dest = Join-Path $outDir "$Camera.printwindow.png"
$bmp.Save($dest, [System.Drawing.Imaging.ImageFormat]::Png)
$gfx.Dispose()
$bmp.Dispose()
Stop-Process -Id $game.Id -Force -ErrorAction SilentlyContinue
Write-Output "PrintWindow ok=$ok size=${width}x${height} wrote $dest"

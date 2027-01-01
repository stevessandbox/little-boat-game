param([ValidateSet('before', 'after')] [string] $Stage = 'before')
# Hashes tracked project files and stock Water plugin content.
# Prototype 17 may add isolated 3D crab files. Existing prototypes stay unchanged.
# The approved GroundZ interpolation may also change LandWildlife source.
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path "$PSScriptRoot\..\..\..\..").Path
$saved = "$repo\MyProject\Saved\IslandStyle\Prototype17"
New-Item -ItemType Directory -Force $saved | Out-Null
$allowedPrefix = @(
    'MyProject/Content/IslandStyle/Prototype17/',
    'MyProject\Content\IslandStyle\Prototype17\',
    'MyProject/Tools/IslandStyle/Prototype17/',
    'MyProject\Tools\IslandStyle\Prototype17\',
    'MyProject/Plugins/CrabStride/',
    'MyProject\Plugins\CrabStride\',
    'MyProject/Plugins/LandWildlife/',
    'MyProject\Plugins\LandWildlife\',
    'MyProject/Plugins/CrabFoliage/',
    'MyProject\Plugins\CrabFoliage\'
)
Push-Location $repo
try {
    if ($Stage -eq 'before') {
        $files = @(git ls-files MyProject) + @(Get-ChildItem -Recurse -File 'D:\UnrealEngine\UE_5.9\Engine\Plugins\Experimental\Water\Content' | ForEach-Object FullName)
    } else {
        $files = Get-Content "$saved\hashes_before.txt" | ForEach-Object { $_.Substring(66) }
    }
    $sha = [System.Security.Cryptography.SHA256]::Create()
    $lines = foreach ($f in $files) {
        $p = if ([IO.Path]::IsPathRooted($f)) { $f } else { Join-Path $repo $f }
        $s = [IO.File]::Open($p, 'Open', 'Read', 'ReadWrite')
        try { ([BitConverter]::ToString($sha.ComputeHash($s)) -replace '-', '') + "  $f" } finally { $s.Dispose() }
    }
    $lines | Set-Content "$saved\hashes_$Stage.txt"
    "$($lines.Count) files hashed"
    if ($Stage -eq 'after') {
        $d = Compare-Object (Get-Content "$saved\hashes_before.txt") (Get-Content "$saved\hashes_after.txt")
        $blocked = @()
        foreach ($row in $d) {
            $path = $row.InputObject.Substring(66)
            $ok = $false
            foreach ($prefix in $allowedPrefix) {
                if ($path.StartsWith($prefix)) { $ok = $true; break }
            }
            if (-not $ok) { $blocked += $row }
        }
        if ($d) { $d | Format-Table -AutoSize | Out-String -Width 300 }
        if ($blocked) { throw 'Protected files changed' }
        if ($d) { 'Only allowed Prototype 17 or LandWildlife files changed' } else { 'All hashes unchanged' }
    }
} finally { Pop-Location }

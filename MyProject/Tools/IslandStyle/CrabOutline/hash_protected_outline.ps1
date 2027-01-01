param([ValidateSet('before', 'after')] [string] $Stage = 'before')
# Hashes tracked project files and stock Water plugin content.
# The isolated CrabOutline experiment may change its own plugin, tools and material.
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path "$PSScriptRoot\..\..\..\..").Path
$saved = "$repo\MyProject\Saved\IslandStyle\CrabOutline"
New-Item -ItemType Directory -Force $saved | Out-Null
$allowedPrefix = @(
    'MyProject/Plugins/CrabOutline/',
    'MyProject\Plugins\CrabOutline\',
    'MyProject/Tools/IslandStyle/CrabOutline/',
    'MyProject\Tools\IslandStyle\CrabOutline\',
    'MyProject/Content/IslandStyle/CrabOutline/',
    'MyProject\Content\IslandStyle\CrabOutline\'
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
        if ($d) { 'Only isolated CrabOutline experiment files changed' } else { 'All hashes unchanged' }
    }
} finally { Pop-Location }

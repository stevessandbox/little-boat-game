param([ValidateSet('before', 'after')] [string] $Stage = 'before')
# Hashes tracked project files and stock Water plugin content.
# Prototype 14.4 may add new files and may change LandWildlife for isolated compatibility.
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path "$PSScriptRoot\..\..\..\..").Path
$saved = "$repo\MyProject\Saved\IslandStyle\Prototype14_4"
New-Item -ItemType Directory -Force $saved | Out-Null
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
        $allowed = @(
            'MyProject/Plugins/LandWildlife/Source/LandWildlife/Public/LandWildlifeManager.h',
            'MyProject/Plugins/LandWildlife/Source/LandWildlife/Private/LandWildlifeManager.cpp',
            'MyProject/Plugins/LandWildlife/Source/LandWildlife/Private/LandWildlifeReview.cpp',
            'MyProject\Plugins\LandWildlife\Source\LandWildlife\Public\LandWildlifeManager.h',
            'MyProject\Plugins\LandWildlife\Source\LandWildlife\Private\LandWildlifeManager.cpp',
            'MyProject\Plugins\LandWildlife\Source\LandWildlife\Private\LandWildlifeReview.cpp'
        )
        $blocked = @()
        foreach ($row in $d) {
            $path = $row.InputObject.Substring(66)
            if ($allowed -notcontains $path) { $blocked += $row }
        }
        if ($d) { $d | Format-Table -AutoSize | Out-String -Width 300 }
        if ($blocked) { throw 'Protected files changed' }
        if ($d) { 'Only isolated LandWildlife compatibility files changed' } else { 'All hashes unchanged' }
    }
} finally { Pop-Location }

param([ValidateSet('before', 'after')] [string] $Stage = 'before')
# Hashes tracked project files and stock Water plugin content.
# Native 100% may change only DefaultEngine.ini.
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path "$PSScriptRoot\..\..\..\..").Path
$saved = "$repo\MyProject\Saved\IslandStyle\VisualClarity\Native100"
New-Item -ItemType Directory -Force $saved | Out-Null
$allowed = @('MyProject/Config/DefaultEngine.ini', 'MyProject\Config\DefaultEngine.ini')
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
        $unexpected = @()
        foreach ($row in $d) {
            $path = $row.InputObject.Substring(66)
            if ($allowed -notcontains $path) { $unexpected += $row }
        }
        if ($unexpected) { $unexpected | Format-Table -AutoSize | Out-String -Width 300; throw 'Protected files changed' }
        if ($d) { 'Only DefaultEngine.ini changed' } else { 'All hashes unchanged' }
    }
} finally { Pop-Location }

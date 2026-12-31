#Requires -Version 5.1
<#
.SYNOPSIS
  Phase 2 read-only Cursor/Grok blob investigation.

.DESCRIPTION
  Waits for Cursor and the Grok agent-host daemon to exit naturally, then
  inspects databases read-only. Never kills processes or modifies app data.
#>
[CmdletBinding()]
param(
    [int]$TimeoutMinutes = 60,
    [int]$PollSeconds = 5
)

$ErrorActionPreference = 'Stop'
$RepoRoot = 'D:\GitHubRepos\little-boat-game'
$OutDir = Join-Path $RepoRoot 'docs\storage-investigation'
$Stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
$LogPath = Join-Path $OutDir "phase2_$Stamp.log"
$JsonPath = Join-Path $OutDir "phase2_$Stamp.json"
$ReportPath = Join-Path $OutDir 'CURSOR_AND_GROK_BLOB_INVESTIGATION.md'
$InspectPy = Join-Path $RepoRoot 'tools\inspect_cursor_grok_phase2.py'
$ReportPy = Join-Path $RepoRoot 'tools\write_cursor_grok_phase2_report.py'
$UserProfile = $env:USERPROFILE
$CursorState = Join-Path $UserProfile 'AppData\Roaming\Cursor\User\globalStorage\state.vscdb'
$GrokSessions = Join-Path $UserProfile '.grok\agent-host-daemon\sessions'

New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

function Write-Log {
    param([string]$Message, [string]$Level = 'INFO')
    $line = '{0} [{1}] {2}' -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $Level, $Message
    Add-Content -LiteralPath $LogPath -Value $line -Encoding UTF8
    Write-Host $line
}

function Get-CursorProcesses {
    @(Get-Process -Name 'Cursor' -ErrorAction SilentlyContinue)
}

function Get-GrokDaemonProcesses {
    $procs = @()
    Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | ForEach-Object {
        $cmd = $_.CommandLine
        if (-not $cmd) { return }
        if ($cmd -match 'cursor-agent-host|agent-host-daemon|\\agent-host\\dist\\agent-ho') {
            $procs += [pscustomobject]@{ ProcessId = $_.ProcessId; Name = $_.Name; CommandLine = $cmd }
        }
    }
    return $procs
}

function Test-FileUnlocked {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) {
        return [pscustomobject]@{ Path = $Path; Unlocked = $true; Detail = 'missing' }
    }
    # WAL/SHM sidecars are checked only when present. Missing sidecars are not a lock failure.
    try {
        $fs = [System.IO.File]::Open($Path, 'Open', 'Read', 'None')
        $fs.Close()
        return [pscustomobject]@{ Path = $Path; Unlocked = $true; Detail = 'unlocked' }
    } catch {
        return [pscustomobject]@{ Path = $Path; Unlocked = $false; Detail = $_.Exception.Message }
    }
}

function Get-DbFilesToCheck {
    $files = New-Object System.Collections.Generic.List[string]
    $files.Add($CursorState)
    $files.Add("$CursorState-wal")
    $files.Add("$CursorState-shm")
    if (Test-Path -LiteralPath $GrokSessions) {
        Get-ChildItem -LiteralPath $GrokSessions -Directory -ErrorAction SilentlyContinue | ForEach-Object {
            $db = Join-Path $_.FullName 'session.sqlite'
            if (Test-Path -LiteralPath $db) {
                $files.Add($db)
                $files.Add("$db-wal")
                $files.Add("$db-shm")
            }
        }
    }
    return $files
}

Write-Log "Phase 2 inspection started. Log=$LogPath"
Write-Log "Close Cursor with File > Exit when ready. This script will not terminate processes."

$deadline = (Get-Date).AddMinutes($TimeoutMinutes)
while ($true) {
    $cursorProcs = Get-CursorProcesses
    $grokProcs = @(Get-GrokDaemonProcesses)
    if ($cursorProcs.Count -eq 0 -and $grokProcs.Count -eq 0) {
        Write-Log 'Cursor.exe and Grok agent-host daemon are no longer running.'
        break
    }
    if ((Get-Date) -gt $deadline) {
        Write-Log "Timeout after $TimeoutMinutes minutes. Stopping without inspection." 'ERROR'
        $stop = @"
# Cursor and Grok blob storage investigation — Phase 2

Investigation stopped: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')

The read-only Phase 2 inspection did not run because Cursor and/or the Grok agent-host daemon were still active after $TimeoutMinutes minutes.

No processes were terminated. No database files were modified.

Relaunch:

``````powershell
powershell -NoExit -ExecutionPolicy Bypass -File "D:\GitHubRepos\little-boat-game\tools\Inspect-Cursor-Grok-Phase2.ps1"
``````
"@
        Set-Content -LiteralPath $ReportPath -Value $stop -Encoding UTF8
        exit 2
    }
    $cursorIds = if ($cursorProcs.Count) { ($cursorProcs | ForEach-Object { $_.Id }) -join ',' } else { 'none' }
    $grokIds = if ($grokProcs.Count) { ($grokProcs | ForEach-Object { $_.ProcessId }) -join ',' } else { 'none' }
    Write-Log "Waiting... Cursor PIDs=[$cursorIds] Grok daemon PIDs=[$grokIds]"
    Start-Sleep -Seconds $PollSeconds
}

Start-Sleep -Seconds 3
$locked = @()
foreach ($db in Get-DbFilesToCheck) {
    $result = Test-FileUnlocked -Path $db
    Write-Log ("Lock check {0}: {1}" -f $db, $(if ($result.Unlocked) { 'unlocked' } else { 'LOCKED' }))
    if (-not $result.Unlocked) { $locked += $result }
}
if ($locked.Count -gt 0) {
    Write-Log 'Database files are still locked. Stopping without inspection.' 'ERROR'
    exit 3
}

Write-Log 'Starting Phase 2 read-only inspection. Hashing multi-GB blob stores can take a long time.'
& python -B $InspectPy $JsonPath
if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $JsonPath)) {
    Write-Log "Phase 2 inspection failed with exit code $LASTEXITCODE" 'ERROR'
    exit 4
}

& python -B $ReportPy $JsonPath $ReportPath $LogPath
if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $ReportPath)) {
    Write-Log "Report generation failed with exit code $LASTEXITCODE" 'ERROR'
    exit 5
}

Write-Log "Report written: $ReportPath"
Write-Log 'Phase 2 inspection complete. You can reopen Cursor and review the report.'
exit 0

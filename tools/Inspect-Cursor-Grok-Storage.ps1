#Requires -Version 5.1
<#
.SYNOPSIS
  Read-only Cursor and Grok storage inspection.

.DESCRIPTION
  Waits for Cursor and the Grok agent-host daemon to exit naturally, then
  inspects SQLite databases in read-only mode. Never kills processes and never
  modifies application databases, WAL files, or SHM files.
#>
[CmdletBinding()]
param(
    [int]$TimeoutMinutes = 30,
    [int]$PollSeconds = 5
)

$ErrorActionPreference = 'Stop'
$RepoRoot = 'D:\GitHubRepos\little-boat-game'
$OutDir = Join-Path $RepoRoot 'docs\storage-investigation'
$Stamp = Get-Date -Format 'yyyyMMdd_HHmmss'
$LogPath = Join-Path $OutDir "inspect_$Stamp.log"
$JsonPath = Join-Path $OutDir "inspect_$Stamp.json"
$ReportPath = Join-Path $RepoRoot 'docs\CURSOR_AND_GROK_STORAGE_INVESTIGATION.md'
$PythonScript = Join-Path $RepoRoot 'tools\inspect_cursor_grok_storage.py'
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
            $procs += [pscustomobject]@{
                ProcessId = $_.ProcessId
                Name = $_.Name
                CommandLine = $cmd
            }
        }
    }
    return $procs
}

function Test-FileUnlocked {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) {
        return [pscustomobject]@{ Path = $Path; Exists = $false; Unlocked = $true; Detail = 'missing' }
    }
    try {
        $fs = [System.IO.File]::Open($Path, 'Open', 'Read', 'None')
        $fs.Close()
        return [pscustomobject]@{ Path = $Path; Exists = $true; Unlocked = $true; Detail = 'exclusive read open succeeded' }
    } catch {
        return [pscustomobject]@{ Path = $Path; Exists = $true; Unlocked = $false; Detail = $_.Exception.Message }
    }
}

function Format-GB([long]$Bytes) {
    return ('{0:N3} GB' -f ($Bytes / 1GB))
}

function Get-DbFilesToCheck {
    $files = New-Object System.Collections.Generic.List[string]
    $files.Add($CursorState)
    $search = Join-Path $UserProfile 'AppData\Roaming\Cursor\User\globalStorage\conversation-search.db'
    if (Test-Path -LiteralPath $search) { $files.Add($search) }
    $daemonDb = Join-Path $UserProfile '.grok\agent-host-daemon\data.sqlite'
    if (Test-Path -LiteralPath $daemonDb) { $files.Add($daemonDb) }
    if (Test-Path -LiteralPath $GrokSessions) {
        Get-ChildItem -LiteralPath $GrokSessions -Directory -ErrorAction SilentlyContinue | ForEach-Object {
            $db = Join-Path $_.FullName 'session.sqlite'
            if (Test-Path -LiteralPath $db) { $files.Add($db) }
        }
    }
    return $files
}

function Write-StopReport {
    param([string]$Reason, [object[]]$CursorLeft, [object[]]$GrokLeft, [object[]]$LockResults)
    $sb = New-Object System.Text.StringBuilder
    [void]$sb.AppendLine('# Cursor and Grok storage investigation')
    [void]$sb.AppendLine('')
    [void]$sb.AppendLine(('Investigation stopped: {0}' -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')))
    [void]$sb.AppendLine('')
    [void]$sb.AppendLine('## Status')
    [void]$sb.AppendLine('')
    [void]$sb.AppendLine('The read-only database inspection did **not** run.')
    [void]$sb.AppendLine('')
    [void]$sb.AppendLine($Reason)
    [void]$sb.AppendLine('')
    [void]$sb.AppendLine('No processes were terminated. No database, WAL, or SHM file was modified.')
    [void]$sb.AppendLine('')
    [void]$sb.AppendLine('## Process shutdown results')
    [void]$sb.AppendLine('')
    if ($CursorLeft -and $CursorLeft.Count -gt 0) {
        [void]$sb.AppendLine('Cursor processes still active:')
        [void]$sb.AppendLine('')
        foreach ($p in $CursorLeft) {
            [void]$sb.AppendLine(('- PID {0}  {1}' -f $p.Id, $p.ProcessName))
        }
        [void]$sb.AppendLine('')
    } else {
        [void]$sb.AppendLine('No Cursor.exe processes were detected at stop time.')
        [void]$sb.AppendLine('')
    }
    if ($GrokLeft -and $GrokLeft.Count -gt 0) {
        [void]$sb.AppendLine('Grok agent-host processes still active:')
        [void]$sb.AppendLine('')
        foreach ($p in $GrokLeft) {
            [void]$sb.AppendLine(('- PID {0}  {1}' -f $p.ProcessId, $p.Name))
        }
        [void]$sb.AppendLine('')
    } else {
        [void]$sb.AppendLine('No Grok agent-host daemon process was detected at stop time.')
        [void]$sb.AppendLine('')
    }
    if ($LockResults) {
        [void]$sb.AppendLine('## Lock check')
        [void]$sb.AppendLine('')
        foreach ($r in $LockResults) {
            $state = if ($r.Unlocked) { 'unlocked' } else { 'LOCKED' }
            [void]$sb.AppendLine(('- `{0}` — {1}' -f $r.Path, $state))
        }
        [void]$sb.AppendLine('')
    }
    [void]$sb.AppendLine('## Next step')
    [void]$sb.AppendLine('')
    [void]$sb.AppendLine('Close Cursor with File → Exit, confirm the Grok agent-host daemon has also exited, then relaunch:')
    [void]$sb.AppendLine('')
    [void]$sb.AppendLine('```powershell')
    [void]$sb.AppendLine('powershell -NoExit -ExecutionPolicy Bypass -File "D:\GitHubRepos\little-boat-game\tools\Inspect-Cursor-Grok-Storage.ps1"')
    [void]$sb.AppendLine('```')
    [void]$sb.AppendLine('')
    [void]$sb.AppendLine(('Log: `{0}`' -f $LogPath))
    Set-Content -LiteralPath $ReportPath -Value $sb.ToString() -Encoding UTF8
}

function Convert-InspectJsonToReport {
    param($Data, [string]$ShutdownSummary)
    $sb = New-Object System.Text.StringBuilder
    [void]$sb.AppendLine('# Cursor and Grok storage investigation')
    [void]$sb.AppendLine('')
    [void]$sb.AppendLine(('Date: {0}' -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')))
    [void]$sb.AppendLine('Mode: read-only SQLite inspection after Cursor and Grok exited.')
    [void]$sb.AppendLine('No database, WAL, or SHM file was modified. No process was terminated by the script.')
    [void]$sb.AppendLine('')
    [void]$sb.AppendLine('## Executive summary')
    [void]$sb.AppendLine('')

    $state = $Data.cursor.state_vscdb
    $stateGb = $state.sidecars.db.gb
    $walGb = $state.sidecars.wal.gb
    $freeGb = $state.pragmas.freelist_gb
    $grokSessions = @($Data.grok.sessions)
    $grokTotal = $Data.grok.sessions_root.gb
    $largest = $null
    if ($grokSessions.Count -gt 0) { $largest = $grokSessions[0] }

    [void]$sb.AppendLine(('Cursor `state.vscdb` is **{0} GB** on disk' -f $stateGb))
    if ($walGb) { [void]$sb.AppendLine(('plus a WAL of **{0} GB**.' -f $walGb)) } else { [void]$sb.AppendLine('.') }
    [void]$sb.AppendLine(('SQLite freelist unused space is **{0} GB**.' -f $freeGb))
    [void]$sb.AppendLine(('Grok session databases occupy **{0} GB** across **{1}** sessions.' -f $grokTotal, $Data.grok.session_count))
    if ($largest) {
        [void]$sb.AppendLine(('The largest Grok session is `{0}` at **{1} GB**.' -f $largest.session_id, $largest.folder.gb))
    }
    [void]$sb.AppendLine('')
    [void]$sb.AppendLine('Record values, prompts, and conversation text were not printed or stored in this report.')
    [void]$sb.AppendLine('')
    [void]$sb.AppendLine('## Process shutdown results')
    [void]$sb.AppendLine('')
    [void]$sb.AppendLine($ShutdownSummary)
    [void]$sb.AppendLine('')
    [void]$sb.AppendLine(('Inspector log: `{0}`' -f $LogPath))
    [void]$sb.AppendLine(('Raw metrics JSON: `{0}`' -f $JsonPath))
    [void]$sb.AppendLine('')

    [void]$sb.AppendLine('## Cursor findings')
    [void]$sb.AppendLine('')
    if ($state.error) {
        [void]$sb.AppendLine(('Inspection error: {0}' -f $state.error))
        [void]$sb.AppendLine('')
    } else {
        $p = $state.pragmas
        [void]$sb.AppendLine('### `state.vscdb` structure')
        [void]$sb.AppendLine('')
        [void]$sb.AppendLine('| Metric | Value |')
        [void]$sb.AppendLine('|---|---:|')
        [void]$sb.AppendLine(('| File size | {0} GB |' -f $state.sidecars.db.gb))
        [void]$sb.AppendLine(('| WAL size | {0} GB |' -f $(if ($state.sidecars.wal.exists) { $state.sidecars.wal.gb } else { 0 })))
        [void]$sb.AppendLine(('| Page size | {0} |' -f $p.page_size))
        [void]$sb.AppendLine(('| Page count | {0} |' -f $p.page_count))
        [void]$sb.AppendLine(('| Allocated size | {0} GB |' -f $p.allocated_gb))
        [void]$sb.AppendLine(('| Freelist pages | {0} |' -f $p.freelist_count))
        [void]$sb.AppendLine(('| Freelist size | {0} GB |' -f $p.freelist_gb))
        [void]$sb.AppendLine(('| Freelist percent | {0}% |' -f $p.freelist_pct))
        [void]$sb.AppendLine(('| Journal mode | {0} |' -f $p.journal_mode))
        [void]$sb.AppendLine('')

        [void]$sb.AppendLine('### Tables and indexes')
        [void]$sb.AppendLine('')
        if ($state.dbstat.available) {
            [void]$sb.AppendLine('| Object | Size | Pages |')
            [void]$sb.AppendLine('|---|---:|---:|')
            foreach ($obj in @($state.dbstat.objects)) {
                [void]$sb.AppendLine(('| `{0}` | {1} GB | {2} |' -f $obj.name, $obj.gb, $obj.pages))
            }
            [void]$sb.AppendLine('')
        } else {
            [void]$sb.AppendLine(('`dbstat` was unavailable: {0}' -f $state.dbstat.error))
            [void]$sb.AppendLine('')
        }

        foreach ($table in @($state.tables)) {
            [void]$sb.AppendLine(('### Table `{0}`' -f $table.table))
            [void]$sb.AppendLine('')
            [void]$sb.AppendLine(('Rows: **{0}**. Payload bytes: **{1} GB**.' -f $table.rows, $table.payload_gb))
            [void]$sb.AppendLine('')
            if ($table.categories) {
                [void]$sb.AppendLine('| Category | Rows | Size | Largest record |')
                [void]$sb.AppendLine('|---|---:|---:|---:|')
                foreach ($cat in @($table.categories | Select-Object -First 20)) {
                    [void]$sb.AppendLine(('| `{0}` | {1} | {2} GB | {3} MB |' -f $cat.category, $cat.rows, $cat.gb, $cat.max_mb))
                }
                [void]$sb.AppendLine('')
            }
            if ($table.largest_records) {
                [void]$sb.AppendLine('Largest records by stored byte length (keys only, no values):')
                [void]$sb.AppendLine('')
                [void]$sb.AppendLine('| Size | Category | Key |')
                [void]$sb.AppendLine('|---:|---|---|')
                foreach ($rec in @($table.largest_records | Select-Object -First 15)) {
                    $key = $rec.key_redacted
                    $cat = $rec.category
                    [void]$sb.AppendLine(('| {0} MB | `{1}` | `{2}` |' -f $rec.mb, $cat, $key))
                }
                [void]$sb.AppendLine('')
                if ($null -ne $table.top10_share_pct) {
                    [void]$sb.AppendLine(('The 10 largest records account for **{0}%** of this table payload.' -f $table.top10_share_pct))
                    [void]$sb.AppendLine('')
                }
            }
        }
    }

    [void]$sb.AppendLine('### Associated Cursor storage')
    [void]$sb.AppendLine('')
    $assoc = $Data.cursor.associated
    [void]$sb.AppendLine('| Location | Size |')
    [void]$sb.AppendLine('|---|---:|')
    [void]$sb.AppendLine(('| Roaming Cursor folder | {0} GB |' -f $assoc.roaming_cursor.gb))
    [void]$sb.AppendLine(('| globalStorage | {0} GB |' -f $assoc.globalStorage.gb))
    [void]$sb.AppendLine(('| workspaceStorage | {0} GB |' -f $assoc.workspaceStorage.gb))
    [void]$sb.AppendLine(('| History | {0} GB |' -f $assoc.history.gb))
    [void]$sb.AppendLine(('| CachedData | {0} GB |' -f $assoc.cachedData.gb))
    [void]$sb.AppendLine('')

    [void]$sb.AppendLine('## Grok findings')
    [void]$sb.AppendLine('')
    [void]$sb.AppendLine(('Sessions inspected: **{0}**. Combined session folder size: **{1} GB**.' -f $Data.grok.session_count, $Data.grok.sessions_root.gb))
    [void]$sb.AppendLine('')
    [void]$sb.AppendLine('| Session | Folder size | DB size | Pages | Freelist | Tables |')
    [void]$sb.AppendLine('|---|---:|---:|---:|---:|---|')
    foreach ($session in $grokSessions) {
        $insp = $session.inspect
        $tableNames = ''
        if ($insp.tables) { $tableNames = (@($insp.tables | ForEach-Object { $_.table }) -join ', ') }
        $pages = ''
        $free = ''
        $dbgb = $session.folder.gb
        if ($insp.pragmas) {
            $pages = $insp.pragmas.page_count
            $free = $insp.pragmas.freelist_count
        }
        if ($insp.sidecars -and $insp.sidecars.db) { $dbgb = $insp.sidecars.db.gb }
        [void]$sb.AppendLine(('| `{0}` | {1} GB | {2} GB | {3} | {4} | {5} |' -f $session.session_id, $session.folder.gb, $dbgb, $pages, $free, $tableNames))
    }
    [void]$sb.AppendLine('')

    foreach ($session in $grokSessions) {
        $insp = $session.inspect
        [void]$sb.AppendLine(('### Session `{0}`' -f $session.session_id))
        [void]$sb.AppendLine('')
        if ($insp.error) {
            [void]$sb.AppendLine(('Inspection error: {0}' -f $insp.error))
            [void]$sb.AppendLine('')
            continue
        }
        $p = $insp.pragmas
        [void]$sb.AppendLine(('Page size {0}, page count {1}, allocated {2} GB, freelist {3} pages ({4} GB). WAL {5} GB.' -f $p.page_size, $p.page_count, $p.allocated_gb, $p.freelist_count, $p.freelist_gb, $(if ($insp.sidecars.wal.exists) { $insp.sidecars.wal.gb } else { 0 })))
        [void]$sb.AppendLine('')
        if ($insp.dbstat.available) {
            [void]$sb.AppendLine('| Object | Size | Pages |')
            [void]$sb.AppendLine('|---|---:|---:|')
            foreach ($obj in @($insp.dbstat.objects | Select-Object -First 20)) {
                [void]$sb.AppendLine(('| `{0}` | {1} GB | {2} |' -f $obj.name, $obj.gb, $obj.pages))
            }
            [void]$sb.AppendLine('')
        }
        foreach ($table in @($insp.tables)) {
            [void]$sb.AppendLine(('Table `{0}`: {1} rows, payload {2} GB.' -f $table.table, $table.rows, $table.payload_gb))
            if ($table.categories) {
                [void]$sb.AppendLine('')
                [void]$sb.AppendLine('| Category | Rows | Size | Largest record |')
                [void]$sb.AppendLine('|---|---:|---:|---:|')
                foreach ($cat in @($table.categories | Select-Object -First 12)) {
                    [void]$sb.AppendLine(('| `{0}` | {1} | {2} GB | {3} MB |' -f $cat.category, $cat.rows, $cat.gb, $cat.max_mb))
                }
            }
            if ($table.largest_records) {
                [void]$sb.AppendLine('')
                [void]$sb.AppendLine('Largest records (keys/ids only):')
                [void]$sb.AppendLine('')
                foreach ($rec in @($table.largest_records | Select-Object -First 8)) {
                    $label = $rec.key_redacted
                    if (-not $label) { $label = $rec.category }
                    [void]$sb.AppendLine(('- {0} MB — `{1}`' -f $rec.mb, $label))
                }
            }
            if ($null -ne $table.top10_share_pct) {
                [void]$sb.AppendLine('')
                [void]$sb.AppendLine(('Top 10 records share: {0}% of table payload.' -f $table.top10_share_pct))
            }
            [void]$sb.AppendLine('')
        }
    }

    [void]$sb.AppendLine('## Storage classification')
    [void]$sb.AppendLine('')
    [void]$sb.AppendLine('1. **Actual user data/history.** Cursor `cursorDiskKV` / composer tables and Grok `session.sqlite` files are treated as application history unless a table is clearly a cache.')
    [void]$sb.AppendLine('2. **Regenerable caches.** Cursor `CachedData` and similar editor caches are separate from `state.vscdb`.')
    [void]$sb.AppendLine('3. **Temporary or abandoned data.** Only identified if a table or sidecar is empty, leftover, or clearly non-history. None were deleted.')
    [void]$sb.AppendLine('4. **SQLite unused space.** Reported from `freelist_count`. VACUUM was not run.')
    [void]$sb.AppendLine('5. **Unconfirmed purpose.** Any table whose role cannot be established from schema alone is left unclassified.')
    [void]$sb.AppendLine('')
    [void]$sb.AppendLine('## Maintenance options (not performed)')
    [void]$sb.AppendLine('')
    [void]$sb.AppendLine('| Action | Potential reclaim | History risk | Officially supported? | Backup required? | Reversible? |')
    [void]$sb.AppendLine('|---|---|---|---|---|---|')
    [void]$sb.AppendLine('| Leave databases unchanged | 0 | None | Yes | No | n/a |')
    [void]$sb.AppendLine('| Cursor: delete individual chats in the UI | Unknown until chats are chosen | Yes, selected chats | Yes, Delete chat | Recommended | No, unless exported first |')
    [void]$sb.AppendLine('| Cursor: VACUUM `state.vscdb` | About the freelist size only | Low if app is closed, but rewrites the DB | Not a normal user workflow | Yes | Only from backup |')
    [void]$sb.AppendLine('| Grok: use in-app session archive/delete if present | Unknown | Yes | Only if the product UI provides it | Recommended | No, unless exported |')
    [void]$sb.AppendLine('| Manual deletion of `.vscdb` / `session.sqlite` / WAL / SHM | Large | Severe | No | Yes | Only from backup |')
    [void]$sb.AppendLine('')
    [void]$sb.AppendLine('Do not manually delete database files or rows.')
    [void]$sb.AppendLine('')
    [void]$sb.AppendLine('## Limitations')
    [void]$sb.AppendLine('')
    [void]$sb.AppendLine('- Inspection used SQLite `mode=ro` and `PRAGMA query_only=ON`.')
    [void]$sb.AppendLine('- WAL files were left untouched and were included in size accounting.')
    [void]$sb.AppendLine('- Record values were never selected for display.')
    [void]$sb.AppendLine('- Category names are derived from key prefixes or table/column names only.')
    [void]$sb.AppendLine('- Grok retention/export/archive controls were not exercised.')
    [void]$sb.AppendLine('')
    [void]$sb.AppendLine('## Recommended next steps')
    [void]$sb.AppendLine('')
    [void]$sb.AppendLine('1. Review this report before any archive or deletion.')
    [void]$sb.AppendLine('2. If history reduction is desired, use each application''s own chat/session controls.')
    [void]$sb.AppendLine('3. Export anything that must be kept before deleting chats.')
    [void]$sb.AppendLine('4. Do not VACUUM or replace database files unless a later, separately approved maintenance plan says so.')
    [void]$sb.AppendLine('')
    Set-Content -LiteralPath $ReportPath -Value $sb.ToString() -Encoding UTF8
}

Write-Log "Inspection script started. Log=$LogPath"
Write-Log "This window is independent of Cursor. Close Cursor with File > Exit when ready."
Write-Log "The script will not terminate any process."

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
        if ($cursorProcs.Count -gt 0) {
            Write-Log ("Cursor still active: " + (($cursorProcs | ForEach-Object { $_.Id }) -join ', ')) 'ERROR'
        }
        if ($grokProcs.Count -gt 0) {
            Write-Log ("Grok daemon still active: " + (($grokProcs | ForEach-Object { '{0}:{1}' -f $_.ProcessId, $_.Name }) -join ', ')) 'ERROR'
        }
        Write-StopReport -Reason "Timed out after $TimeoutMinutes minutes while waiting for applications to exit." -CursorLeft $cursorProcs -GrokLeft $grokProcs -LockResults @()
        exit 2
    }
    $cursorIds = if ($cursorProcs.Count) { ($cursorProcs | ForEach-Object { $_.Id }) -join ',' } else { 'none' }
    $grokIds = if ($grokProcs.Count) { ($grokProcs | ForEach-Object { $_.ProcessId }) -join ',' } else { 'none' }
    Write-Log "Waiting... Cursor PIDs=[$cursorIds] Grok daemon PIDs=[$grokIds]"
    Start-Sleep -Seconds $PollSeconds
}

Start-Sleep -Seconds 3
$lockResults = @()
$locked = @()
foreach ($db in Get-DbFilesToCheck) {
    $result = Test-FileUnlocked -Path $db
    $lockResults += $result
    if (-not $result.Unlocked) { $locked += $result }
    Write-Log ("Lock check {0}: {1}" -f $db, $(if ($result.Unlocked) { 'unlocked' } else { 'LOCKED' }))
}
if ($locked.Count -gt 0) {
    Write-Log 'One or more database files are still locked. Stopping without inspection.' 'ERROR'
    Write-StopReport -Reason 'Applications appeared to exit, but one or more database files were still locked.' -CursorLeft (Get-CursorProcesses) -GrokLeft @(Get-GrokDaemonProcesses) -LockResults $lockResults
    exit 3
}

if (-not (Test-Path -LiteralPath $PythonScript)) {
    Write-Log "Missing Python inspector: $PythonScript" 'ERROR'
    Write-StopReport -Reason "Python inspector was missing: $PythonScript" -CursorLeft @() -GrokLeft @() -LockResults $lockResults
    exit 4
}

Write-Log 'Starting read-only SQLite inspection. This can take a long time on multi-GB databases.'
$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) {
    Write-Log 'python was not found on PATH.' 'ERROR'
    Write-StopReport -Reason 'python was not found on PATH.' -CursorLeft @() -GrokLeft @() -LockResults $lockResults
    exit 5
}

& python -B $PythonScript $JsonPath
if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $JsonPath)) {
    Write-Log "Python inspection failed with exit code $LASTEXITCODE" 'ERROR'
    Write-StopReport -Reason "Python inspection failed with exit code $LASTEXITCODE" -CursorLeft @() -GrokLeft @() -LockResults $lockResults
    exit 6
}

Write-Log "Inspection JSON written: $JsonPath"
$data = Get-Content -LiteralPath $JsonPath -Raw -Encoding UTF8 | ConvertFrom-Json
$shutdown = @(
    'Cursor.exe exited naturally before inspection.',
    'The Grok agent-host daemon, identified by command-line arguments, exited naturally before inspection.',
    'All checked database files opened exclusively for a read-only lock test.',
    'The script did not terminate any process and did not modify application data.'
) -join ' '
Convert-InspectJsonToReport -Data $data -ShutdownSummary $shutdown
Write-Log "Report written: $ReportPath"
Write-Log 'Inspection complete. You can reopen Cursor and review the report.'
exit 0

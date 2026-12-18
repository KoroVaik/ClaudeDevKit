# Keeps the Watcher (watch-servers.ps1) running, from outside it. Run every 5 minutes by the scheduled task
# "pc-kit watcher guard" that start-servers.ps1 registers (docs/features/start-leads-at-logon-and-heal-them.md: on 2026-12-11 the Watcher
# died with no log line and nothing brought it back until logon).
# - No powershell.exe whose command line names watch-servers.ps1 (a -Once or -Rounds test run does not count): one is
#   started detached and hidden (proc-lib.ps1 Start-Detached, so it is in no job of the task) and servers.log gets
#   WATCH-REVIVED (pid N; last state write <time of the newest file in the pc-kit state folder, or unknown>).
# - A watcher runs but the newest state file is older than -StaleMin minutes (10): WARN watcher pid N silent since
#   <time>, once per stale period (the pid and time are kept in <StateDir>\guard-state.json); nothing is stopped.
# - A named mutex makes it single-instance: a second run while one works does nothing.
# servers.log is <StateDir>\logs\servers.log, the line format is watch-servers.ps1 Write-Log's (`<local time> <text>`).
# -StateDir: the pc-kit state folder (default ~\.claude\pc-kit, state-lib.ps1). -WatcherScript: the script to start
# (default watch-servers.ps1 next to this one). -DryRun: no start, no log, no state write; prints the decision as one
# line: `start`, `ok <pid>`, `stale <pid> <time>` or `stale-logged <pid> <time>`. -ProcessFile: a JSON list of
# {ProcessId, Name, CommandLine} used instead of the real process list (for tests).
param([string]$StateDir, [string]$WatcherScript, [int]$StaleMin = 10, [switch]$DryRun, [string]$ProcessFile)

. (Join-Path $PSScriptRoot 'state-lib.ps1')  # Get-PcKitStateDir
. (Join-Path $PSScriptRoot 'proc-lib.ps1')   # Start-Detached, Get-WatcherCommandLine
if (-not $StateDir) { $StateDir = Get-PcKitStateDir }
if (-not $WatcherScript) { $WatcherScript = Join-Path $PSScriptRoot 'watch-servers.ps1' }
$log = Join-Path (Join-Path $StateDir 'logs') 'servers.log'
$guardFile = Join-Path $StateDir 'guard-state.json'

function Write-Log($msg) {
    New-Item -ItemType Directory -Force (Split-Path $log) | Out-Null
    Add-Content -LiteralPath $log -Encoding UTF8 -Value ('{0} {1}' -f (Get-Date -Format s), $msg)
}

# The newest LastWriteTime of the files directly in the state folder (the watcher's json state), or $null.
function Get-LastStateWrite {
    $f = Get-ChildItem -LiteralPath $StateDir -File -ErrorAction SilentlyContinue | Where-Object { $_.Name -ne 'guard-state.json' } |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if ($f) { return $f.LastWriteTime }
    return $null
}

function Get-WatcherPids {
    $list = if ($ProcessFile) { @(Get-Content -Raw -LiteralPath $ProcessFile | ConvertFrom-Json) }
        else { @(Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" -ErrorAction SilentlyContinue) }
    # The script must be the -File target: this run's own -WatcherScript argument names it too (live test, 2026-12-11).
    return @($list | Where-Object { $_.Name -eq 'powershell.exe' -and [int]$_.ProcessId -ne $PID -and
        [string]$_.CommandLine -match '-File\s+"?[^"]*watch-servers\.ps1' -and
        [string]$_.CommandLine -notmatch '\s-(Once|Rounds)\b' } | ForEach-Object { [int]$_.ProcessId })
}

$mutex = New-Object System.Threading.Mutex($false, 'Local\pc-kit-ensure-watcher')
$owned = $false
try { $owned = $mutex.WaitOne(0) } catch [System.Threading.AbandonedMutexException] { $owned = $true }
if (-not $owned) { $mutex.Dispose(); exit 0 }
try {
    $last = Get-LastStateWrite
    $lastText = if ($last) { $last.ToString('s') } else { 'unknown' }
    $pids = @(Get-WatcherPids)
    if (-not $pids.Count) {
        if ($DryRun) { Write-Output 'start'; exit 0 }
        try {
            $id = Start-Detached (Get-WatcherCommandLine $WatcherScript) (Split-Path $WatcherScript)
            Write-Log "WATCH-REVIVED (pid $id; last state write $lastText)"
        } catch { Write-Log "WARN watcher guard cannot start the watcher: $($_.Exception.Message)" }
        exit 0
    }
    $wpid = $pids[0]
    if (-not $last -or $last -ge (Get-Date).AddMinutes(-$StaleMin)) { if ($DryRun) { Write-Output "ok $wpid" }; exit 0 }
    $seen = $null
    try { $seen = Get-Content -Raw -LiteralPath $guardFile -ErrorAction Stop | ConvertFrom-Json } catch { }
    if ($seen -and [int]$seen.pid -eq $wpid -and [string]$seen.since -ceq $lastText) {
        if ($DryRun) { Write-Output "stale-logged $wpid $lastText" }; exit 0
    }
    if ($DryRun) { Write-Output "stale $wpid $lastText"; exit 0 }
    Write-Log "WARN watcher pid $wpid silent since $lastText"
    try { (@{ pid = $wpid; since = $lastText } | ConvertTo-Json -Compress) | Set-Content -LiteralPath $guardFile -Encoding ASCII } catch { }
} finally { $mutex.ReleaseMutex(); $mutex.Dispose() }

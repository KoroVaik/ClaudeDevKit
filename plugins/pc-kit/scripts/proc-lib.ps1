# Process helpers shared by the pc-kit scripts (ASCII only; dot-sourced by send-lib.ps1, watch-servers.ps1,
# start-servers.ps1 and ensure-watcher.ps1).
# - Stop-ProcessTree: stops a process and its true descendants. A Windows parent pid is only a number: once the parent
#   exits, a later process may get the same pid, and every process that named the old one as parent would look like
#   the new one's child. On 2026-12-11 the Watcher died with no log line (docs/features/start-leads-at-logon-and-heal-them.md); the likely
#   cause: a bounded run that got the dead old watcher's pid timed out, and its tree stop took the watcher started by
#   that old one along. So a child counts only when it was created no earlier than its parent, and the caller itself
#   and its ancestors are never stopped.
# - Start-Detached: starts a command line through WMI (Win32_Process Create), hidden, with this process's environment.
#   Its parent is the WMI host, not the caller: it is in no job object of the caller (a Claude session's shell, a
#   scheduled task) and its parent pid never points at a process that may die and be reused.

# The ids to stop for $RootId, from a process list $All (objects with ProcessId, ParentProcessId, CreationDate,
# CommandLine), root first. A child is taken only when its CreationDate is not earlier than its parent's; a root that
# is not in the list is stopped alone. $Keep: ids never taken (with their subtrees). A long-lived process a run may
# start and must keep is skipped with its subtree: a Remote Control server, Claude's background service
# (`claude daemon run`) and a background session's host.
function Select-ProcessTreeIds($All, [int]$RootId, [int[]]$Keep = @()) {
    $byId = @{}
    foreach ($p in @($All)) { $byId[[int]$p.ProcessId] = $p }
    if ($Keep -contains $RootId) { return @() }
    if (-not $byId.ContainsKey($RootId)) { return @($RootId) }
    $kids = @{}
    foreach ($p in @($All)) {
        $par = [int]$p.ParentProcessId
        if ($par -eq [int]$p.ProcessId) { continue }
        if (-not $kids.ContainsKey($par)) { $kids[$par] = New-Object System.Collections.ArrayList }
        [void]$kids[$par].Add($p)
    }
    $seen = @{}; $out = New-Object System.Collections.ArrayList; $queue = @($RootId)
    while ($queue.Count) {
        $next = @()
        foreach ($id in $queue) {
            if ($seen[$id]) { continue }
            $seen[$id] = $true; [void]$out.Add($id)
            if (-not $kids.ContainsKey($id)) { continue }
            $parentMade = $byId[$id].CreationDate
            foreach ($c in $kids[$id]) {
                $cid = [int]$c.ProcessId
                if ($Keep -contains $cid) { continue }
                if ($null -eq $parentMade -or $null -eq $c.CreationDate -or $c.CreationDate -lt $parentMade) { continue }
                if ([string]$c.CommandLine -match '\sremote-control\s|\sdaemon\s+run\b|--bg-pty-host') { continue }
                $next += $cid
            }
        }
        $queue = $next
    }
    return @($out)
}

# This process and its ancestors (by the same creation-time rule), from $All.
function Get-SelfAndAncestorIds($All, [int]$Self = $PID) {
    $byId = @{}
    foreach ($p in @($All)) { $byId[[int]$p.ProcessId] = $p }
    $ids = @($Self); $cur = $byId[$Self]
    while ($cur) {
        $par = $byId[[int]$cur.ParentProcessId]
        if (-not $par -or $ids -contains [int]$par.ProcessId) { break }
        if ($null -ne $par.CreationDate -and $null -ne $cur.CreationDate -and $par.CreationDate -gt $cur.CreationDate) { break }
        $ids += [int]$par.ProcessId; $cur = $par
    }
    return $ids
}

# Stops process $RootId and its true descendants (Select-ProcessTreeIds), never this process or its ancestors.
function Stop-ProcessTree([int]$RootId) {
    $all = @(Get-CimInstance Win32_Process -ErrorAction SilentlyContinue)
    $keep = Get-SelfAndAncestorIds $all
    foreach ($id in (Select-ProcessTreeIds $all $RootId $keep)) { Stop-Process -Id $id -Force -ErrorAction SilentlyContinue }
}

# Starts $CommandLine detached (see the header), in $WorkDir when given. Returns its pid; throws when WMI did not start it.
function Start-Detached([string]$CommandLine, [string]$WorkDir = '') {
    $envList = @(Get-ChildItem Env: | ForEach-Object { "$($_.Name)=$($_.Value)" })
    $si = New-CimInstance -ClassName Win32_ProcessStartup -ClientOnly -Property @{ ShowWindow = [uint16]0; EnvironmentVariables = [string[]]$envList }
    $a = @{ CommandLine = $CommandLine; ProcessStartupInformation = $si }
    if ($WorkDir) { $a.CurrentDirectory = $WorkDir }
    $r = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments $a -ErrorAction Stop
    if ($r.ReturnValue -ne 0) { throw "Win32_Process Create returned $($r.ReturnValue)" }
    return [int]$r.ProcessId
}

# The command line that starts watch-servers.ps1 hidden: powershell.exe (or $Exe) and $ScriptArgs, each already quoted.
function Get-WatcherCommandLine([string]$Script, [string[]]$ScriptArgs = @(), [string]$Exe = 'powershell.exe') {
    $q = if ($Exe -match '[\s"]') { '"' + $Exe + '"' } else { $Exe }
    return (@($q, '-WindowStyle', 'Hidden', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$Script`"") + $ScriptArgs) -join ' '
}

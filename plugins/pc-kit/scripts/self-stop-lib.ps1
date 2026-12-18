# Guards stop-servers.ps1 against stopping the session that runs it (plugins/pc-kit/rules/hub.md, "Servers"). Dot-sourced.

# The caller's process chain: this process and its ancestors (up to 30), each with ProcessId and CommandLine.
function Get-CallerChain([int]$StartPid = $PID) {
    $chain = @()
    $p = Get-CimInstance Win32_Process -Filter "ProcessId=$StartPid"
    for ($i = 0; $p -and $i -lt 30; $i++) {
        $chain += [pscustomobject]@{ ProcessId = [int]$p.ProcessId; CommandLine = [string]$p.CommandLine }
        $p = Get-CimInstance Win32_Process -Filter "ProcessId=$($p.ParentProcessId)"
    }
    return $chain
}

# What in the caller's chain the stop would end: a background session (kind background, its pid in the chain) or a
# Remote Control server (`remote-control` subcommand in a command line). Returns one line per hit; empty when safe.
function Get-SelfStopHits($Chain, $Sessions) {
    $pids = @($Chain | ForEach-Object { [int]$_.ProcessId })
    $hits = @()
    foreach ($s in @($Sessions)) {
        if ($s -and $s.kind -eq 'background' -and $s.pid -and ($pids -contains [int]$s.pid)) {
            $hits += "background session $($s.name) (pid $($s.pid))"
        }
    }
    foreach ($c in @($Chain)) {
        if ($c.CommandLine -match '\sremote-control(\s|$)') { $hits += "Remote Control server (pid $($c.ProcessId))" }
    }
    return $hits
}

# Starts `stop-servers.ps1 -RestartRunner` outside the caller's process tree (through WMI, so its parent is the WMI
# host and `claude stop` of the caller does not end it). Returns the new pid, or 0.
function Start-DetachedRestart([string]$Script, [string]$LogFile) {
    $cmd = "powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$Script`" -RestartRunner -RestartLog `"$LogFile`""
    $r = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments @{ CommandLine = $cmd }
    if ($r.ReturnValue -eq 0) { return [int]$r.ProcessId } else { return 0 }
}

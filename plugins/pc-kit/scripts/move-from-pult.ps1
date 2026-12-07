# One-time change-over from the old plugin pult to pc-kit (docs/epics/run-all-projects-from-the-phone.md), in two runs:
#   1. Before the merge, from the branch's worktree: move-from-pult.ps1 -Prepare. It only writes the old hold file
#      ~\.claude\pult\hold, text "move-from-pult.ps1 -Prepare <time>", so the old watcher pauses (no HEAL, no handoff
#      move, no lead restart) while its files are replaced by the merge. The old watcher removes as stale only a hold
#      of the form "restart-leads.ps1 <time> pid <pid>" whose process is gone (Clear-StaleHold on main); any other text
#      stays until a full start-servers.ps1 run, so this hold never goes stale by itself.
#   2. Right after the merge, from the main checkout:
#   powershell.exe -NoProfile -ExecutionPolicy Bypass -File <repo>\plugins\pc-kit\scripts\move-from-pult.ps1 [-DryRun] [-Force]
# Steps of the full run, each logged to the console and to servers.log (MOVE-FROM-PULT lines); it stops at the first
# failure. First a busy check: a busy session with the home folder as its cwd (the old hub "Pult") stops the run before
# any change, unless -Force.
#   a. `claude plugin marketplace update korov-dev`, `claude plugin install pc-kit@korov-dev --scope user`, then checks
#      that `claude plugin list --json` shows pc-kit@korov-dev enabled; only then `claude plugin disable pult@korov-dev
#      --scope user` (skipped when pult is not enabled).
#   b. Stops the old watcher only: powershell.exe processes whose command line holds plugins\pult\scripts\watch-servers.ps1
#      (either slash). Never a lead or a server.
#   c. Moves ~\.claude\pult to ~\.claude\pc-kit (state-lib.ps1 Get-PcKitStateDir). When both exist, both are left.
#   d. Startup folder: removes the shortcut "Pult - project servers.lnk" and creates "pc-kit - project servers.lnk"
#      to this folder's start-servers.ps1.
#   e. Stops the old Remote Control server named exactly Pult gracefully, as stop-servers.ps1 does (its -TargetPid
#      helper types Ctrl-C; never a kill), and only that server: the hub is now "PC Service", which start-servers.ps1
#      matches by its exact name, so the old one would run next to it on the home folder.
#   f. Runs this folder's start-servers.ps1 (a full run): it starts the new watcher (none runs after step b), PC Service
#      and any entry that is down; a live lead is left as it is ("Already running"); it removes the hold file, which
#      moved with the folder in step c.
# -DryRun: prints what each step would do and changes nothing.
param([switch]$DryRun, [switch]$Prepare, [switch]$Force)
. (Join-Path $PSScriptRoot 'state-lib.ps1')  # Get-PcKitStateDir

$newDir = Join-Path $env:USERPROFILE '.claude\pc-kit'
$oldDir = Join-Path $env:USERPROFILE '.claude\pult'

# servers.log of the folder in use now (the new one once it exists), without moving anything.
function Get-LogFile {
    $dir = if ((Test-Path -LiteralPath $oldDir) -and -not (Test-Path -LiteralPath $newDir)) { $oldDir } else { $newDir }
    $logs = Join-Path $dir 'logs'
    if (-not (Test-Path -LiteralPath $logs)) { New-Item -ItemType Directory -Force $logs | Out-Null }
    return Join-Path $logs 'servers.log'
}

function Write-Step([string]$Msg) {
    $line = if ($DryRun) { "MOVE-FROM-PULT (dry run) $Msg" } else { "MOVE-FROM-PULT $Msg" }
    Write-Output $line
    if (-not $DryRun) { Add-Content -LiteralPath (Get-LogFile) -Encoding UTF8 -Value ('{0} {1}' -f (Get-Date -Format s), $line) }
}

function Stop-Move([string]$Msg) {
    Write-Step "FAILED: $Msg"
    exit 1
}

# Runs claude with these words; returns @{ Code; Out }. In a dry run only prints them.
function Invoke-Claude([string[]]$Words) {
    if ($DryRun) { Write-Step "would run: claude $($Words -join ' ')"; return @{ Code = 0; Out = '' } }
    $out = (& claude @Words 2>&1 | Out-String)
    return @{ Code = $LASTEXITCODE; Out = $out.Trim() }
}

function Get-PluginEntry([string]$Id) {
    $r = Invoke-Claude @('plugin', 'list', '--json')
    if ($DryRun) { return $null }
    if ($r.Code -ne 0) { Stop-Move "claude plugin list failed (exit $($r.Code)): $($r.Out)" }
    try { $list = $r.Out | ConvertFrom-Json } catch { Stop-Move "claude plugin list gave no json: $($r.Out)" }
    return @($list | Where-Object { $_.id -ceq $Id -and $_.scope -eq 'user' }) | Select-Object -First 1
}

# The old hub's Remote Control server: a claude.exe or node.exe `remote-control` process named exactly Pult.
function Get-OldHubServers {
    @(Get-CimInstance Win32_Process -Filter "Name='claude.exe' OR Name='node.exe'" |
        Where-Object { $_.CommandLine -match '\sremote-control\s' -and $_.CommandLine -match "--name ['""]?Pult['""]?(\s|$)" })
}

if ($Prepare) {
    $holdText = "move-from-pult.ps1 -Prepare $(Get-Date -Format s)"
    $holdFile = Join-Path $oldDir 'hold'
    if ($DryRun) { Write-Output "MOVE-FROM-PULT (dry run) would write $holdFile : $holdText"; exit 0 }
    if (-not (Test-Path -LiteralPath $oldDir)) { Write-Output "MOVE-FROM-PULT no old folder $oldDir; nothing to hold"; exit 0 }
    Set-Content -LiteralPath $holdFile -Encoding UTF8 -Value $holdText
    Add-Content -LiteralPath (Join-Path $oldDir 'logs\servers.log') -Encoding UTF8 -ErrorAction SilentlyContinue -Value ('{0} MOVE-FROM-PULT prepare: hold written' -f (Get-Date -Format s))
    Write-Output "MOVE-FROM-PULT prepare: hold written to $holdFile; merge now, then run this script without -Prepare"
    exit 0
}

# Busy check before any change: a busy session in the home folder is the old hub at work; stopping its server would cut it.
if (-not $Force) {
    $hubRoot = [IO.Path]::GetFullPath($env:USERPROFILE).TrimEnd('\') + '\'
    $ancestors = @()
    $p = Get-CimInstance Win32_Process -Filter "ProcessId=$PID"
    for ($i = 0; $p -and $i -lt 30; $i++) { $ancestors += $p.ProcessId; $p = Get-CimInstance Win32_Process -Filter "ProcessId=$($p.ParentProcessId)" }
    try { $sessions = @(claude agents --json | Out-String | ConvertFrom-Json) | ForEach-Object { $_ } }
    catch { Stop-Move "cannot list sessions for the busy check (use -Force): $_" }
    $busy = @($sessions | Where-Object { $_.status -eq 'busy' -and $_.cwd -and $ancestors -notcontains $_.pid -and
        ([IO.Path]::GetFullPath($_.cwd).TrimEnd('\') + '\') -eq $hubRoot })
    if ($busy) { Stop-Move "the old hub session is busy ($(@($busy | ForEach-Object { $_.name }) -join ', ')); nothing changed, run again when it is idle or with -Force" }
}

# a. Plugins.
Write-Step 'step a: install pc-kit, then disable pult'
$r = Invoke-Claude @('plugin', 'marketplace', 'update', 'korov-dev')
if ($r.Code -ne 0) { Stop-Move "marketplace update failed (exit $($r.Code)): $($r.Out)" }
$r = Invoke-Claude @('plugin', 'install', 'pc-kit@korov-dev', '--scope', 'user')
if ($r.Code -ne 0) { Stop-Move "install of pc-kit@korov-dev failed (exit $($r.Code)): $($r.Out)" }
if (-not $DryRun) {
    $kit = Get-PluginEntry 'pc-kit@korov-dev'
    if (-not $kit) { Stop-Move 'pc-kit@korov-dev is not in claude plugin list after the install; pult left enabled' }
    if ($kit.enabled -ne $true) { Stop-Move 'pc-kit@korov-dev is installed but not enabled; pult left enabled' }
    Write-Step "pc-kit@korov-dev $($kit.version) installed and enabled"
}
$old = Get-PluginEntry 'pult@korov-dev'
if ($DryRun -or ($old -and $old.enabled -eq $true)) {
    $r = Invoke-Claude @('plugin', 'disable', 'pult@korov-dev', '--scope', 'user')
    if ($r.Code -ne 0) { Stop-Move "disable of pult@korov-dev failed (exit $($r.Code)): $($r.Out)" }
    Write-Step 'pult@korov-dev disabled'
} else { Write-Step 'pult@korov-dev is not enabled at user scope: nothing to disable' }

# b. The old watcher.
Write-Step 'step b: stop the old watcher'
$oldWatchers = @(Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" |
    Where-Object { ([string]$_.CommandLine -replace '/', '\') -like '*plugins\pult\scripts\watch-servers.ps1*' })
if (-not $oldWatchers.Count) { Write-Step 'no old watcher runs' }
foreach ($p in $oldWatchers) {
    if ($DryRun) { Write-Step "would stop the old watcher, pid $($p.ProcessId)"; continue }
    try { Stop-Process -Id $p.ProcessId -Force -ErrorAction Stop } catch { Stop-Move "cannot stop the old watcher, pid $($p.ProcessId): $($_.Exception.Message)" }
    Write-Step "stopped the old watcher, pid $($p.ProcessId)"
}

# c. The state folder.
Write-Step 'step c: move the state folder'
$hasOld = Test-Path -LiteralPath $oldDir
$hasNew = Test-Path -LiteralPath $newDir
if ($hasOld -and $hasNew) { Write-Step "both $oldDir and $newDir exist: both left as they are, $newDir is used" }
elseif (-not $hasOld) { Write-Step "no old folder ${oldDir}: nothing to move" }
elseif ($DryRun) { Write-Step "would move $oldDir to $newDir" }
else {
    $dir = Get-PcKitStateDir
    if ($dir -cne $newDir) { Stop-Move "cannot move $oldDir to $newDir (a file in it may still be open)" }
    Write-Step "moved $oldDir to $newDir"
}

# d. The Startup shortcut.
Write-Step 'step d: replace the Startup shortcut'
$startup = [Environment]::GetFolderPath('Startup')
$oldLink = Join-Path $startup 'Pult - project servers.lnk'
$newLink = Join-Path $startup 'pc-kit - project servers.lnk'
$startScript = Join-Path $PSScriptRoot 'start-servers.ps1'
$linkArgs = "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$startScript`""
if ($DryRun) {
    if (Test-Path -LiteralPath $oldLink) { Write-Step "would remove $oldLink" }
    Write-Step "would create $newLink -> powershell.exe $linkArgs"
} else {
    try {
        $shell = New-Object -ComObject WScript.Shell -ErrorAction Stop
        $lnk = $shell.CreateShortcut($newLink)
        $lnk.TargetPath = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
        $lnk.Arguments = $linkArgs
        $lnk.WorkingDirectory = $PSScriptRoot
        $lnk.WindowStyle = 7  # minimized; the script itself runs hidden
        $lnk.Save()
    } catch { Stop-Move "cannot create $newLink : $($_.Exception.Message)" }
    Write-Step "created $newLink"
    if (Test-Path -LiteralPath $oldLink) {
        try { Remove-Item -LiteralPath $oldLink -Force -ErrorAction Stop } catch { Stop-Move "cannot remove $oldLink : $($_.Exception.Message)" }
        Write-Step "removed $oldLink"
    }
}

# e. The old hub server.
Write-Step 'step e: stop the old Pult server'
$oldHub = Get-OldHubServers
if (-not $oldHub.Count) { Write-Step 'no old Pult server runs' }
foreach ($s in $oldHub) {
    if ($DryRun) { Write-Step "would stop the old Pult server, pid $($s.ProcessId), by Ctrl-C"; continue }
    $helper = Start-Process powershell.exe -WindowStyle Hidden -Wait -PassThru -ArgumentList `
        '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$(Join-Path $PSScriptRoot 'stop-servers.ps1')`"", '-TargetPid', $s.ProcessId
    if ($helper.ExitCode -ne 0) { Stop-Move "could not reach the old Pult server, pid $($s.ProcessId); PC Service not started" }
    $proc = Get-Process -Id $s.ProcessId -ErrorAction SilentlyContinue
    if ($proc -and -not $proc.WaitForExit(30000)) { Stop-Move "the old Pult server, pid $($s.ProcessId), still runs after 30 s; PC Service not started" }
    Write-Step "stopped the old Pult server, pid $($s.ProcessId)"
}

# f. Start the new watcher and anything down.
Write-Step 'step f: run start-servers.ps1'
if ($DryRun) { Write-Step "would run $startScript (full run: starts the watcher and what is down, live leads left)" }
else {
    $out = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $startScript 2>&1 | Out-String
    $code = $LASTEXITCODE
    $out.Trim() -split "`r?`n" | Where-Object { $_ } | ForEach-Object { Write-Step "start-servers: $_" }
    if ($code -ne 0) { Stop-Move "start-servers.ps1 exited with $code" }
}
Write-Step 'done'

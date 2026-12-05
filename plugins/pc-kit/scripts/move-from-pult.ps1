# One-time change-over from the old plugin pult to pc-kit (plans/pult-names.md, "Build"). Run it once by hand from the
# main checkout after the merge:
#   powershell.exe -NoProfile -ExecutionPolicy Bypass -File <repo>\plugins\pc-kit\scripts\move-from-pult.ps1 [-DryRun]
# Steps, each logged to the console and to servers.log (MOVE-FROM-PULT lines); it stops at the first failure:
#   a. `claude plugin marketplace update korov-dev`, `claude plugin install pc-kit@korov-dev --scope user`, then checks
#      that `claude plugin list --json` shows pc-kit@korov-dev enabled; only then `claude plugin disable pult@korov-dev
#      --scope user` (skipped when pult is not enabled).
#   b. Stops the old watcher only: powershell.exe processes whose command line holds plugins\pult\scripts\watch-servers.ps1
#      (either slash). Never a lead or a server.
#   c. Moves ~\.claude\pult to ~\.claude\pc-kit (state-lib.ps1 Get-PcKitStateDir). When both exist, both are left.
#   d. Startup folder: removes the shortcut "Pult - project servers.lnk" and creates "pc-kit - project servers.lnk"
#      to this folder's start-servers.ps1.
#   e. Runs this folder's start-servers.ps1 (a full run): it starts the new watcher (none runs after step b) and any
#      entry that is down; a live lead is left as it is ("Already running").
# -DryRun: prints what each step would do and changes nothing.
param([switch]$DryRun)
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

# e. Start the new watcher and anything down.
Write-Step 'step e: run start-servers.ps1'
if ($DryRun) { Write-Step "would run $startScript (full run: starts the watcher and what is down, live leads left)" }
else {
    $out = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $startScript 2>&1 | Out-String
    $code = $LASTEXITCODE
    $out.Trim() -split "`r?`n" | Where-Object { $_ } | ForEach-Object { Write-Step "start-servers: $_" }
    if ($code -ne 0) { Stop-Move "start-servers.ps1 exited with $code" }
}
Write-Step 'done'

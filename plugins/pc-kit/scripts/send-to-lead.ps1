# Passes the owner's request from PC Service to a project's lead (hub.md, "Passing work to a lead"), or, on the
# owner's ask, a message to any live session (hub.md, "A message on the owner's ask"). ASCII only.
# Usage: powershell -NoProfile -File send-to-lead.ps1 -Lead "<session name>" -TextFile <path to a UTF-8 file>
# A name that is not a lead's ("L: <project>") must be a live session of `claude agents --json`, and the text after the
# kind word must open with the owner-ask words (dev-kit's messages.md, "On the owner's ask").
# The file holds the whole message, kind word first. The hub's own SendMessage is not used: the hub's session runs
# in auto mode, and a send from it to a bypassPermissions lead is not checked; a one-shot bypassPermissions sender
# is the one the watcher reaches the leads with every day (watch-servers.ps1, $WakeMode).
# -ForRestart: the text asks the session to stop for a restart of the PC. One that is at work now is noted in
# <pc-kit state>/restart-asked/<session id>, and the watcher tells it to go on once it is back.
# Prints "sent" (exit 0) or "failed: <reason>" (exit 1).
param([Parameter(Mandatory = $true)][string]$Lead, [Parameter(Mandatory = $true)][string]$TextFile,
    [string]$WakeExe, [string]$StateDir, [int]$WakeWaitSec = 60, [switch]$ForRestart, [string]$AskedDir)

$ErrorActionPreference = 'Stop'
$OwnerAsk = $true  # the owner's own request also goes during his full stop (send-lib.ps1)
$RecordSource = 'send-to-lead'  # the live record of the send (send-lib.ps1: kind send_usage)
$RecordsOff = $PSBoundParameters.ContainsKey('StateDir')  # a run with its own state folder is a test: no record in the real store
. (Join-Path $PSScriptRoot 'resume-lib.ps1')  # Test-LeadName
. (Join-Path $PSScriptRoot 'send-lib.ps1')  # Send-Wake

try { $text = [IO.File]::ReadAllText($TextFile, [Text.Encoding]::UTF8).Trim() } catch { Write-Output "failed: cannot read $TextFile"; exit 1 }
if (-not $text) { Write-Output "failed: the message file is empty"; exit 1 }
if (-not (Test-LeadName $Lead)) {
    # the owner-ask words (Ukrainian "at the owner's request"), written with char codes so the file stays ASCII
    $ask = -join ([char[]](0x041D, 0x0430, 0x0020, 0x043F, 0x0440, 0x043E, 0x0445, 0x0430, 0x043D, 0x043D, 0x044F, 0x0020,
        0x0432, 0x043B, 0x0430, 0x0441, 0x043D, 0x0438, 0x043A, 0x0430))
    if (-not ($text -cmatch ('^\p{Lu}[\p{Lu} ]* - ' +[regex]::Escape($ask)))) {
        Write-Output "failed: not a lead name, and the text does not open with the owner-ask words: $Lead"; exit 1
    }
}
# The session as it is called now: one brought back keeps the mark of its app title before the name (resume-lib.ps1, Get-BareName).
$live = @()
try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch { }  # else the list is read in the console code page and Cyrillic names never match
$listed = @()
try { $listed = @((claude agents --json | Out-String | ConvertFrom-Json) | Where-Object { $_.pid }) } catch { }
$live = @($listed | ForEach-Object { [string]$_.name })
$called = @(@($live | Where-Object { $_ -ceq $Lead }) + @($live | Where-Object { (Get-BareName $_) -ceq (Get-BareName $Lead) }))
if ($called.Count) { $Lead = $called[0] }
elseif (-not (Test-LeadName $Lead)) { Write-Output "failed: no live session named $Lead"; exit 1 }
if (-not $WakeExe) {  # an Application: claude.exe or claude.cmd, never the npm claude.ps1 that Start-Process cannot run
    $WakeExe = [string](Get-Command claude -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1).Source
}
. (Join-Path $PSScriptRoot 'state-lib.ps1')  # Get-PcKitStateDir
if (-not $AskedDir) { $AskedDir = Join-Path (Get-PcKitStateDir) 'restart-asked' }
if (-not $StateDir) { $StateDir = Join-Path (Get-PcKitStateDir) 'relay' }  # its own folder, not the watcher's

$r = Send-Wake $Lead $text 'bypassPermissions'
if ($r.Ok) {
    # `busy` before the send: an idle one has nothing to go on with.
    foreach ($one in @($listed | Where-Object { $ForRestart -and [string]$_.name -ceq $Lead -and $_.sessionId -and $_.status -ne 'idle' })) {
        New-Item -ItemType Directory -Force $AskedDir | Out-Null
        [IO.File]::WriteAllText((Join-Path $AskedDir ([string]$one.sessionId)), $Lead)
    }
    Write-Output 'sent'; exit 0
}
Write-Output "failed: $($r.Reason)"; exit 1

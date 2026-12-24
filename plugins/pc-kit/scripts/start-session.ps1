# Starts a background session with Remote Control in a project folder, with a long first prompt
# read from a file. A prompt with " is cut at the first quote (plugins/dev-kit/claude-facts.md,
# "Windows PowerShell 5.1 cuts a prompt at the first double quote"). This script escapes them.
# Usage: start-session.ps1 -Name 'M: <task>' -Path <project folder> -PromptFile <file>
#        [-TrustFolder "<the owner's words that name the folder>"]  (only for a folder he named himself: trust_folder.py
#        marks it as trusted by Claude first, inside MyRepositories only; refused: exit 3, no session)
#        [-Model opus] [-Effort medium]   (sessions the owner talks with run on Opus, medium)
#        start-session.ps1 -Name '<session name>' -KeepId <short id>   puts a session that already runs on the same lists
#        start-session.ps1 -Name '<session name>' -DropId <short id>   takes it off: once closed, it stays closed
# Too little memory: the session waits in the queue of pc_memory.py, which runs this script again later (-Granted). Then it
# prints QUEUED <name>: <place> and exits 0: do not start it again.
# The started session is pinned, so Claude does not close it while it waits (plugins/dev-kit/claude-facts.md, "Pinned
# sessions are not closed when idle"). A failed pin prints NOT-PINNED and the start still counts (exit 0).
# It also gets a file ~/.claude/pc-kit/started/<short id> (its text: the name), so the watcher brings it back when Claude
# closes it all the same (watch-servers.ps1, Invoke-TaskHeal). A failed write prints NOT-KEPT, exit 0 too.

[CmdletBinding(DefaultParameterSetName = 'Start')]
param(
    [Parameter(Mandatory)] [string]$Name,
    [Parameter(Mandatory, ParameterSetName = 'Start')] [string]$Path,
    [Parameter(Mandatory, ParameterSetName = 'Start')] [string]$PromptFile,
    [Parameter(Mandatory, ParameterSetName = 'Keep')] [ValidatePattern('^[0-9a-f]{8}$')] [string]$KeepId,
    [Parameter(Mandatory, ParameterSetName = 'Drop')] [ValidatePattern('^[0-9a-f]{8}$')] [string]$DropId,
    [string]$TrustFolder,
    [string]$Model = 'opus',
    [string]$Effort = 'medium',
    [switch]$Granted
)

# Escape for the Windows command line: backslashes before a quote are doubled, the quote gets \.
function ConvertTo-NativeArg([string]$s) {
    $s = [regex]::Replace($s, '(\\*)"', { param($m) ($m.Groups[1].Value * 2) + '\"' })
    # Backslashes at the very end would escape the closing quote PowerShell adds.
    return [regex]::Replace($s, '(\\+)$', { param($m) $m.Groups[1].Value * 2 })
}

# Adds a short id to ~/.claude/jobs/pins.json and returns '' or why it could not. The watcher and start-servers.ps1
# write the same list: an empty or broken read is another write in progress, never "no pins", so it is tried again, and
# the id is read back, since a write from an older read drops it.
function Add-SessionPin([string]$Id) {
    $pinFile = Join-Path $env:USERPROFILE '.claude\jobs\pins.json'
    $why = 'another write kept dropping it'
    foreach ($try in 1..6) {
        $tmp = "$pinFile.$PID.tmp"
        try {
            $pins = @()
            if (Test-Path -LiteralPath $pinFile) {
                $raw = [IO.File]::ReadAllText($pinFile)
                if (-not $raw.Trim().StartsWith('[')) { throw 'pins.json is not a list' }
                $pins = @(ConvertFrom-Json $raw -ErrorAction Stop | ForEach-Object { $_ } | Where-Object { $_ })
            }
            if ($pins -contains $Id) { return '' }
            if ($try -eq 6) { break }  # the last round only reads back
            $json = '[' + ((@($pins) + $Id | ForEach-Object { '"' + $_ + '"' }) -join ',') + ']'
            $null = New-Item -ItemType Directory -Force -Path (Split-Path $pinFile) -ErrorAction Stop
            [IO.File]::WriteAllText($tmp, $json, (New-Object System.Text.UTF8Encoding $false))
            # Swapped in whole, so no other writer reads a half-written list.
            if (Test-Path -LiteralPath $pinFile) { [IO.File]::Replace($tmp, $pinFile, [NullString]::Value) }
            else { [IO.File]::Move($tmp, $pinFile) }
        } catch {
            $why = $_.Exception.Message
            Remove-Item -LiteralPath $tmp -Force -ErrorAction SilentlyContinue
        }
        Start-Sleep -Milliseconds 400
    }
    return $why
}

. (Join-Path $PSScriptRoot 'state-lib.ps1')  # Get-PcKitStateDir
$startedDir = Join-Path (Get-PcKitStateDir) 'started'

# Puts a short id on the list of sessions the watcher brings back; returns '' or why it could not.
function Add-StartedSession([string]$Id) {
    try {
        $null = New-Item -ItemType Directory -Force -Path $startedDir -ErrorAction Stop
        [IO.File]::WriteAllText((Join-Path $startedDir $Id), $Name, (New-Object System.Text.UTF8Encoding $false))
        return ''
    } catch { return $_.Exception.Message }
}

if ($KeepId) {
    $why = Add-StartedSession $KeepId
    if ($why) { Write-Output "NOT-KEPT ${Name}: $why"; exit 1 }
    $why = Add-SessionPin $KeepId
    if ($why) { Write-Output "NOT-PINNED ${Name}: $why" }
    Write-Output "KEPT $Name $KeepId"
    exit 0
}
if ($DropId) {
    $f = Join-Path $startedDir $DropId
    if (Test-Path -LiteralPath $f) { Remove-Item -LiteralPath $f -Force -ErrorAction Stop }
    Write-Output "DROPPED $Name $DropId"
    exit 0
}

$prompt = [IO.File]::ReadAllText((Resolve-Path $PromptFile), (New-Object System.Text.UTF8Encoding $false))
if (-not $prompt.Trim()) { Write-Output 'Empty prompt file.'; exit 1 }
# The one mode is bypassPermissions, only in a project with hard bans on its trunk branch (resume-lib.ps1): no fallback.
. (Join-Path $PSScriptRoot 'resume-lib.ps1')
$gate = @{ Start = $false; Reason = 'the hard-ban check failed' }
try { $gate = Get-LeadPermissionMode $Path } catch { }
if (-not $gate.Start) {
    Write-Output "NO-BANS $Name ($($gate.Reason)): session not started. Hard bans are missing on the trunk branch. Hub: show the owner the exact lines, on his yes write .claude/hard-bans.json in the project's main checkout and run: $(Get-AddBansCommand $Path)"
    exit 2
}
# The literal folder, no wildcards: the session starts in the folder that was checked and trusted, or not at all.
$full = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Path).TrimEnd('\', '/')
if (-not (Test-Path -LiteralPath $full -PathType Container)) { Write-Output "NOT-STARTED ${Name}: no folder $full"; exit 1 }
if ($PSBoundParameters.ContainsKey('TrustFolder')) {
    $trust = @(python -I -X utf8 (Join-Path $PSScriptRoot 'trust_folder.py') --path $full "--words=$($TrustFolder -replace '["\\]', ' ')" 2>&1 |
        ForEach-Object { "$_" })
    $trustCode = $LASTEXITCODE
    $trust
    if ($trustCode -ne 0) { Write-Output "NOT-STARTED ${Name}: the folder was not trusted"; exit 3 }
}
if (-not $Granted) {
    # The memory check; any failure of it lets the start go on.
    try {
        $again = @('powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $PSCommandPath, '-Name', $Name, '-Path', $full,
            '-PromptFile', '{PROMPT}', '-Model', $Model, '-Effort', $Effort, '-Granted')
        $words = @('script-session', '--name', $Name, '--cwd', $full, '--prompt-file', (Resolve-Path $PromptFile).ProviderPath, '--') + $again
        $asked = @(python -X utf8 (Join-Path $PSScriptRoot 'pc_memory.py') @($words | ForEach-Object { ConvertTo-NativeArg $_ }) 2>$null | ForEach-Object { "$_" })
        if ($LASTEXITCODE -eq 75) { Write-Output "QUEUED ${Name}: too little memory, $($asked -join ' '). It starts by itself when memory is free."; exit 0 }
    } catch { }
}
Push-Location -LiteralPath $full -ErrorAction Stop
try {
    # Capture all output first (plugins/dev-kit/claude-facts.md, "`| Select-Object -First 1` on a native command
    # leaves a wrong exit code").
    $said = @(claude --bg --remote-control $Name --name $Name --permission-mode $LeadPermissionMode --model $Model `
        --effort $Effort -- (ConvertTo-NativeArg $prompt) 2>&1 | ForEach-Object { "$_" })
    $code = $LASTEXITCODE
} finally { Pop-Location }
if ($said -match 'backgrounded') {
    $said | Select-Object -First 1
    # "backgrounded <dot> <short id> <dot> <name>", maybe with colour codes; only the id's own place counts, not the name.
    $plain = ($said -join "`n") -replace '\x1b\[[0-9;]*m', ''
    $why = $notKept = 'no session id in the output of claude'
    if ($plain -match 'backgrounded[^0-9A-Za-z\n]+([0-9a-f]{8})\b') {
        $id = $Matches[1]
        $notKept = Add-StartedSession $id
        $why = Add-SessionPin $id
    }
    if ($notKept) { Write-Output "NOT-KEPT ${Name}: $notKept. The session runs, but the watcher will not bring it back if Claude closes it." }
    if ($why) { Write-Output "NOT-PINNED ${Name}: $why. The session runs, but Claude may close it after 8 h of waiting." }
    exit 0
}
$said
exit $(if ($code) { $code } else { 1 })

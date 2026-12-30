# The Watcher's part of the two saving modes for the weekly limit (docs/features/save-the-weekly-limit.md; ASCII only;
# dot-sourced by watch-servers.ps1, whose functions and round variables it uses). The mode is a field of dev-kit's stop file
# (autostart-lib.ps1); dev-kit's scripts/saving_modes.py decides when it starts and which sessions stay.
# - Invoke-SavingTick: every $SavingTickSec s one `autostart.py tick`, not waited for (no Claude turn; its log: <dev-kit state>\saving-modes.log).
# - Invoke-SavingSweep: closes what the mode closes with `claude stop`. Saving mode: a session that works by schedule, a retro
#   or a docs one, once it is at rest $SavingRestMin minutes. A Manager stays: one at rest waits for its lead, and a closed one could
#   not get the answer. Super mode: every background session that is not kept, but one opened after the mode began (only
#   the owner opens one then) or one he wrote to since: such a one joins the kept ones (SAVING-KEPT). First its compact (SAVING-ASKED), when its cache is warm and it grew; it is closed once it has
#   its notes, else after $SavingAskMin minutes; one in the middle of a turn after $SavingBusyMin. A talk that `autostart.py
#   finish` ended is closed for good: its registry record ends and its app line is archived.
#   That goes on after the mode too, and is called off when he wrote to the talk again (SAVING-FINISH-OFF).
#   Logged: SAVING-CLOSED <name> <short id> (<why>), SAVING-CLOSE-FAILED, SAVING-FINISHED.
# - Invoke-SavingReturn: brings back what the sweep closed, one per round, with no turn: SAVING-RETURN. A lead comes back by the
#   usual HEAL.
$SavingTickSec = 300
$SavingRestMin = 10
$SavingAskMin = 20
$SavingBusyMin = 30
$SavingCloseLine = 'MOVE close: a saving mode for the weekly limit closes this chat until the limit resets. Stop at a safe point now, start nothing new and commit your work. Then run continue-work-in-another-context save, then dev-kit-sessions{P} handoff save{S} --file <its file name> --pause, and end the turn with exactly the last text that command prints.'
# Sessions that work by themselves and need no answer: Retro, Docs, Scheduled and the two old Ukrainian names (session_titles.py).
$SavingAlonePattern = "^(Retro|$(-join [char[]](0x420, 0x435, 0x442, 0x440, 0x43E))|Docs|$(-join [char[]](0x414, 0x43E, 0x43A, 0x443, 0x43C, 0x435, 0x43D, 0x442, 0x430, 0x446, 0x456, 0x44F))|Scheduled):"
$savingAsked = @{}    # short id -> epoch of the ask or of the first look at a busy one, in the mode that began at $savingAskedFor
$savingAskedFor = 0.0
$savingReturned = @{} # short id -> times of its tries
$savingTickAt = 0.0

function Read-SavingRows([string]$Name) {
    $f = Join-Path $DevKitStateDir $Name
    if (-not (Test-Path -LiteralPath $f)) { return @() }
    try { return @([IO.File]::ReadAllText($f, [Text.Encoding]::UTF8) | ConvertFrom-Json | ForEach-Object { $_ } | Where-Object { $_.short }) }
    catch { Write-WarnOnce "saving $Name" "cannot read $f : $_"; return @() }
}

function Save-SavingRows([string]$Name, $Rows) {
    $f = Join-Path $DevKitStateDir $Name
    if (-not @($Rows).Count) { Remove-Item -LiteralPath $f -Force -ErrorAction SilentlyContinue; return }
    Save-WakeJson $f @($Rows)
}

function Invoke-SavingTick {
    if ((Get-Age $script:savingTickAt) -lt $SavingTickSec) { return }
    if ($RecordsOff -and -not $env:AUTOSTART_READING) { return }  # a test run does not read the real limit
    $script:savingTickAt = Get-Now
    $old = $env:DEV_KIT_STATE_DIR
    $env:DEV_KIT_STATE_DIR = $DevKitStateDir
    try { $null = Start-Process -FilePath 'python' -WindowStyle Hidden -ArgumentList ('-X utf8 "{0}" tick' -f (Join-Path $DevKitDir 'scripts\autostart.py')) }
    finally { $env:DEV_KIT_STATE_DIR = $old }
}

# Minutes since the last model call of the session, or a day when its transcript is not found.
function Get-SavingIdle([string]$SessionId) {
    $tr = Find-Transcript $SessionId
    $last = if ($tr) { Get-LastRowTime $tr } else { $null }
    if (-not $last) { return 1440.0 }
    return ([datetime]::UtcNow - $last).TotalMinutes
}

# Why the background session $A may be closed now, '' while it may not. Asks for its compact on the way.
function Get-SavingCloseWhy($A, [string]$Name, [string]$Mode, $Targets) {
    $short = [string]$A.id; $sid = [string]$A.sessionId
    $busy = Get-TaskMoveWhy $A 'go' $Name
    $idle = Get-SavingIdle $sid
    $t = $Targets[$Name]
    if ($t -and [string]$t.SessionId -cne $sid) { $t = $null }
    if ($t -and -not $busy -and (Get-Pause $Name $t)) { return 'its notes are saved' }
    $compact = $t -and (Test-MoveGrown $sid) -and $idle -lt $MoveColdMin
    if ($Mode -ceq 'saving') {  # the usual idle ask makes its compact; one too small for that ask waits for none
        if ($busy -or $idle -lt $SavingRestMin -or ($compact -and -not (Get-MoveSizeWhy $sid))) { return '' }
        return 'at rest'
    }
    if (-not $busy -and -not $compact) { return 'nothing to compact' }
    if (-not $savingAsked.ContainsKey($short)) {
        $savingAsked[$short] = Get-Now
        if ($t) {
            foreach ($o in @($wakePending | Where-Object { $_.Target -ceq $Name -and $_.Cause -in 'move', 'fill' })) { Remove-WakeItem $o 'the saving mode closes it' }
            $item = New-WakeItem $Name $t.Kind 'close'
            $item.Lines = @($(if ($t.Kind -ceq 'lead') { Get-MoveLine ([string]$t.Row.Path) '' $SavingCloseLine } else { Get-MoveLine ([string]$t.X.Record.worktree) $sid $SavingCloseLine }))
            $item.Kinds = @('close')
            Add-PendingItem $item
            $script:wakeDirty = $true
            Write-Log "SAVING-ASKED $Name $short$(Get-IdSuffix $sid)"
        }
        return ''
    }
    $waited = (Get-Age $savingAsked[$short]) / 60
    if ($busy) { if ($waited -ge $SavingBusyMin) { return "still at work after $SavingBusyMin min" }; return '' }
    if ($waited -ge $SavingAskMin) { return "no notes after $SavingAskMin min" }
    return ''
}

# Whether the owner wrote to the session after the epoch $Since (dev-kit's saving_modes.py); $null when it could not be looked up.
function Test-SavingTalked([string]$SessionId, [double]$Since) {
    $r = Invoke-Sessions @('owner-wrote', '--id', $SessionId, '--since', $Since.ToString([Globalization.CultureInfo]::InvariantCulture))
    if ($r.Code -eq 0) { return $true }
    if ($r.Code -eq 3) { return $false }
    Write-WarnOnce 'saving talked' "cannot tell whether the owner wrote to $SessionId, it stays open: $($r.Out -replace '\s+', ' ')"
    return $null
}

function Add-SavingKept([string]$Name) {
    $old = $env:DEV_KIT_STATE_DIR
    $env:DEV_KIT_STATE_DIR = $DevKitStateDir
    try { $r = Invoke-Python @((Join-Path $DevKitDir 'scripts\autostart.py'), 'keep', '--new', $Name) } finally { $env:DEV_KIT_STATE_DIR = $old }
    Write-Log "SAVING-KEPT $Name (the owner is in it)$(if ($r.Code -ne 0) { " FAILED: $($r.Out -replace '\s+', ' ')" })"
}

function Invoke-SavingSweep($Targets) {
    if ($null -eq $agents) { return }
    $s = Get-AutostartStop
    $finish = @(Read-SavingRows 'autostart-finish.json')
    if ($s -and $s.Mode -ceq 'stop') { return }
    if (-not $s) { if (-not $finish.Count) { return }; $s = @{ Mode = ''; Keep = @(); Since = 0.0 } }
    if ($savingAskedFor -ne $s.Since) { $savingAsked.Clear(); $script:savingAskedFor = $s.Since }
    $closed = @(Read-SavingRows 'autostart-closed.json')
    $live = @($agents | Where-Object { $_.kind -eq 'background' -and $_.pid -and $_.id })
    foreach ($a in $live) {
        $name = Get-BareName $a.name; $short = [string]$a.id
        $ended = $finish | Where-Object { [string]$_.short -ceq $short } | Select-Object -First 1
        if ($ended) {
            $again = Test-SavingTalked ([string]$a.sessionId) ([double]$ended.at)
            if ($null -eq $again) { continue }
            if ($again) {  # he wrote to it after the end
                Save-SavingRows 'autostart-finish.json' @(Read-SavingRows 'autostart-finish.json' | Where-Object { [string]$_.short -cne $short })
                $finish = @($finish | Where-Object { [string]$_.short -cne $short })
                Write-Log "SAVING-FINISH-OFF $name $short (the owner wrote to it again)"
                if ($s.Mode -ceq 'super') { Add-SavingKept $name }
                continue
            }
            if (Get-TaskMoveWhy $a 'go' $name) { continue }  # its last turn still runs
            $why = 'its talk is over'
        } else {
            if (-not $s.Mode) { continue }
            if ($s.Mode -ceq 'saving' -and $name -cnotmatch $SavingAlonePattern) { continue }
            if ($s.Mode -ceq 'super' -and $s.Keep -ccontains $name) { continue }
            if ($s.Mode -ceq 'super' -and [double]$a.startedAt / 1000 -gt $s.Since) { if ($name) { Add-SavingKept $name }; continue }
            $why = Get-SavingCloseWhy $a $name $s.Mode $Targets
            if (-not $why) { continue }
            $his = Test-SavingTalked ([string]$a.sessionId) $s.Since
            if ($his -and $s.Mode -ceq 'super') { Add-SavingKept $name }
            if ($his -ne $false) { continue }
        }
        if ((Get-AutostartMode) -cne $s.Mode) { return }  # switched during this round
        $r = Invoke-Bounded $ClaudeExe @('stop', $short) $HealWaitSec
        if ($r.TimedOut -or $r.Code -ne 0) {
            Write-WarnOnce "saving close $short" "SAVING-CLOSE-FAILED $name $short ($(($r.Out -replace '\s+', ' ').Trim())): it gets no automatic turn all the same"
            continue
        }
        foreach ($o in @($wakePending | Where-Object { $_.Target -ceq $name -and $_.Cause -in 'move', 'fill', 'close' })) { Remove-WakeItem $o 'closed for the saving mode' }
        $savingAsked.Remove($short)
        Write-Log "SAVING-CLOSED $name $short ($why)$(Get-IdSuffix ([string]$a.sessionId))"
        if (-not $ended) {
            $closed = @($closed | Where-Object { [string]$_.short -cne $short }) + @(@{ short = $short; id = [string]$a.sessionId; name = $name; at = Get-Now })
            Save-SavingRows 'autostart-closed.json' $closed
        }
    }
    # The ended talks that are closed now: off the registry and out of the phone's list. Their lead gets the letter `finish` left.
    foreach ($row in $finish) {
        $short = [string]$row.short
        if ($live | Where-Object { [string]$_.id -ceq $short }) { continue }  # closed in this round: the next one ends it
        $p = @('--project', [string]$row.project)
        $e = Invoke-Sessions ($p + @('end', '--id', $short, '--outcome', 'accepted'))
        $x = Invoke-Sessions ($p + @('archive', '--id', $short))
        Write-Log "SAVING-FINISHED $($row.name) $short (end $($e.Code), archive $($x.Code))"
        Save-SavingRows 'autostart-finish.json' @(Read-SavingRows 'autostart-finish.json' | Where-Object { [string]$_.short -cne $short })
    }
}

function Invoke-SavingReturn {
    $closed = @(Read-SavingRows 'autostart-closed.json')
    if (-not $closed.Count -or $null -eq $agents) { return }
    foreach ($row in $closed) {
        if (Test-Path -LiteralPath $hold) { return }
        $mode = Get-AutostartMode
        $name = [string]$row.name; $short = [string]$row.short
        if ((Test-AutostartBlocks $name) -or ($mode -ceq 'saving' -and $name -cmatch $SavingAlonePattern)) { continue }
        $entry = $agents | Where-Object { [string]$_.id -ceq $short } | Select-Object -First 1
        if ($entry -and -not $entry.pid -and -not (Test-LeadName $name)) {
            if ((Test-JustTried $savingReturned[$short]) -or (Test-RespawnWait $short "$name $short" $name)) { continue }
            $script:roundHealed = -not $script:memoryCounted
            $savingReturned[$short] = @($savingReturned[$short] | Where-Object { $_ }) + @(Get-Date)
            $r = Invoke-Bounded $ClaudeExe @('respawn', $short) $HealWaitSec
            if ($r.TimedOut -or $r.Code -ne 0) {
                Write-Log "SAVING-RETURN-FAILED $name $short ($(($r.Out -replace '\s+', ' ').Trim()))"
                if ($savingReturned[$short].Count -lt 3) { continue }
                Write-Critical "GIVEUP-TASK $name $short (it was closed for the saving mode and did not come back in 3 tries; respawn it by hand)"
            } else { Write-Log "SAVING-RETURN $name $short" }
        }
        # Back, a lead (HEAL brings it), or removed meanwhile: nothing more to do for it.
        $closed = @($closed | Where-Object { [string]$_.short -cne $short })
        Save-SavingRows 'autostart-closed.json' $closed
    }
}

# Whether the saving mode holds the restart of the lead $Name for the releases it lacks ($Info: Get-ReleaseKind's; $Changed:
# when the newest of the changed plugin.json files was written). A routine release waits for the end of the mode; a critical one
# is told once to the lead of the DevKit repo (the server row whose folder holds $DevKitDir), which asks the owner. His yes
# (`dev-kit-autostart leads`) covers every release installed by then, and the critical one he was asked about also when a newer
# routine one came on top (wake-state.json RestartTold: "critical <plugin> <version>" -> epoch told). A lead that already
# answered a request (`ready`) is not held: its mark stops the Watcher's messages to it until it is used or dropped.
function Test-SavingHoldsRestart([string]$Name, [string]$Path, $Info, [datetime]$Changed) {
    $s = Get-AutostartStop
    $asker = Get-DevKitLead
    if (-not $s -or $s.Mode -cne 'saving') {
        if ($wakeState.RestartTold.Count) {
            $wakeState.RestartTold = @{}
            Save-WakeState
            if ($asker) { Remove-RequestLines $asker 'restartask' 'critical release: ' }  # the question is moot
        }
        return $false
    }
    $key = if ($Info.Kind -ceq 'critical') { ([string]$Info.Said -split ':', 2)[0] } else { '' }
    $told = if ($key) { [double]$wakeState.RestartTold[$key] } else { 0.0 }
    $at = ([DateTimeOffset]$Changed).ToUnixTimeMilliseconds() / 1000.0
    if ($s.Restarts -gt 0 -and ($at -le $s.Restarts -or ($told -gt 0 -and $told -le $s.Restarts))) {
        if ($asker -and $key) { Remove-RequestLines $asker 'restartask' "critical release: $key" }
        return $false
    }
    if ((Invoke-LeadRestartFile $Path @('status')) -clike 'ready *') { return $false }
    if ($key -and $told -lt $s.Since -and $asker) {
        Add-WakeLine $asker 'lead' ("critical release: $($Info.Said) - the leads restart onto it only at the weekly reset (saving mode). Ask the owner " +
            'one yes/no: restart them now? On a yes run `dev-kit-autostart leads` (Bash tool), on a no nothing.') 'restartask' "$asker|restartask|$key" $null
        Save-WakePending  # before the mark: a Watcher that ends in between must not lose the question
        $wakeState.RestartTold[$key] = Get-Now
        Save-WakeState
        Write-Log "RESTART-ASK-OWNER $asker ($key)"
    }
    Write-Decision $Name 'restart' $(if ($key) { 'saving_critical' } else { 'saving_routine' })
    return $true
}

# The name of the lead of the repo that holds $DevKitDir, '' when the server list has none.
function Get-DevKitLead {
    $repo = [IO.Path]::GetFullPath((Join-Path $DevKitDir '..\..')).TrimEnd('\')
    $row = $servers | Where-Object { $_.Lead -and $_.Path -and [IO.Path]::GetFullPath([string]$_.Path).TrimEnd('\') -ieq $repo } | Select-Object -First 1
    return $(if ($row) { [string]$row.Session } else { '' })
}

# The event kinds that wait in the saving mode: a `restart requested` line goes after his yes to the restart.
function Get-SavingOffKinds { return @($SavingOffKinds | Where-Object { $_ -cne 'restart' -or (Test-LeadRestartsStopped) }) }

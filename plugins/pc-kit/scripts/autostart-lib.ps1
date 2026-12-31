# The owner's full stop of everything automatic, read by the pc-kit scripts (ASCII only; dot-sourced). dev-kit's
# scripts/autostart.py writes the file and holds the rules: <root>\autostart-stop.json = {since, until, keep, mode, restarts}; a passed
# `until` is no stop, a file that cannot be read is a stop with no end, a mode other than saving or super is the full stop. <root> is $AutostartRoot of the caller, else env
# DEV_KIT_STATE_DIR, else ~\.claude\dev-kit.

function Get-AutostartFile {
    $dir = if ($AutostartRoot) { $AutostartRoot } elseif ($env:DEV_KIT_STATE_DIR) { $env:DEV_KIT_STATE_DIR }
        else { Join-Path $env:USERPROFILE '.claude\dev-kit' }
    return Join-Path $dir 'autostart-stop.json'
}

# The sessions the owner talks in, by name (dev-kit's scripts/session_titles.py, TALK_PREFIXES; the second and the last
# are old names), with or without the marks before an app title (its MARK_RE).
$TalkNamePattern = "^(?:\((?:\d+!?>?|>|Z|\?|!\?|M)\) )*(Discuss|$(-join [char[]](0x41E, 0x431, 0x433, 0x43E, 0x432, 0x43E, 0x440, 0x435, 0x43D, 0x43D, 0x44F))|Design|Do|Interaction):"

# The stop that stands now, @{ Until (epoch s or $null); Keep (names); Mode (stop, saving, super); Since; Restarts (epoch of his
# yes to restart the leads, 0: none) }, else $null.
function Get-AutostartStop {
    $f = Get-AutostartFile
    if (-not (Test-Path -LiteralPath $f)) { return $null }
    try {
        $d = [IO.File]::ReadAllText($f, [Text.Encoding]::UTF8) | ConvertFrom-Json
        if ($null -eq $d) { throw 'empty' }
        $until = if ($null -eq $d.until) { $null } else { [double]$d.until }
        $mode = if ([string]$d.mode -cin 'saving', 'super') { [string]$d.mode } else { 'stop' }
        $since = [double]$d.since
        $restarts = [double]$d.restarts
        $keep = @(@($d.keep) | Where-Object { $_ } | ForEach-Object { [string]$_ })
    } catch {
        if (-not (Test-Path -LiteralPath $f)) { return $null }  # ended between the look and the read
        return @{ Until = $null; Keep = @(); Mode = 'stop'; Since = 0.0; Restarts = 0.0 }
    }
    if ($null -ne $until -and $until -le [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds() / 1000) { return $null }
    return @{ Until = $until; Keep = $keep; Mode = $mode; Since = $since; Restarts = $restarts }
}

function Test-AutostartStopped { return $null -ne (Get-AutostartStop) }

# True while no lead is restarted for a new plugin version: any stop, but the saving mode after his yes (`dev-kit-autostart leads`).
function Test-LeadRestartsStopped {
    $s = Get-AutostartStop
    return [bool]($s -and -not ($s.Mode -ceq 'saving' -and $s.Restarts -gt 0))
}

# The mode that stands: stop, saving, super, or '' for none.
function Get-AutostartMode {
    $s = Get-AutostartStop
    return $(if ($s) { $s.Mode } else { '' })
}

# True when work itself is held: the full stop or the super saving mode. In the saving mode only the costly automatic
# starts are off (docs/features/save-the-weekly-limit.md), so what work stands on still goes.
function Test-AutostartHoldsWork { return (Get-AutostartMode) -cin 'stop', 'super' }

# True when a stop stands and the session $Name does not stay reachable (autostart.py, `kept`): one it does not name. In the
# saving mode every session stays; in the full stop also each one the owner talks in, opened during it too.
function Test-AutostartBlocks([string]$Name) {
    $s = Get-AutostartStop
    if (-not $s -or $s.Mode -ceq 'saving' -or $s.Keep -ccontains $Name) { return $false }
    return -not ($s.Mode -ceq 'stop' -and $Name -cmatch $TalkNamePattern)
}

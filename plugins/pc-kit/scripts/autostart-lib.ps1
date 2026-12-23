# The owner's full stop of everything automatic, read by the pc-kit scripts (ASCII only; dot-sourced). dev-kit's
# scripts/autostart.py writes the file and holds the rules: <root>\autostart-stop.json = {since, until, keep}; a passed
# `until` is no stop, a file that cannot be read is a stop with no end. <root> is $AutostartRoot of the caller, else env
# DEV_KIT_STATE_DIR, else ~\.claude\dev-kit.

function Get-AutostartFile {
    $dir = if ($AutostartRoot) { $AutostartRoot } elseif ($env:DEV_KIT_STATE_DIR) { $env:DEV_KIT_STATE_DIR }
        else { Join-Path $env:USERPROFILE '.claude\dev-kit' }
    return Join-Path $dir 'autostart-stop.json'
}

# The stop that stands now, @{ Until (epoch s or $null); Keep (names) }, else $null.
function Get-AutostartStop {
    $f = Get-AutostartFile
    if (-not (Test-Path -LiteralPath $f)) { return $null }
    try {
        $d = [IO.File]::ReadAllText($f, [Text.Encoding]::UTF8) | ConvertFrom-Json
        if ($null -eq $d) { throw 'empty' }
        $until = if ($null -eq $d.until) { $null } else { [double]$d.until }
        $keep = @(@($d.keep) | Where-Object { $_ } | ForEach-Object { [string]$_ })
    } catch {
        if (-not (Test-Path -LiteralPath $f)) { return $null }  # ended between the look and the read
        return @{ Until = $null; Keep = @() }
    }
    if ($null -ne $until -and $until -le [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds() / 1000) { return $null }
    return @{ Until = $until; Keep = $keep }
}

function Test-AutostartStopped { return $null -ne (Get-AutostartStop) }

# True when a stop stands and the session $Name is not one of its kept ones.
function Test-AutostartBlocks([string]$Name) {
    $s = Get-AutostartStop
    return [bool]($s -and $s.Keep -cnotcontains $Name)
}

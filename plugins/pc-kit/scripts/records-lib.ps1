# Live records (ASCII only; dot-sourced by send-lib.ps1 and watch-servers.ps1): one JSON line per fact, appended to
# live.jsonl of the records store. plugins/dev-kit/scripts/records/events.py writes the same line from Python; this is
# the PowerShell writer, since a plugin never imports another's code.
#   Write-Record <kind> @{ source = ..; project = ..; session = ..; name = ..; reason = ..; <any other key> = .. }
# The line: {"ts" UTC, "kind", "source", "project", "session", "name", "reason", other keys}. A $null or empty value is
# left out. Facts only: never the text of a message or a full command.
# Folder: env RECORDS_DIR, else ~\.claude\records. A throwaway run writes nothing to the real folder: no RECORDS_DIR and
# either env DEV_KIT_STATE_DIR is set (as events.py) or the caller set $RecordsOff (watch-servers.ps1 sets it when it got its
# own -StateDir or -DevKitStateDir, which only tests do). Write-Record never throws: a lost record must not break its caller.

function Get-RecordsFile {
    $dir = $env:RECORDS_DIR
    if (-not $dir) {
        if ($env:DEV_KIT_STATE_DIR -or $RecordsOff) { return $null }
        if (-not $env:USERPROFILE) { return $null }
        $dir = Join-Path $env:USERPROFILE '.claude\records'
    }
    return (Join-Path $dir 'live.jsonl')
}

# True when records are written (Write-Record would write) in this run.
function Test-RecordsOn { return [bool](Get-RecordsFile) }

function Write-Record([string]$Kind, [hashtable]$Fields) {
    try {
        $path = Get-RecordsFile
        if (-not $path -or -not $Kind) { return }
        $line = [ordered]@{ ts = ([datetime]::UtcNow.ToString('yyyy-MM-ddTHH:mm:ss.fff', [Globalization.CultureInfo]::InvariantCulture) + 'Z'); kind = $Kind }
        $first = 'source', 'project', 'session', 'name', 'reason'
        foreach ($k in @($first) + @($Fields.Keys | Where-Object { $first -cnotcontains $_ } | Sort-Object)) {
            if (-not $Fields.ContainsKey($k) -or $k -ceq 'ts' -or $k -ceq 'kind') { continue }  # never replace the two fixed keys
            $v = $Fields[$k]
            if ($null -eq $v -or ($v -is [string] -and $v -ceq '')) { continue }
            $line[$k] = $v
        }
        $bytes = (New-Object System.Text.UTF8Encoding $false).GetBytes((ConvertTo-Json -InputObject $line -Compress -Depth 6) + "`n")
        $dirName = Split-Path -Parent $path
        if (-not (Test-Path -LiteralPath $dirName)) { New-Item -ItemType Directory -Force $dirName | Out-Null }
        # One write of the whole line, append only: lines of two writers never mix.
        $fs = New-Object IO.FileStream($path, [IO.FileMode]::Append, [Security.AccessControl.FileSystemRights]::AppendData,
            [IO.FileShare]::ReadWrite, 4096, [IO.FileOptions]::None)
        try { $fs.Write($bytes, 0, $bytes.Length) } finally { $fs.Dispose() }
    } catch { }
}

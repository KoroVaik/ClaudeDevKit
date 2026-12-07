# The default state folder of the pc-kit scripts (logs, hold file, json state, relay), dot-sourced by them.
# The plugin was named pult before; its state lived in ~\.claude\pult (docs/epics/run-all-projects-from-the-phone.md).

# ~\.claude\pc-kit, or <UserHome>\.claude\pc-kit for tests. When the old ~\.claude\pult exists and the new folder does
# not, the old one is renamed to the new name first. A rename that fails (a file still held open by the old watcher)
# returns the old folder for this run; the next call tries again. When both exist, the new one is used and the old one
# is left.
function Get-PcKitStateDir([string]$UserHome = $env:USERPROFILE) {
    $new = Join-Path $UserHome '.claude\pc-kit'
    $old = Join-Path $UserHome '.claude\pult'
    if ((Test-Path -LiteralPath $old -PathType Container) -and -not (Test-Path -LiteralPath $new)) {
        try { [IO.Directory]::Move($old, $new) }
        catch { return $old }
    }
    return $new
}

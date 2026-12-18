# The default state folder of the pc-kit scripts (logs, hold file, json state, relay), dot-sourced by them.

# ~\.claude\pc-kit, or <UserHome>\.claude\pc-kit for tests.
function Get-PcKitStateDir([string]$UserHome = $env:USERPROFILE) {
    return Join-Path $UserHome '.claude\pc-kit'
}

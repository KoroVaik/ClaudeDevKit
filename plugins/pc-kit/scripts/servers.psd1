# The servers started at logon (start-servers.ps1) and watched (watch-servers.ps1).
# Session: the session name. Lead = $true: a background project lead "L: <name>" with the
# dev-kit project-lead skill. Otherwise a Remote Control server; Prefix (optional) starts every
# session name it spawns. Hub = $true: PC Service server; it has no Path, the scripts run it in the
# home folder ($env:USERPROFILE). Spawn (same-dir or worktree; required for a server) with Capacity: the server also opens new sessions
# from the phone («+»), started with --spawn and --capacity and never --continue (a plain re-run brings its sessions
# back). PC Service runs so: its own session gets the hub rules, a «+» session does not (hooks/hub-rules.py). MemoryPush = $true: the lead that pushes
# «sessions wait for memory» when no lead's prompt cache is warm. Keep this file saved as UTF-8 with BOM (plugins/dev-kit/claude-facts.md,
# "Windows PowerShell 5.1 misreads Cyrillic in a script saved without a BOM").
@{
    Servers = @(
        @{ Session = 'L: Zhratva'; Lead = $true; Path = 'C:\Users\korov\MyRepositories\Zhratva' }
        @{ Session = 'L: Prishch'; Lead = $true; Path = 'C:\Users\korov\MyRepositories\Prishch' }
        @{ Session = 'L: ClaudeDevKit'; Lead = $true; Path = 'C:\Users\korov\MyRepositories\ClaudeDevKit' }
        @{ Session = 'L: Job'; Lead = $true; Path = 'C:\Users\korov\MyRepositories\Job' }
        @{ Session = 'L: MyLife'; Lead = $true; MemoryPush = $true; Path = 'C:\Users\korov\MyRepositories\MyLife' }
        @{ Session = 'PC Service'; Prefix = 'PC Service'; Hub = $true; Spawn = 'same-dir'; Capacity = 4 }
    )
}

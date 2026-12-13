# Plugin versions of a project lead (ASCII only; dot-sourced by watch-servers.ps1 and restart-leads.ps1).
# A lead loads dev-kit, the user-scope plugins every lead gets (the <name>@korov-dev keys of ~\.claude\settings.json
# enabledPlugins) and the extension plugins its project enables (any <name>@korov-dev in its enabledPlugins); a version
# change of any of them is a reason to restart the lead (the watcher header explains how). Each plugin keeps its release
# marks in its own releases.json.

# Not counted as a lead's extension: dev-kit (counted on its own), pc-kit and its old name pult (this plugin), agent-kit
# (the common rules base; it was never counted, so a change to that is a decision of its own).
$script:NotExtensions = @('dev-kit', 'pc-kit', 'pult', 'agent-kit')

# The names of the <name>@korov-dev keys that are true in the enabledPlugins of the settings file $File, except
# $script:NotExtensions; empty when the file is missing or unreadable.
function Get-EnabledKitPlugins([string]$File) {
    $names = @()
    if (-not (Test-Path -LiteralPath $File)) { return $names }
    try { $plugins = (Get-Content -Raw -Encoding UTF8 -LiteralPath $File -ErrorAction Stop | ConvertFrom-Json).enabledPlugins }
    catch { return $names }
    if (-not $plugins) { return $names }
    foreach ($p in ($plugins.PSObject.Properties | Sort-Object Name)) {
        if ($p.Value -ne $true -or $p.Name -notmatch '^([A-Za-z0-9._-]+)@korov-dev$') { continue }
        if ($script:NotExtensions -cnotcontains $Matches[1]) { $names += $Matches[1] }
    }
    return $names
}

# The plugins every lead loads whatever its project enables: they are enabled at user scope (read on each call, so
# a plugin enabled or disabled later counts from the next check). Env PC_KIT_USER_SETTINGS names another file (tests).
function Get-UserScopePlugins {
    $f = if ($env:PC_KIT_USER_SETTINGS) { $env:PC_KIT_USER_SETTINGS } else { Join-Path $env:USERPROFILE '.claude\settings.json' }
    return @(Get-EnabledKitPlugins $f)
}

# @{ Version; Time; Dir } of the plugin in <PluginDir> (.claude-plugin\plugin.json: its version and last write
# time; Dir is the folder, where releases.json lies), or $null when it cannot be read.
function Get-PluginInfo([string]$PluginDir) {
    $f = Join-Path $PluginDir '.claude-plugin\plugin.json'
    try {
        $v = [string](Get-Content -Raw -Encoding UTF8 -LiteralPath $f -ErrorAction Stop | ConvertFrom-Json).version
        if (-not $v) { return $null }
        return @{ Version = $v; Time = (Get-Item -LiteralPath $f).LastWriteTime; Dir = $PluginDir }
    } catch { return $null }
}

# The plugins of a lead besides $script:NotExtensions: the user-scope plugins (Get-UserScopePlugins) and the
# <name>@korov-dev keys that are true in <ProjectPath>\.claude\settings.json enabledPlugins, each with its
# Get-PluginInfo from the plugin folder next to <DevKitDir> (plugins\<name>). Returns name -> info, only for
# plugins whose version can be read; empty when none of them exists.
function Get-LeadExtensions([string]$ProjectPath, [string]$DevKitDir) {
    $found = [ordered]@{}
    $root = Split-Path -Parent ([IO.Path]::GetFullPath($DevKitDir).TrimEnd('\'))
    $names = @(Get-UserScopePlugins)
    foreach ($n in (Get-EnabledKitPlugins (Join-Path $ProjectPath '.claude\settings.json'))) {
        if ($names -cnotcontains $n) { $names += $n }
    }
    foreach ($n in ($names | Sort-Object)) {
        $info = Get-PluginInfo (Join-Path $root $n)
        if ($info) { $found[$n] = $info }
    }
    return $found
}

# What changed in the extensions since a lead process started. $Stored: name -> version the process
# started on, or $null when nothing was stored (an old lead-versions.json entry); $Current: the result of
# Get-LeadExtensions. Returns one @{ Name; From; To } per changed plugin. An extension with no stored version
# (stored before this check existed, or newly enabled) is not a change.
function Get-ExtChangeList($Stored, $Current) {
    if ($null -eq $Stored) { return @() }
    $out = @()
    foreach ($n in $Current.Keys) {
        if ($Stored.ContainsKey($n) -and [string]$Stored[$n] -cne $Current[$n].Version) {
            $out += @{ Name = $n; From = [string]$Stored[$n]; To = $Current[$n].Version }
        }
    }
    return $out
}

# The same as lines like "<name> 0.1.0 -> 0.2.0".
function Get-ExtChanges($Stored, $Current) {
    return @(Get-ExtChangeList $Stored $Current | ForEach-Object { "$($_.Name) $($_.From) -> $($_.To)" })
}

# The plugin that fills the slot $Slot, the way dev-kit's scripts/slot_plugin.py finds it: the first sibling plugin
# folder (the repository layout plugins\*, then the newest version folder of each plugin in the cache layout
# <marketplace>\<plugin>\<version>; this plugin skipped) whose slots.md table (| Slot | Skill | Command | Data |) has a
# row for $Slot. Returns @{ Dir; Name; Command; Data } (Name from .claude-plugin\plugin.json, else the folder name;
# Command and Data are the cells, '-' for none), or $null when no plugin fills it.
function Get-SlotPlugin([string]$Slot) {
    $plugin = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..')).TrimEnd('\')
    $parent = Split-Path -Parent $plugin
    $folders = @(Get-ChildItem -LiteralPath $parent -Directory -ErrorAction SilentlyContinue | Sort-Object Name |
        Where-Object { $_.FullName.TrimEnd('\') -ne $plugin } | ForEach-Object { $_.FullName })
    $market = Split-Path -Parent $parent
    if ($market) {
        foreach ($other in (Get-ChildItem -LiteralPath $market -Directory -ErrorAction SilentlyContinue | Sort-Object Name)) {
            if ($other.FullName.TrimEnd('\') -eq $parent) { continue }
            $newest = Get-ChildItem -LiteralPath $other.FullName -Directory -ErrorAction SilentlyContinue |
                Where-Object { Test-Path -LiteralPath (Join-Path $_.FullName 'slots.md') } |
                Sort-Object { (Get-Item -LiteralPath (Join-Path $_.FullName 'slots.md')).LastWriteTimeUtc } | Select-Object -Last 1
            if ($newest) { $folders += $newest.FullName }
        }
    }
    foreach ($dir in $folders) {
        $f = Join-Path $dir 'slots.md'
        if (-not (Test-Path -LiteralPath $f)) { continue }
        try { $lines = @(Get-Content -Encoding UTF8 -LiteralPath $f -ErrorAction Stop | Where-Object { $_.TrimStart().StartsWith('|') }) }
        catch { continue }
        if ($lines.Count -lt 3) { continue }
        $head = @($lines[0].Trim().Trim('|').Split('|') | ForEach-Object { $_.Trim() })
        if ($head[0] -cne 'Slot' -or $head[1] -cne 'Skill') { continue }
        foreach ($line in $lines[2..($lines.Count - 1)]) {
            $c = @($line.Trim().Trim('|').Split('|') | ForEach-Object { $_.Trim() }) + @('-', '-', '-', '-')
            if ($c[0] -cne $Slot) { continue }
            return @{ Dir = $dir; Name = (Get-PluginName $dir); Command = $c[2].Trim('`'); Data = $c[3] }
        }
    }
    return $null
}

# The name of the plugin in the folder $Dir (.claude-plugin\plugin.json), else the folder name.
function Get-PluginName([string]$Dir) {
    try {
        $n = [string](Get-Content -Raw -Encoding UTF8 -LiteralPath (Join-Path $Dir '.claude-plugin\plugin.json') -ErrorAction Stop | ConvertFrom-Json).name
        if ($n) { return $n }
    } catch { }
    return (Split-Path -Leaf $Dir.TrimEnd('\'))
}

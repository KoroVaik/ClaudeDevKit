# Merge checks for plugin files

Part of the `dev-kit:project-lead` skill, read when its pointer in `SKILL.md` says. `${CLAUDE_PLUGIN_ROOT}` is
the dev-kit plugin folder, two folders above this file. A section named in quotes is in this file or in the
skill's `SKILL.md`.

## Release numbers

In ClaudeDevKit, before main is merged into the branch, the Lead runs `python -I -X utf8 tools/release-number.py` in the branch's worktree and commits what it renumbers; in that merge a conflict only in a plugin's version line (`plugin.json`, keep the branch's higher number) or in `releases.json` (keep both marks) is resolved, not sent back, and the Lead never sends «version is taken». Why: retro, 2026-12-10: three such pings in one day.

## Deleted or renamed files

Before the merge the Lead lists the files the branch deletes or renames (`D` and `R` lines of
`git diff --name-status -M main...c/<slug>`). If one is a hook script, a `bin` command or a plugin folder of a plugin
that loads from this checkout and the branch keeps no stub at its old path (removing an old stub is fine once `claude agents --json` lists no session
started before the release that added it), the Lead does not merge and sends the
branch back («ВКАЗІВКА - keep a stub at the old path»): running sessions still call the old path, and a missing hook
file blocks their tool calls (`plugins/dev-kit/claude-facts.md`, "A running session keeps its plugins' hook paths; a missing
hook file blocks tool calls").
Why: the merge of one plugin folder into another (a rename) blocked every session on the PC.

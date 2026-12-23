# A letter sent from another folder reaches its session

Status: defect, to build.

From «L: Job», 2026-12-23 19:34: «Retro: Job» ran `dev-kit-sessions mail send --to "L: Job"` from its temp folder
(`~/.claude/jobs/<id>/tmp`) at 16:11; the command said «mail sent», exit 0, but the letter 20261223151149-e614 lay in
`~/.claude/dev-kit/.claude-64e052d4e6/mail/`. `L: Job` never got it; its ГОТОВО was found by hand at 19:34.

## Cause (checked by the Lead)

- `mail send` takes the store folder from the current folder (`--project`, default `.`). `~/.claude` is a git repository of
  its own, so the letter goes to a project no watcher serves.
- That folder holds 8 letters since 2026-12-07 (to L: ClaudeDevKit, L: Zhratva and L: Job, three of them ГОТОВО of a Manager
  or a retro, one ПИТАННЯ), all never delivered. It also holds `handoff.json` and `handoff-54cde1f3-....json`: other commands
  that write state may have the same fault (`in_claude_folder` in `sessions.py` already guards some).

## Success

- A letter sent from any folder lands in the store of the receiver's project (by the receiver's session id or folder), so
  its watcher brings it; when that project cannot be told, the command refuses with an error and a non-zero exit, never
  «mail sent».
- Every other `dev-kit-sessions` command that writes project state is checked for the same fault, `handoff save` and the
  progress clock first; each finds the right project or refuses.
- A letter to the Lead sent from a worktree, from the main checkout and with `--project` works as today.
- Tests hold a send from `~/.claude/jobs/<id>/tmp` (throwaway folders only).
- The 7 old letters (not Job's: handled): read each, look whether its matter was settled since; the open ones are listed in the task
  file for the Lead. Move or delete nothing there.

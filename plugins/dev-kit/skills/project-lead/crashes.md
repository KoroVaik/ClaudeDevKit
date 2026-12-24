# A Manager that ended without its done report

Part of the `dev-kit:project-lead` skill, read when its pointer in `SKILL.md` says. `${CLAUDE_PLUGIN_ROOT}` is
the dev-kit plugin folder, two folders above this file. A section named in quotes is in this file or in the
skill's `SKILL.md`.

## A `gone` line with no done report

On a `gone: <name> | <id> | <state>` line of a Manager that sent no "done" report, find its job (`~/.claude/jobs/*/state.json` whose `sessionId` or `resumeSessionId` is the id; the folder
name is the job's short id): when `claude agents --json` shows that short id with a `pid`, the event is false -
leave the record as it is (no `end`, `add` or `rekey`), write no crash line and add a plugin backlog entry unless one
exists. With no such job or no `pid` it crashed or quit: run `dev-kit-sessions end --id <id> --status stopped`, tell the owner at once (`стоїть, сесія впала`
and the Lead's restart question, see "Message templates"). Recommend a fresh Manager in the same worktree,
same name and flags, whose
first prompt adds: "a previous Manager left unfinished work here; read `git status`, `git log main..` and
the task file first". Register it with `--predecessor <old id> --reason fresh` (given in the start command itself, in place of `--reason new`) and retire the old one ("Acceptance and merge", the paragraph «A Manager replaced by a fresh one»).

A Manager that ended during a stop of the Lead (a restart or a move) arrives as a `gone` event line; before the crash
line the Lead checks its task file and branch for a finished result, since its "done" report may have failed.

## A Manager with no process

A Manager still in the session list but with no process (Claude Code closed it, or it crashed) is reported
`gone` only after 5 minutes: meanwhile the Watcher brings it back with `claude respawn`; while it waits for free
memory no `gone` line comes at all. Such a `gone` means that failed; handle it as above. `dev-kit-sessions state` shows it as `closed` meanwhile.
The Lead never ends a Manager on `state` or `claude agents --json` alone, at a start after a PC
reboot too: only the `gone:` event line ends it, since an ended record is not respawned. Why: owner,
2026-11-25 (`docs/features/start-leads-at-logon-and-heal-them.md` of the plugin repo): after a reboot a fresh Lead ended two Manager sessions
the watcher would have brought back.

# False `gone` for a moved Manager

Status: code built (2026-12-02), ready to merge; the rule edit (a)/(b) below waits for the owner.

Spend: <0.1% of the weekly limit, estimate; API: 0 USD.

## Task

BACKLOG entry «False `gone` for a moved Manager after the session list switches ids» (found by the Lead on 2026-11-30, three false `gone` events). A live Manager that moved itself must not be reported `gone`, whichever of its two ids `claude agents --json` shows.

## Review (reviewer, 2026-12-02, places to check first)

- `plugins/dev-kit/scripts/sessions.py:726-729` `agent_entries` matches only `sessionId` or `id`; `gone_sessions` (`:1137-1147`), `check`, `watch`, `is_closed`, `after_grace` depend on it.
- After a move the job's state.json keeps `sessionId` (old) and `resumeSessionId` (new); the list shows one of them (`claude-facts.md:225`).
- `plugins/pult/scripts/watch-servers.ps1:641-642` (`Invoke-TaskHeal`) has the same two-field match; `:2100-2102` rekeys to whichever id the list shows.
- Pattern to copy: `plugins/pult/scripts/resume-lib.ps1:161-181` (`Get-SessionEntries`, `Get-JobSessionIds`).
- Not checked: whether the job's state file is still on disk after the move.

## Success criterion

A test with a fake jobs folder and a list entry carrying the other id reports no `gone`, and a really ended session is still reported `gone`. The BACKLOG entry is removed.

## Hand edit of the registry (Lead, 2026-11-30)

`dev-kit-sessions add` refused 54cde1f3 (already registered), so the Lead rewrote the project's sessions.json by script, without the tool's lock: 54cde1f3 back to active, 92c722d7 to replaced. Later 54cde1f3 was ended as stopped and stands as predecessor of 674e91d2. Do not read these records as the tool's own behaviour.

## Reviewer's result on the Lead's mistake (2026-12-02)

The job state is on disk after the move: `C:/Users/korov/.claude/jobs/92c722d7/state.json` holds `sessionId` 92c722d7 and `resumeSessionId` 54cde1f3.

Rule edit proposed, waits for the owner's yes (PROGRESS.md "Open questions"), in `plugins/dev-kit/skills/project-lead/SKILL.md`:

(a) "Wake-up", the `gone:` line, replace "Otherwise it crashed or quit: run" with: Otherwise find its job (`~/.claude/jobs/*/state.json` whose `sessionId` or `resumeSessionId` is the id; the folder name is the job's short id): when `claude agents --json` shows that short id with a `pid`, the event is false - leave the record as it is (no `end`, `add` or `rekey`), write no crash line and add a plugin backlog entry unless one exists. With no such job or no `pid` it crashed or quit: run

(b) "Start a Manager", after "The registry, not the session list, is the Lead's source ...": Only `dev-kit-sessions` changes the registry, never a script or hand edit of `sessions.json` (it skips the tool's checks). When the tool refuses, change nothing and tell the owner in one line what it refused; `--predecessor` names another session, never a second id of the same job. Why: on 2026-11-30 a Lead rewrote `sessions.json` by script after two false `gone` events.

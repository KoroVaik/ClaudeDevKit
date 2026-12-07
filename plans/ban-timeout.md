# Ban the timeout utility in agent shell commands

Status: started 2026-12-07 by the Lead (defect).

## What happened

On 2026-12-07 a `dev-kit:coder` helper of L: ClaudeDevKit ran, in Git Bash,
`timeout 170 python -I -X utf8 tools/lint.py ...; timeout 170 python -I -X utf8 -m unittest discover tools/tests`.
The test run hit the 170 s limit at 12:20:20Z (no unittest output). Within 10 s the Claude Code background
service (daemon, pid 16984) died with no log line, and every background session on the PC died with it
(`~/.claude/daemon.log` line 5192 is its last line; line 5198 «bg adopt: adopted=0 respawned=0 dead=7»;
`~/.claude/pc-kit/logs/servers.log` DOWN lines at 13:20:48-49 local; `~/PCLogs/pc-2026-12-07.csv`: claude RAM
3.3 GB -> 1.7 GB between 13:20:19 and 13:20:29). No Windows event, no kill command in any transcript.
The same helper later started the same `timeout 170 ... unittest discover` again; the Lead killed only the python
child before the limit, and the service survived. Cause is likely, not proven: GNU `timeout` (Git Bash) on expiry
signals its process group, which on Windows may reach the Claude service tree. Do not reproduce it on the live PC.

## Task

- Add a guard to dev-kit's known shell-traps hook (docs/features/stop-the-known-windows-shell-traps.md and its hook)
  that refuses a Bash or PowerShell command running the `timeout` utility (`timeout N cmd`, `timeout.exe`, also after
  `&&`, `;`, `|`), with a message: use the Bash tool's own timeout parameter instead. Do not block `Start-Sleep`
  or the word timeout inside strings or flags (e.g. `--timeout 30`, `-TimeoutSec`).
- Add the trap to the feature doc and to claude-facts via the `dev-kit:facts-keeper` (as an unverified-cause fact
  with the evidence above).
- Check that no repo script or rule tells agents to use `timeout` (grep; fix any).
- Tests for the hook rule (only the touched test modules; never wrap them in `timeout`).
- Bump dev-kit with a routine-or-critical mark per `.claude/dev-kit.md` (it protects every session: likely critical).

Success: a Bash call `timeout 5 python -c 1` from a session is refused with that message; `--timeout 5` passes.

## Done (Manager, 2026-12-07)

- Hook: `plugins/dev-kit/hooks/windows-traps.py` trap (e): `TIMEOUT` (Bash, on the masked command, command position
  incl. `env`/`sudo`/`VAR=x` prefixes, a path, `.exe`) and `PS_TIMEOUT` (PowerShell, as `PS_BIN`, not a hashtable key).
  Reason prefix `Windows trap: ` (not docs/tools.md: the rule is not there). Checked: hook stdin `timeout 5 python -c 1`
  -> deny naming "Bash tool its own timeout parameter"; `python -c 1 --timeout 5` -> only the utf8 fix.
- Tests: `tools/tests/test_windows_traps.py` (Bash, PowerShell, hook-level); the old `timeout 900 python` fix case
  removed (now refused). Lint 0 errors; test_windows_traps and test_long_commands OK.
- Rule that caused it: `plugins/dev-kit/agents/coder.md` told coders to run every command as `timeout 170 <command>`;
  now the Bash tool's `timeout` parameter only, a run moved to the background goes to the caller's checks.
- Grep: no other repo rule or script tells agents to use `timeout` (test inputs in test_long_commands,
  test_message_form, test_records_transcripts are other hooks' data, kept).
- Facts: `plugins/dev-kit/claude-facts.md`, "The `timeout` utility's expiry may kill every Claude session on Windows"
  (status doubtful, re-check owner-only).
- Docs: feature doc rule + criteria, `docs/tech/hooks.md`. dev-kit 0.1.200, critical mark.

## Open for the Lead

- Owner's global `CLAUDE.md`, "Never block the conversation while waiting": "Give every background command a hard
  time limit ... inside the command itself" is what agents do with `timeout N`. The hook now refuses that, so the rule
  and the hook clash. Proposed rewording (global rule: Lead and owner decide): "Give every background command a hard
  time limit of about twice that estimate, kept by you, never by the `timeout` utility (it likely killed every session,
  2026-12-07): when it passes with no result, check the process and its output, then kill it or tell the owner."

Spend: ~0.2% of the weekly limit, estimate; API: 0 USD

Review (rules-kit:rule-reviewer, sonnet): fixed the PowerShell false refusal of `--grep=timeout` (an `=` counts only
as an assignment), the stale "GNU timeout passes" line in `docs/features/run-long-commands-in-the-background.md`, a
stale comment and the hooks.md wording. Left by choice, below the report bar: `bash -c 'timeout ...'`, `cmd /c timeout`,
`nice`/`setsid timeout` are not caught (narrow hook, as the other traps); `timeout /t` (Windows' own wait) is refused
too, as the task named `timeout.exe`; rare false refusal of a plain word after `do`/`if` (`grep do timeout f`), inherited
from the python pattern.

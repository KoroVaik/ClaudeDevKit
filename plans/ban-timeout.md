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

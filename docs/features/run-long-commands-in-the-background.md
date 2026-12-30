# Run long commands in the background

Epic: [Run a task through the process](../epics/run-a-task.md)

## Purpose
A long command run in the foreground holds the session: the owner cannot talk to it until the command ends. Agent-kit's
rules already say a wait over about a minute runs in the background, but a text rule did not stop
it (Zhratva, 2026-11-05: a store repair ran in the foreground). Now a known long command run in the foreground is
refused before it runs, with the fix named, so the agent runs it again in the background.
The fix names the background run and says the agent keeps the time limit itself, never with the `timeout` utility
(agent-kit's rule «Background commands»; Why: 2026-12-10, the old fix asked for a limit «inside the command», which
led agents to the refused `timeout` utility).

## Rules
Why: owner «+», 2026-11-23: an agent must not be able to take the chat with a long command. A hook in agent-kit, not
the owner's own settings, so it reaches every project.

### Known long commands
- A wait of 60 seconds or more: `sleep`, `Start-Sleep`, `timeout /t`. The waits of one command are added up, so
  `sleep 30; sleep 30` counts as 60.
- A command the project lists in its profile `.claude/dev-kit.md`, section `## long commands`, as a row
  `` | `<Python regex>` | <why> | ``. The why is shown in the refusal. A row with a broken regex is skipped.
  Example: `` | `court\.py\s+(repair|check)-all` | the whole-store court runs for minutes | ``.
- A command listed the same way (a regex and a why) in the setting `long_commands` of `agent-kit.json`, the user's or
  the project's.
- Exception to the 60-second limit: a wait of any length in one command with a read of a background task's output
  file (`tasks/<id>.output`), such as `sleep 20; tail tasks/b1x.output`. It is a poll in short pauses; the refusal says
  to end the turn and wait for the task's notification, or to watch a condition with Monitor. Why: retro of
  ClaudeDevKit, 2026-12-17 (item agent-kit/sleep-poll-under-limit): sessions waited with short pauses under the limit.
- A foreground command that only waits, of any length: `sleep 20`, `sleep 15; echo ok`, `Start-Sleep 5`,
  `echo waiting`. The refusal names the ways out: the notification, Monitor, the pause in one command with its check, a
  background timer. Why: retro of 2026-12-18, second try of the same item: sessions went on polling with bare sleeps.

### What passes
- The same command with `run_in_background: true`.
- A wait under 60 seconds in one command with other work (`sleep 5; git status`), a wait written inside text (a quoted string, a heredoc body such as a commit message)
  and GNU `timeout N <command>`, which is a time limit, not a wait. On Windows another hook refuses the `timeout`
  utility, `timeout /t` included, or moves a leading one into the tool's own time limit
  ([Stop the known Windows shell traps](stop-the-known-windows-shell-traps.md)).

### Both shells
The hook is on the Bash and the PowerShell tools, on every system.
Claude Code itself already blocks a lone long `sleep` or `Start-Sleep` ([Claude facts](../../plugins/dev-kit/claude-facts.md),
"Claude Code blocks a lone long `sleep`"); the hook adds a wait inside a longer
command (`echo start; sleep 70; echo end`) and the project's own list.

### A coder helper runs only short checks
`dev-kit:coder` runs a test or build only in the foreground with a 170-second limit; a longer one it lists for its
caller to run. Why: retro of ClaudeDevKit, 2026-12-02: «кодер не може чекати довгий тест (немає Monitor, sleep
заблоковано)»; the host moves a run over 180 seconds to the background, and a rule line telling the coder to wait was
rejected.

### The time told for a wait
The time told for a wait is the median of past runs of the same kind in that project, given by a hook before a
background launch, so a helper's launch line comes after the call; with no past run it is a plain guess with no padding. The hard
stop limit is never told.
Measured in Zhratva, 2026-12-24 to 30: 49 of 75 helper waits over a minute (65%) were told within 2 times of the real time, 22 too long,
4 too short. Accepted as it is on 2026-12-31: eight other ways to compute the hint were no better, and always repeating it makes more waits too short.

How the long commands hook works: [hooks](../tech/hooks.md).

## Acceptance criteria
- `sleep 120` in a foreground Bash call: refused; the reason says to run it with `run_in_background`.
- `sleep 120` with `run_in_background: true`: runs.
- `Start-Sleep -Seconds 120` in a foreground PowerShell call: refused.
- A command matching a row of the project's `## long commands`: refused, the reason is the row's why.
- `sleep 20; tail tasks/b1x.output` in a foreground call: refused; the reason names the task notification.
- `sleep 15; echo ok` in a foreground call: refused; with `run_in_background: true`: runs.
- `sleep 5; git status`, `echo "sleep 120"` and a commit message with `sleep 120` in a heredoc: run.

## Built in
- `plugins/agent-kit/hooks/long-commands.py`
- `plugins/agent-kit/hooks/noop-commands.py`
- `plugins/agent-kit/hooks/hooks.json`
- `tools/tests/test_long_commands.py`

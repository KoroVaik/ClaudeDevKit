# The Lead keeps running

Epic: [Work through a project lead](../epics/work-through-a-project-lead.md)

## Purpose
The Lead (the project lead) stays alive and warm without costing you attention: it wakes only when something needs it,
no report is lost while it restarts, and it moves itself to a fresh session when its context fills up. The Lead's other
rules: [Hand work to the project lead](hand-work-to-the-project-lead.md).

## Rules
### The Lead wakes only when needed
The Lead wakes only on a task session's report, your message, or a message from the Pult watcher when a session
ends, writes the line "Роботу завершено", stops on the usage limit, waits 20 minutes or passes a third of its
context, or when a plugin update or the Lead's own move waits for a safe point to restart the Lead; the Lead keeps no watcher of its own. While
a task session (not one you started) works and the Lead has been silent 50 minutes, the Pult watcher pings the Lead; the Lead
then shows its short status.
Why: owner, 2026-11-20: the Lead and Pult were woken every 2 hours only to re-arm a watcher
([measured](../findings/idle-wake-cost.md); [Claude facts](../../plugins/dev-kit/claude-facts.md), "The host kills a
background Bash run after 2 hours"); the ping keeps the Lead's cache warm, since the Lead's next task report would otherwise find
it cold ([Claude facts](../../plugins/dev-kit/claude-facts.md), "A main session's prompt cache lives about one hour").

### A report sent while the Lead restarts
A report a task session sends while the Lead restarts (about 10 seconds) is not lost: the session sends it
again by itself about a minute later, up to three times, then before its next message to the Lead or when the Lead
next writes to it. Task sessions
get no warning before a restart and the Lead sends them nothing after it.
Why: owner, 2026-11-23 (talk on telling task sessions about a Lead restart): a warning misses the silent restart
and costs the Lead and every task session a turn. Your own message typed during a restart is not lost (owner,
2026-11-23: «не губиться, я перевіряв»).

### The Lead moves itself to a fresh session
When the Lead's own context is a third full, the Lead saves its notes and the Pult watcher moves it to a fresh context, the
way a plugin update restarts it: no question to you and no phone push. When you and the Lead are quiet, it happens
silently; when the Lead is in a talk with you, it writes «⚠ ЧЕРЕЗ 30 СЕК БУДЕ ПЕРЕЗАВАНТАЖЕННЯ (СВІЖИЙ КОНТЕКСТ)» at a
safe point and is moved 30 seconds later. While you keep writing, the move waits. «перезапускай» moves it at
any time ([the wait](start-leads-at-logon-and-heal-them.md)); you type nothing else. It stays the same session
in the phone app. If a move breaks off halfway (it hangs or fails), the watcher stops the Lead once more and starts
a fresh Lead with its saved notes, so it never stays running with an empty context; a Lead found down with saved
notes is brought back the same way.
Why: owner, 2026-11-23: the restart question and the push of a new session were noise; a move is a stop and a
resume with `/clear` in the same session, so no new session and no push ([Claude facts](../../plugins/dev-kit/claude-facts.md)).

A plugin update that renames things (a session prefix, a role, a command, a message format) restarts the Lead the
same way, with a clean context, so it forgets the old names: it writes «⚠ ЧЕРЕЗ 30 СЕК БУДЕ ПЕРЕЗАВАНТАЖЕННЯ
(ОНОВЛЕННЯ ІНСТРУМЕНТІВ)» and is moved 30 seconds later. Small fixes keep the Lead's conversation, as before. The
plugin itself tells which update needs it: the agent that releases it marks it. If the clean move fails, the Lead
is restarted the old way.
Why: owner, 2026-11-26: after an update renamed the session
prefixes, a resumed Lead still used the old ones; small fixes come all the time and must not start a Lead from scratch.
Weak spot accepted: a forgotten mark gives the plain restart. The move limit stays a third (owner «Так», 2026-11-26):
the Lead mixed up names at about a fifth of its context, so a lower limit would not have helped.

## Acceptance criteria
- A task session reports while the Lead restarts: the report is not lost; the session sends it again by itself.
- The Lead's context is a third full: it moves to a fresh session with no question to you and no push; in a talk with you it warns 30 seconds ahead.
- Nothing needs the Lead for a long time: the Lead is not woken, except by the watcher's ping after 50 minutes of silence while a task session works.
- A plugin update renames a session prefix: the restarted Lead starts its next session with the new prefix; after a small fix the Lead keeps its conversation.

## Built in
- `plugins/dev-kit/skills/project-lead/SKILL.md`
- `plugins/pult/scripts/watch-servers.ps1`
- `plugins/pult/scripts/restart-leads.ps1`
- `tools/tests/test_watch_servers_restart.py`

## Open
- [ ] Defect: a send to the Lead that errors but was delivered may reach it twice, since the sender retries;
  `plugins/dev-kit/skills/manager/SKILL.md`, "A task from the project lead".
- [ ] Defect: `test_clear_turn_that_does_not_end_in_time_falls_back_and_stops_the_session_first` recorded only the
  first fake `claude` call once under full-suite load, cause not checked; `tools/tests/` (`test_watch_servers_move`).

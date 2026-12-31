# The Lead keeps running

Epic: [Work through a project lead](../epics/work-through-a-project-lead.md)

## Purpose
The Lead (the project lead) stays alive and warm without costing you attention: it wakes only when something needs it,
no report is lost while it restarts, and it moves itself by a custom compact when its context fills up. The Lead's other
rules: [Hand work to the project lead](hand-work-to-the-project-lead.md).

## Rules
### The Lead wakes only when needed
The Lead wakes only on a task session's report, your message, or a message from the watcher when a session
ends, writes the line «**Готово:** роботу завершено», stops on the usage limit, waits on a push of the reminder schedule
([Push fewer times](fewer-pushes.md)), or is overdue with its progress report and shows no activity, or missed it three times in a row
([Time left on each running task](task-time-left.md)); on a notice that a usage limit is near or back ([Wind down work near a
usage limit](wind-down-at-weekly-limit.md)), a due retro or its critical finding, a scheduled wake that failed, a finding of a script the project scheduled for the Lead, a session's move that failed or waits 15 minutes, or a
push the Watcher or a session asks it to send; or when a
plugin update or the Lead's own move waits for a safe point to restart the Lead. The Lead keeps no watcher of its own. A
Lead silent 50 minutes, also while a task session works, gets one кастомний компакт when its conversation grew since its
last one and holds at least [150 thousand tokens](catch-wasted-work.md): it writes its handoff and is [paused](catch-wasted-work.md) until your message, a letter or an event; otherwise it is left alone, since a small context costs little to read again.
A letter the Lead already read itself does not hold this back. Why: retro, 2026-12-23: read letters stayed in the
watcher's queue from 2026-12-13 on, so the Lead was not compacted in long pauses and its whole context was paid for again.
Why: owner, 2026-11-20: the Lead and PC Service were woken every 2 hours only to re-arm a watcher
([measured](../findings/idle-wake-cost.md); [Claude facts](../../plugins/dev-kit/claude-facts.md), "The host kills a
background Bash run after 2 hours"). An hourly keep-warm ping held the Lead's cache warm until 2026-12-04; owner, that day
([Messages between sessions through a mailbox](session-mailbox.md)): it filled the chat with no-change lines overnight, and since
the Lead moves itself at the limit of its context, one move costs less than a ping every hour
([Claude facts](../../plugins/dev-kit/claude-facts.md), "A main session's prompt cache lives about one hour").
What "grew" means: [Catch wasted work](catch-wasted-work.md), «Moving by a custom compact». Why: owner, 2026-11-30, «Ну окей» to that rule (a flat 100k floor would never skip, since a fresh Lead is
about 120k); the purpose kept: a move while the cache is warm makes a later cold wake cheap.

### A report sent while the Lead restarts
A report a task session sends while the Lead restarts (about 10 seconds) is not lost: the session sends it
again by itself about a minute later, up to three times, then before its next message to the Lead or when the Lead
next writes to it. Task sessions
get no warning before a restart and the Lead sends them nothing after it.
Why: owner, 2026-11-23 (talk on telling task sessions about a Lead restart): a warning misses the silent restart
and costs the Lead and every task session a turn. Your own message typed during a restart is not lost (owner,
2026-11-23: «не губиться, я перевіряв»).

### The Lead moves itself by a custom compact
When the Lead's own context is a third full (40% after a heavy reload: [Catch wasted work](catch-wasted-work.md), «Moving by a custom compact»), the watcher tells it so (again after 10% of the window more) and the Lead saves its notes and the watcher moves it by a custom compact, the
way a plugin update restarts it: no question to you and no phone push. When you and the Lead are quiet, it happens
silently; when the Lead is in a talk with you, it writes «Компакт: 345 тис. токенів (30 с)», the size of its context now, at a
safe point and is moved 30 seconds later. While you keep writing, the move waits. «перезапускай» moves it at
any time ([what "quiet" means](start-leads-at-logon-and-heal-them.md), «A lead on an old version is restarted when the update allows»); you type nothing else. It stays the same session
in the phone app. If a move breaks off halfway (it hangs or fails), the watcher stops the Lead once more and starts
a fresh Lead with its saved notes, so it never stays running with an empty context. A move that hangs is cut after 10 minutes. A fresh Lead started in place of a
failed resume gives one push. A failed move itself is only logged; you get a push when the Lead does not come back, or
when it may be running with an empty context. A Lead found down with saved
notes is brought back the same way, but a [paused](catch-wasted-work.md) one comes back in its old chat and stays paused. A server or watcher the Lead keeps running in the background does not hold its move
([why](catch-wasted-work.md)).
Why: owner «так», 2026-11-23, to moving a long session at a third instead of half: «менше витрат на довгі сесії»; owner,
2026-11-23: the restart question and the push of a new session were noise; a move is a stop and a
resume with `/clear` in the same session, so no new session and no push ([Claude facts](../../plugins/dev-kit/claude-facts.md)).

A plugin update that renames things (a session prefix, a role, a command, a message format) restarts the Lead the
same way, with a clean context, so it forgets the old names: it writes «Перезапуск: оновлення
(30 с)» and is moved 30 seconds later. Small fixes keep the Lead's conversation, as before. The
plugin itself tells which update needs it: the agent that releases it marks it. If the clean move fails, the Lead
is restarted the old way.
Why: owner, 2026-11-26: after an update renamed the session
prefixes, a resumed Lead still used the old ones; small fixes come all the time and must not start a Lead from scratch.
Weak spot accepted: a forgotten mark gives the plain restart. The move limit is not lowered (owner «Так», 2026-11-26):
the Lead mixed up names at about a fifth of its context, so a lower limit would not have helped.

## Acceptance criteria
- A task session reports while the Lead restarts: the report is not lost; the session sends it again by itself; a repeat that does reach the Lead twice is handled once.
- The Lead's context reaches its limit: it moves by a custom compact with no question to you and no push; in a talk with you it warns 30 seconds ahead, with the size of its context.
- Nothing needs the Lead for a long time: 50 minutes after its own last work (a message held back meanwhile does not restart the count) it gets at most one кастомний компакт per stretch of growth (none under 150 thousand tokens), which starts only with the next message, letter or event; never an hourly ping, also while a task session works.
- A plugin update renames a session prefix: the restarted Lead starts its next session with the new prefix; after a small fix the Lead keeps its conversation.

## Built in
- `plugins/dev-kit/skills/project-lead/SKILL.md`, `plugins/dev-kit/skills/project-lead/restarts.md`
- `plugins/pc-kit/scripts/watch-servers.ps1`
- `plugins/pc-kit/scripts/restart-leads.ps1`
- `tools/tests/test_watch_servers_restart.py`

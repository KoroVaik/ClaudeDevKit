# Start leads at logon and heal them

Epic: [Run all projects from the phone](../epics/run-all-projects-from-the-phone.md)

## Purpose
The project leads and the Remote Control server are up whenever you sit down or pick up the phone, and a
dead one comes back without you. The mechanics (the start shortcut, the project list, the watcher's
checks, log lines and files): [the plugin README](../../plugins/pc-kit/README.md).

## Rules
### Leads are up at Windows logon
At Windows logon each project's lead and the Remote Control server are started; you do not start them.

### A dead lead comes back
A lead that runs counts as running whatever mark stands before its name ([Session titles show open questions](session-titles-show-state.md)),
so no second one is started beside it.
A lead or server that is down is brought back within seconds of the check that sees it, at most 3 tries an hour, then
the watcher gives up until that lead or server is seen up again (not after a close on low memory: «A session Claude closed comes back once memory allows»). A task session a project lead registered,
closed by Claude Code and not stopped on purpose, comes back too, as fast and with the same
limit of 3 tries an hour. A lead whose project has no hard-ban lines on main is not brought back: it is
blocked, not broken. A try that hangs is cut after 5 minutes and counts as a failed try; then the watcher goes
on with its other checks.
Why: owner «так», 2026-11-23: a hung heal, handoff move or lead restart stalled the whole watcher loop. A task
session found with no process stays `closed`, not `gone`, for 5 minutes, and longer while the watcher still means to bring it back. Why:
owner «Так», 2026-11-25: after a PC reboot a fresh Lead ended two task sessions instead of letting them come back.

A session brought back normally runs no turn of its own (a lead with updated plugins or saved notes has work to do); during
your full stop only PC Service, the sessions you keep and the ones you talk with come back: [Stop everything automatic](stop-everything-automatic.md).

### PC Service starts a lead the watcher did not bring back
When the watcher gave up on a lead, or a lead is still down after 15 minutes when you write to PC Service, PC Service starts it itself once no
session is busy, and only then tells you the result; it does not ask. Not during your full stop, not while the lead waits for free memory, not for a lead you asked
to have stopped, and not for one with no hard-ban lines.
Why: owner «Так.», 2026-12-23: on 2026-12-15 it asked «Увімкнути ліди?» several times («Звичайно!!!!!»).

### A dead watcher comes back
A watcher that is gone is started again within 5 minutes by a Windows scheduled task, with a line in the log
(WATCH-REVIVED); one that runs but gave no sign of life for 10 minutes is logged once as silent, not stopped. It gives
one every round, so a quiet one is never logged.
A run the watcher cuts on its time limit takes only its own child processes with it, never the watcher.
Why: 2026-12-11: the watcher died with no log line and a finished task waited
46 minutes for its Lead.

### A session stopped by the usage limit goes on after the reset
A lead or task session that stopped on the 5-hour or weekly limit gets one short «go on» message from the
watcher about 3 minutes after the limit resets (at once when the reset time is unknown), and carries on its
task with no message from you. A send the account still refuses counts no try and goes again 15 minutes later;
a message not taken goes again, at most 3 sends per session, also when the session hits the limit again. The
watcher gives up after those 3 sends or 12 hours after the reset with no luck. Its lead hears of the stop only
on that give-up; then the lead's status shows `стоїть, скінчився ліміт`. Why: owner, 2026-11-23: sessions waited after the reset
until he wrote to them.

### A session stopped by a Claude error is asked to go on, then you hear of it
Any live session (a lead, a task session, PC Service, one you started) that stopped on an error of Claude other than the
usage limit gets one message from the watcher 2 minutes later: which error cut it, and to finish what was cut. When
the turn after it ends with an error again, or the session does not take the message, you get one phone push with its name and
the error; several waiting stops share one push. There is one message and one push per stop, until a turn ends without
an error. A session still working is left alone. While Claude itself is down the message is tried again every 15 minutes for up to 12 hours,
and the push is asked for after three failed tries. A session with no name, or with a name another live session has too, gets only the push. Why: owner, 2026-12-19: nobody noticed such
a stop, and a session without you stood silent.

### Work cut by a restart of the PC or a close goes on by itself
A session that comes back with unfinished work gets one message from the watcher about 20 seconds after its start: what cut it, and to go on.
Unfinished means: its turn was cut in the middle, the background command or helper it waited for died with it, or PC Service asked it to
stop for a restart of the PC while it was at work. A session that was done, waits on you, is paused (save for that ask), was interrupted by you or already works again gets no message
and makes no turn. Nor does one whose work was cut more than three days ago: opening an old session starts nothing. Your full stop and a stop on
purpose hold the message back. What you told a session not to start stays so. When the message does not help, you get one push, as after a Claude error. A finished session whose forgotten server died with it may make one short turn.
Why: owner, 2026-12-30: «Після таких хард-стопів, тобто там компер запускається чи клод тушить сесії, то вони не відновлюють самі свою роботу.»

### A phone push a session did not make goes through another session
The watcher counts a push it asked for as done only when the session really made it. A session whose turn ended without the
push is replaced by another one; a session still working on it is waited for, at most 10 minutes. After three turns that ended plainly without the push it is dropped
with a log line, so nothing is woken without end. An event PC Service lost because an
error ended its turn goes to your phone the same way. Why: owner, 2026-12-19: on 2026-12-18 a push about L: Zhratva was
lost with PC Service's stop.

### A lead on an old version is restarted when the update allows
In the saving mode for the weekly limit this waits for your yes or the reset: [Save the weekly limit](save-the-weekly-limit.md), «A new plugin version in the saving mode».
Each dev-kit update is marked critical (agents cannot cope without it) or routine by the agent that makes
it. A routine update reaches a lead once, on a later day, at its first quiet moment: the lead is idle, no task
session of it works, its last message to you is not an open question and you wrote nothing to it for 5 minutes.
A critical update restarts a quiet lead the same day with no warning; a lead in a talk with you first finishes its step,
writes «Перезапуск: оновлення (30 с)» and restarts 30 seconds later; a
message you send in those 30 seconds is answered after the restart. A [paused](catch-wasted-work.md) lead is not
restarted: its move loads the new version. A lead's «ready» older than 10 minutes is
dropped with no restart. A lead on dev-kit before 0.1.78 is restarted only when quiet. Each lead gets one restart
try per version. Any restart takes every waiting
update with it. An update that renames things moves the lead to a clean context instead, with the warning even
when it is quiet ([the Lead keeps running](lead-keeps-running.md), «The Lead moves itself by a custom compact»); a
failed move, or no answer from the lead in 10 minutes, falls back to the plain restart. An update of any other
plugin the lead loads (rules-kit, spend-kit, and web-kit or unity-kit where its project uses them) restarts the lead under the
same routine and critical release rules as dev-kit, by the marks in the plugin's own `releases.json`; an update of pc-kit or
agent-kit restarts no lead. Why: owner, 2026-11-23: updates restarted the leads several times an hour,
in the middle of talks; he asked to tell critical updates apart and hold the rest for the next day, not in the middle
of a talk.

### A lead past the limit of its context moves by a custom compact
When and how a lead moves, and what happens when a move breaks off: [The Lead keeps running](lead-keeps-running.md), «The
Lead moves itself by a custom compact».

### Your own sessions are never touched
The watcher never restarts, moves, closes or brings back the sessions you started yourself, taken-over ones included, save one you ask PC Service to keep. It writes to one only
when it stopped on a Claude error («A session stopped by a Claude error is asked to go on, then you hear of it»).

### A session started for you stays open while it waits
A session you asked PC Service to start, or one another session started with `pc-memory session` and no lead's record, is pinned, so Claude does not close it after 8 hours of waiting for
you. A pin that fails does not stop the start: the start script says it. When memory runs low, Claude may still close a pinned session.
Why: 2026-12-24: the notes session «Ідеї» was closed overnight and the phone said Claude Code did not answer; 2026-12-27: closed again, started
by its lead with no record.

### A session Claude closed comes back once memory allows
Claude closes idle sessions, pinned ones too, when the PC runs low on memory. The watcher brings back leads, the active task
sessions of a lead, the sessions of a project's schedule (between their slots too) and the sessions PC Service started, each with the same conversation and
its line on the phone. All that fit come back in one go, in the order and with the free memory of the one queue
([Share the PC's memory between projects](share-pc-memory-between-projects.md)), so that a return does not make Claude close the others. A session that low memory closes again is tried up to 3 times an hour and never
given up. The log names the programs that hold the most memory; sessions that wait long get one phone push from that queue.
Only missing memory holds a session back: once enough is free, it comes back within seconds. After a PC restart the leads start first, then all
the others at once. One that ended under 20 seconds ago may be moving to a fresh context, so it is looked at again about 10 seconds later.
Why: owner, 2026-12-30: «Або взагалі прибрати ці очікування, бо я сенсу просто ніякого не бачу»: eight sessions waited, one a minute, with 15 GB free.

A session stopped on purpose or removed stays closed (a scheduled one until its next slot); so does a session you talk with that you archived in the
Claude app. One you do not talk with, closed during your full stop, stays closed until the stop ends. One exception: a stop of a session Claude had already closed is not seen; PC Service takes such a session off its list instead. PC Service can also add
a session that already runs to that list.
Why: owner, 2026-12-24: «Ідеї знову потухли», «Все частіше бачу, що сесії відпадають»: Claude closed 13 idle sessions on low memory that day; the watcher
knew only leads and task sessions, and brought several back at once.

### A stop on purpose stays stopped
After you stop the servers on purpose (`stop-servers.ps1`), the watcher brings nothing back until the next
full start. Restarting the leads (`restart-leads.ps1`) pauses the watcher only while the restart runs: the
restart's own start run brings the leads back and lifts the pause; a restart that crashed before that run
lifts no pause, so the watcher lifts it itself at its next check. A lead restart that hangs is cut after 10
minutes, logged, and its pause lifted at once; a lead it had stopped comes back as after a crash. The watcher also restarts nothing while
a full start runs. A lead stopped only with `claude stop` is not a stop on purpose: it comes back; to retire
one project, remove its row from the project list.

### The app shows each lead under its current name
Each start of the leads sets every lead's title in the Claude app (desktop and phone) to its name, so a renamed
lead («P: X» became «L: X») shows the new name; a title that is already right is left. The same holds for the PC
Service server's own session, which the server picks up again at each start and which kept its first name «Pult».
Why: owner, 2026-11-26: «доречі назви лідів лишились старі досі»; the app keeps the title set at the first Remote
Control connect, so a local rename does not reach it ([Claude facts](../../plugins/dev-kit/claude-facts.md)).
Owner, 2026-12-05: the phone still listed «Pult» after the rename to PC Service.

### One PC Service in the phone's list
After the PC was off for more than about 4 hours the server opens a new, empty PC Service, while your old talk stays in the
list. When you write in the old one and wrote nothing in the new one, the old one is PC Service again and the watcher takes
the empty one off the list at its next check. After a restart of the PC the server may bring your talk back and open an empty one beside it: that one
leaves the list about 5 minutes later, unless you wrote in it. One you opened with «+» stays. A PC Service conversation that holds a message of yours is never taken off by a script, and the command that takes
sessions off the list refuses the live PC Service.
Why: owner, 2026-12-23: «Суть в тому що я взагалі не маю на нього увагу звертать»; two entries stood in the list, and the
next messages went to the wrong one.

### pc-kit stays linked to dev-kit
`pc-kit` is its own plugin, but the Watcher and PC Service's rules keep using dev-kit parts (the sessions registry, lead rules, events to
leads); the "no plugin imports another's code" rule of rules-kit and spend-kit does not apply between them.
Why: owner, 2026-11-24 («Discuss:» on separating Pult): a map of every link found no problem you see caused by
the coupling; the cost is only that both plugins are released together. His real problem (not seeing task
sessions) came from how dev-kit started them and was fixed there ([Hand work to the project lead](hand-work-to-the-project-lead.md), «Roles»).

## Acceptance criteria
- Windows starts: each project's lead and the PC Service server are running without you starting them.
- A lead is killed: within about a minute and a half it is back.
- The PC restarts with 15 GB free and twelve sessions were open: all are back within about a minute of the leads' start.
- The watcher gave up on a lead: PC Service starts it and tells you it was down and is up, with no question.
- dev-kit gets a routine update: the leads keep running on the old version that day and restart once on a later day.
- dev-kit gets a critical update: a quiet lead restarts the same day; a lead in a talk writes the 30-second warning first.
- You ask PC Service for a session and write in it the next day: it answers.
- Claude closes that session or a scheduled one on low memory: once memory is free it is back by itself, with the same conversation.
- That session is stopped on purpose or archived in the app: it stays closed.
- Claude closes several sessions at once: all that fit come back in one check, leads first.
- You stop the servers on purpose: nothing is brought back until the next full start.
- You restart the leads on purpose: they come back through the restart itself, and the watcher goes on as usual.
- A lead's start hangs: after 5 minutes it is cut, logged, and the watcher goes on; the next try follows as usual.
- A lead restart crashes halfway: at the watcher's next check the pause is lifted and the stopped leads come back.
- A lead restart hangs: after 10 minutes it is cut, logged, the pause is lifted, and the watcher goes on.
- A session stops on a Claude error while you are away: it goes on after the watcher's message, or you get one push with the error.
- The PC restarts while a session is in the middle of a turn: once back, it goes on by itself, with no message from you.
- You ask PC Service to stop everything for a restart: after it, the sessions that were at work go on; those that were done or wait on you stay silent.
- The session asked to push stops on an error: the push still comes, once, from another session.
- A lead was renamed: after the next start of the leads the Claude app lists it under the new name.
- PC Service was renamed: after its next start, or the next start of the leads, the Claude app lists it under the new name.
- The PC was off for two days and you write in the old PC Service talk: it answers as PC Service, and the empty second entry leaves the list.
- The PC restarts and the phone shows two PC Service entries: within about 6 minutes only your talk is left.
- You wrote in both PC Service entries: both stay, and the new one is PC Service.
- A lead's custom compact hangs: after 10 minutes it is cut, logged, a fresh lead with the saved notes starts, and the watcher goes on.

## Built in
- `plugins/pc-kit/scripts/start-servers.ps1`
- `plugins/pc-kit/scripts/start-session.ps1`
- `tools/tests/test_start_session_pin.py`
- `plugins/pc-kit/scripts/stop-servers.ps1`
- `plugins/pc-kit/scripts/restart-leads.ps1`
- `plugins/pc-kit/scripts/watch-servers.ps1`
- `plugins/pc-kit/scripts/ensure-watcher.ps1`
- `plugins/pc-kit/scripts/proc-lib.ps1`
- `tools/tests/test_watcher_guard.py`
- `plugins/pc-kit/scripts/servers.psd1`
- `plugins/pc-kit/scripts/resume-lib.ps1`
- `plugins/pc-kit/scripts/sync-app-titles.py`
- `plugins/pc-kit/hooks/hub-rules.py`
- `plugins/pc-kit/scripts/service_session.py`
- `tools/tests/test_hub_rules.py`
- `tools/tests/test_service_session.py`
- `tools/tests/test_sync_app_titles.py`
- `tools/tests/test_server_bridge_id.py`
- `plugins/pc-kit/scripts/send-to-lead.ps1`
- `plugins/dev-kit/scripts/session_transcripts.py`
- `tools/tests/test_lead_rename.py`
- `tools/tests/test_watch_servers_error.py`
- `tools/tests/test_watch_servers_phone_outcome.py`
- `tools/tests/test_watch_servers_restart.py`
- `tools/tests/test_watch_servers_limit.py`
- `tools/tests/test_watch_servers_handoff.py`
- `tools/tests/test_watch_servers_heal.py`
- `tools/tests/test_start_servers_handoff.py`
- `plugins/spend-kit/scripts/limit_notices.py`
- `tools/tests/test_limit_notices.py`
- `tools/tests/test_watch_servers_events.py`
- `tools/tests/test_watch_servers_pushes.py`
- `tools/tests/test_watch_servers_limit_resume.py`
- `tools/tests/test_watch_servers_limit_notices.py`
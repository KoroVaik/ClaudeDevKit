# Share the PC's memory between projects

Epic: [Run all projects from the phone](../epics/run-all-projects-from-the-phone.md)

## Purpose
All projects work on one PC with 32 GB. When memory ran short, Claude closed idle sessions, while a Unity nobody used held
several gigabytes. Now one script, `pc-memory`, decides who starts and who waits, and frees memory that nobody uses. You
hear of a shortage only when sessions really wait. Commands and files: [the plugin README](../../plugins/pc-kit/README.md),
«The PC's memory».

## Rules
Why: owner, 2026-12-24, «Discuss: Спільна пам'ять ПК»: «сформувати якийсь механізм, який буде контролити, скільки кому
пам'яті можна виділяти».

### Every heavy start by an agent asks first
- A new session of any lead (its retro and the docs session too), a session the watcher brings back, and a program a project declared (Unity, a local app) start only
  when 1.5 GB stays free after the start. A restart or a custom compact of a running session never asks: it carries its own memory over. A fresh session
  that takes over from an old one asks as any new one.
- A start counts with its usual size (a session you talk in or one that comes back 0.4 GB, a program what its project says) until it has
  grown, at most 3 minutes, so several starts at once do not all pass. The sizes follow what past runs really held.
- Any other new session counts as 1 GB for 10 minutes: its builds and tests take more than the session itself. The count ends
  earlier when the session has ended, or is idle 2 minutes after its start or later. The 1 GB is an assumption, not a measured size.
  Why: Lead's decision, 2026-12-30: at a weekly reset nine sessions started within minutes, their work took the memory, and Claude
  closed idle leads.
- Programs you started yourself are never lowered or closed, only named to you. So is any program the script has no start record of.
- A failure of the script never blocks a start.

### Not enough memory: one queue
- A session waits with everything it needs and starts by itself later, also when its lead was closed meanwhile. It stays until it
  starts or its lead cancels it. After three failed tries to start it is dropped, and its lead gets a letter.
- A program that must wait ends the command with «do not retry»; its session gets a message once there is memory, which is
  held for it for 5 minutes. It is dropped after 2 hours or when that session is gone.
- Order: sessions you talk in, leads and sessions you asked PC Service for; sessions coming back; new sessions; programs. Inside
  each, by time. A small start may pass a large one that does not fit yet.
- During your full stop and a hold of the watcher the queue stands still.

### Memory is freed when somebody waits or it runs out
- First a program of a project where nobody works is lowered, then closed, one action a minute.
- «Nobody works» means all of this: no session of the project is in a turn, runs a command or is moving to a fresh context; no command of the project runs in the
  program; you had it in front, with a key or the mouse, over 30 minutes ago; the project's own check says it is free; it is
  not marked critical. Anything unknown counts as «in use».
- When a session of that project works, the script asks the session that used the program last, or, when that one does not work now, the lead or another working session. It answers with one command. «No»
  or 10 minutes of silence stops nothing, and it is not asked again before the time it named (30 minutes when it named none).
- A lead or a session may mark a program critical until a set time; until then it is neither touched nor asked about.
- The use is checked again right before each close. A start that meets a program being closed waits in the queue.
- After each lowering or close the project's lead finds a letter on what was done; the letter does not wake it.

Why: owner, 2026-12-24: «в тупу тушити процес також поганий варіант»; all sessions being able to work matters more than one program's speed.

### A program that grew after its start
- The free memory is looked at every second. Below 2 GB the idle background sessions give back the memory they do not touch, at most once a minute; when that is
  not enough, so do the programs agents started, with everything under them. Nothing is closed or stopped: each goes on running and gets its memory back when it needs it, only a little slower
  for a moment.
- Never touched: your own programs (also an editor you opened from an agent's Unity), a program marked critical, one you had in front in the last 30 minutes, a session at work. During your full stop, the super saving
  mode and a hold of the watcher nothing is done.
- After such a low spell a program nobody uses is lowered or closed by the rules above, also when nobody waits; while the memory is still low, a
  working session is asked about its program.
- Every such step is one line in the log: who gave memory back, how much was free before and after.
- It gains time, not memory: a program that really uses all it took still makes Claude close idle sessions.

Why: owner, 2026-12-30: «чомусь не спрацював механізм, який виділяє пам'ять. Коротше, треба буде теж розібратися»: the shader compilers of a running Unity took over 3 GB
within 40 seconds with nobody waiting, and Claude closed ten sessions.

### A push only for a real wait
- A session has waited over 10 minutes, or 5 sessions wait at once: one push with the waiting sessions, what you can close, and how many
  sessions are open and what they take. The next one comes only after the
  queue has been empty. None from 23 to 8.
- A lead that worked in the last 50 minutes sends it, an idle one first, else `L: MyLife`. Its chat gets the longer text: who waits and how
  long, how much is free and needed, what was freed, what was not closed and why, what only you can close.

## Out of scope
- Work a running session starts by itself (a build, tests, Docker) does not ask, unless its project declared the program. Such work can still
  use up the memory, and Claude then closes idle sessions; the watcher brings them back. Only idle sessions give memory back for it.
- Memory of your own programs: Windows gives it with no question to the script.

## Acceptance criteria
- Nine new sessions ask within minutes of a weekly reset with 6 GB free: the first few start, the others wait, and 1.5 GB stays free
  (Every heavy start by an agent asks first).
- Three sessions start at once with room for one: one starts, two wait and start by themselves when memory is free (Not enough memory).
- You ask for a new talk while other sessions wait: your talk starts first (Not enough memory).
- A session waits and nobody works in the project that holds the memory: its program is lowered or closed with no question, and its lead
  finds a letter (Memory is freed when somebody waits or it runs out).
- A session of that project works and answers «no» or nothing: its program stays, also after that session ended its turn.
- Unity started by an agent takes 3 GB more in half a minute and nobody waits: the idle sessions and Unity give back what they do not touch, nothing is closed, and
  the log says who gave and how much was free (A program that grew after its start).
- You opened the program yourself: it is never closed, only named to you.
- A session has waited 11 minutes by day: one push says who waits and what you can close (A push only for a real wait).
- The script breaks: every session and program starts as before.

## Built in
- `plugins/pc-kit/scripts/pc_memory.py`, `plugins/pc-kit/bin/pc-memory`, `plugins/pc-kit/slots.md` (the slot `pc-memory`)
- `plugins/pc-kit/hooks/raw-session-start.py`: holds a session started past the queue
- `plugins/pc-kit/scripts/watch-servers.ps1`, `plugins/pc-kit/scripts/start-session.ps1`
- `plugins/dev-kit/scripts/docs_weekly.py`, `plugins/rules-kit/scripts/retro_items.py`: the docs session and the retro start through it
- `plugins/dev-kit/scripts/session_mailbox.py`, `plugins/dev-kit/scripts/sessions.py`: letters that wake nobody
- Rules: `plugins/dev-kit/skills/project-lead/SKILL.md`, `plugins/dev-kit/skills/project-lead/pushes.md`, `plugins/dev-kit/messages.md`,
  `plugins/pc-kit/rules/hub.md`; a project's own table: [Project profile](../tech/project-profile.md), `## memory`
- Tests: `tools/tests/test_pc_memory.py`, `tools/tests/test_start_session_pin.py`, `tools/tests/test_watch_servers_heal.py`,
  `tools/tests/test_watch_servers_push_queue.py`, `tools/tests/test_run_tests_memory.py` (this repo's full test run takes fewer files at once
  when memory is short: `tools/run-tests.py`)

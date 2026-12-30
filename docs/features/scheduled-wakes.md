# Schedule wakes for project sessions

Epic: [Work through a project lead](../epics/work-through-a-project-lead.md)

## Purpose
A project has a duty that must run at a fixed time (Job: update the vacancies every day at 9:00). A cron job inside a
session dies with the session, and a Lead that keeps its own timer wastes turns. Now the project writes the duty into its
profile, PC Service's watcher wakes the named session on time, catches up a wake missed while the PC was off, checks at
no token cost that the work was done, and tells the project's Lead when it was not.

## Rules
Why: owner, 2026-12-10, «Discuss: Розклад без зайвих сесій» (L: Job): «треба зробити скедлюнінг всього на рівні DevKit
плагіна, щоб він давав таку можливість і підтримував це централізовано».

### A project subscribes in its profile
- One line per duty in the section `## schedule` of `.claude/dev-kit.md`:
  `- <session name> | daily 09:00 | word оновлено-{date} | check after 120 min | <wake text>`
  ([profile standard](../tech/project-profile.md)). `{date}` is the day of the slot, `YYYY-MM-DD`. The time is local.
- The wake text must not spell the code word: the word then proves the session did the work, not that it read the wake.
- The session is named, not started: the project's Lead starts and restarts it.

### A script decides whether to wake
- A duty that mostly finds nothing gets a line with a command in place of a time:
  `- <session name> | every 60 min | run <command> | <wake text>`. The watcher runs the command in the project's main folder
  every that many minutes (5 or more), with no model call. It printed nothing: nobody is woken. It printed something: the
  session gets the wake text with the output after it. There is no code word and no check.
- The output is kept until the session got it, and the command does not run again before that: a command may mark what it
  printed as told, and a busy or closed session must not lose it. A wake the session shows no trace of goes once more.
- The command fails (an error exit, over 20 seconds, no such program): the project's Lead gets one line,
  `schedule: скрипт для <session> не спрацював (<slot>): <reason>`, for the whole row of failures (again when it goes on for over 3 days).
- While everything automatic is stopped, or a saving mode is on, no command runs.
- The named session may be the Lead itself; its wake waits until it is back, with no line about it.

Why: Lead's decision, 2026-12-30 (`plans/cheaper-upkeep.md`): the Lead of Job woke every hour to run one script, and 98 of
100 such turns had nothing to tell.

### The wake
- The watcher reads the section of every project of its server list, whether or not that project's Lead is live.
- At the slot time an idle live session gets the wake text as a message. A busy one gets it as soon as it is idle; the
  slot is not dropped.
- A session listed without a process (Claude closed it after 8 h idle, or a respawn left it without a pid) is
  brought back once per slot with `claude respawn`, once enough memory is free; the wake goes once it is live. Between slots it comes back too:
  [Start leads at logon and heal them](start-leads-at-logon-and-heal-them.md), «A session Claude closed comes back once memory allows». Only when no such entry exists or
  the respawn fails does the line below go.
- A session that is not running makes one event line for the project's Lead: `schedule: <session> не запущена (<slot>)`.
  The Lead starts the session; the wake goes out as soon as it is up.
- After a PC that was off, the newest slot that was never woken is due at once. Only the newest: a PC off for three days
  gets one wake, not three. The same holds for a new line: its newest past slot is woken in the first minute.
- While the servers are stopped on purpose or [everything automatic is stopped](stop-everything-automatic.md), no wake
  and no check runs; the newest slot goes once it ends.
- One session may have several lines (two times a day); each slot keeps its own word and check delay.

### The check
- After the check delay from the wake the watcher looks in the session's transcript for the code word, only in text the
  assistant wrote after the wake (the wake message itself, tool calls and older text do not count). No model call.
- The word is missing: the project's Lead gets `schedule missed: <session> <date> - немає слова <word>` and pushes the
  owner once for that miss.
- A slot never woken (the session down or busy all along) gives the Lead `schedule missed: <session> <date> - не
  розбуджено` once, after the check delay from the slot time (or from when the watcher first saw it due, if later).

### The idle move
- A scheduled session gets the watcher's idle move like a Manager ([catch wasted work](catch-wasted-work.md), "Moving by
  a custom compact"), but only after its newest slot was woken and checked and not within 30 minutes of its next slot.
  Why: owner, 2026-12-13 (L: Job): «Scheduled: Вакансії» grew idle to about 260k tokens with nothing to move it.

### When the Lead is down
- Lead lines are kept (in `wake-state.json`, `Schedule`) and queued only while that Lead is live, so a Lead that was down
  gets them when it is back. Records older than 3 days are dropped.

## Acceptance criteria
- A profile with a line at 09:00 and an idle session: the session gets the wake text at 09:00, once.
- The session is busy at 09:00: it gets the wake when its turn ends.
- The session is stopped: the Lead gets «schedule: ... не запущена» once, and after the Lead starts the session the wake arrives.
- The PC was off at 09:00 and starts at 14:00: one wake at 14:00.
- The session did the work and wrote the word: nobody is told. It did not: the Lead gets «schedule missed» and pushes the owner.
- The Lead is down at the check time: the line arrives when the Lead is live.
- A line with a command that prints nothing all day: the session is not woken. The command prints a line while the session is
  busy: the session gets it once, when it is idle.
- The command starts to fail: the Lead gets one line, not one per run.

## Built in
- `plugins/dev-kit/scripts/scheduled_wakes.py`, `plugins/dev-kit/scripts/scheduled_scripts.py` (the lines with a command), `plugins/dev-kit/scripts/sessions.py` (`schedule due`, `schedule word`)
- `plugins/pc-kit/scripts/watch-servers.ps1` (`Invoke-Schedule`), `tools/lint.py` (the section is checked)
- `plugins/dev-kit/skills/project-lead/SKILL.md` ("Wake-up"), `plugins/dev-kit/skills/project-lead/background.md` ("Schedule lines")
- Tests: `tools/tests/test_scheduled_wakes.py`, `tools/tests/test_scheduled_scripts.py`, `test_watch_servers_schedule.py`

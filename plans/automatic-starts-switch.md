# One list of everything that starts by itself, and one switch

Owner, 2026-12-19 (chat of L: ClaudeDevKit): «Я хочу, щоб десь зберігалась централізована інфа про те, що стартує
автоматично, щоб я просто міг тут в тебе попросити, вимкни все автоматично, і ти просто його вимикаєш. Без лишніх
процедур пошуку. Це додасться як воркайтем після поновлення лімітів.» Start: after the weekly reset of 2026-12-23 16:00.

## What the owner gets

- One place that lists every automatic start on this PC that spends the Claude limit: what, project, when, on or off.
- «Вимкни все автоматичне» in the Lead's chat switches all of it off with one command, «увімкни» switches it back;
  optionally until a time (the weekly reset), then it comes back by itself.

## Found on 2026-12-19 (a quick look, not a full search)

- The retro of each project: the Watcher's `retro due` line wakes the Lead, which starts it.
- The weekly docs session of each project: dev-kit's SessionStart hook (`docs_weekly.py`).
- Scheduled wakes: the `## schedule` section of a project's `.claude/dev-kit.md` (Job: «Scheduled: Вакансії», 09:00).
- Timers inside a session (CronCreate), seen only from that session (Job's Lead had an hourly one).
- The Watcher's own wakes: idle moves, fill moves, restarts after a release, limit lines.
- Cloud scheduled tasks of the account: none active. Windows scheduled tasks: none starts Claude except the Watcher's guard.

## The stopgap of 2026-12-19

`docs_started` in `docs.json` of ClaudeDevKit, Job, Prishch and Zhratva (`~/.claude/dev-kit/<project>/`) is set to
2026-12-23T09:00Z: the retro stays off until 2026-12-23 16:00, the weekly docs until 2026-12-24 10:00, then both come back
by themselves. To undo it earlier, put back `docs_started` from `docs.before-hold-2026-12-19.json` beside it. A critical
retro finding still reaches the Lead.

## Found on 2026-12-21: what the stopgap missed

The Watcher still woke the leads. Claude closed the idle sessions on low PC memory (`daemon.log`, `bg retire ... [low
memory, pinned]`, 2026-12-20 22:07 and 2026-12-21 11:36; at 22:42 on 2026-12-20 its background service had started anew),
and the Watcher brought back three leads and a talk session each time (`servers.log`, HEAL). A lead brought back gets the
prompt `resume: ...` (`resume-lib.ps1`, `$PlainResumeNote`) and runs its whole start: a paid turn with nothing to do.
Also seen after the switch-off: idle moves, fill moves, `stale` and limit lines. The one pause that stops them all is the
file `~/.claude/pc-kit/hold` (a full `start-servers.ps1` run removes it; `-Only <name>` still starts one lead).

- To settle in the build: a lead brought back only stands ready, with no turn, until the owner or an event writes to it.

## The red stop button (owner, 2026-12-21)

«Так, потрібно заборонити абсолютно любу автоматику, типу як красна кнопка стоп на такі випадки. Якась централізацію
автоматики ми потім зробимо, це додай як воркайтами. І з перевірками, і з усім, що потрібно. А зараз просто все
повимикай, що зможеш. Щоб нічого там не компактилось, не стартувало. На крайняк можна все нафіг архівувати, я думаю.
Крім сесії з навчанням, з підготовкою до співбесіди, вона найважливіша.»

So the switch also has:

- one stop that covers every automatic start, with no exception by kind: moves, revivals, wakes, reminders, the retro, the
  docs, schedules, timers inside sessions, the start at Windows logon;
- a check that it works: after «стоп» the command lists every known starter and shows that each is off, and tells
  every automatic turn that still came after it (from `servers.log` and the transcripts);
- a check that a new automatic start cannot be added without being in the list;
- a way to name sessions that must stay reachable: today a session Claude closes on low memory is not brought back
  while the pause is on.

What was switched off by hand on 2026-12-21, and how it comes back:

- The Watcher's pause: `~/.claude/pc-kit/hold`, by hand (HOLD on, 14:39). Back: a full `start-servers.ps1` run. A Windows logon runs
  it too, so a PC restart ends the pause.
- Reminders of «Discuss: Технічна співбесіда Google»: `self_push.py off`. Back: remove `"off": true` in its file in
  `~/.claude/dev-kit/self-push/` (there is no command for it).
- L: Job has a one-shot timer in its session (2026-12-23 16:12) that turns its schedule back on; left as it is, since the
  Watcher's pause also holds that schedule.

## Status

- Waits for the reset and the owner's «увімкни»: while the pause is on, no reset notice reaches the Lead.

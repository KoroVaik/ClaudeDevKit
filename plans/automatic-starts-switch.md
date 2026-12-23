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

What was switched off by hand on 2026-12-21. The owner, the same day: «Навіть після перезапуску ПК. Коли поновляться
ліміти, я сам в цю сесію напишу, що потрібно все назад увімкнути. Сам напишу. Тобто автоматики взагалі ніякої не потрібно.
Прибери з автозапуску, там все, що треба.»; «А оці watchdoги всі потуши.» Later that day he changed how it comes back:
«ну тоді лиши в автозапуску якусь дешеву сессію затичку на сонет, через яку я запитаю те що потрібно і потім стартону
автомтику, або та сесія сама стартоне автоматику краше при поновлені лімітів».

- After a PC restart only «Черговий» comes up: a Sonnet session (job f81bd162, low effort), brought back at logon by
  `standby.ps1` through the shortcut «Claude standby.lnk» in the Startup folder, with no turn spent (rehearsed 2026-12-21).
- Everything comes back by itself on 2026-12-23 16:10: the one-time Windows task «Claude automation on» runs
  `enable-automation.ps1`, with no model. On his «увімкни» before that, a session runs the same script. Both scripts are in
  `~/.claude/pc-kit/autostart-off/`; the switch-on script was run only dry.
- After it the Lead checks the list below, reads `enable-automation.log`, then closes «Черговий».

What was off, all undone by that script (step 6 by its letter to L: Job):

1. Start at Windows logon: the shortcut «pc-kit - project servers.lnk» is in `~/.claude/pc-kit/autostart-off/`; move it back to
   the Startup folder.
2. The scheduled task «pc-kit watcher guard» is disabled: `Enable-ScheduledTask`.
3. The Watcher (`watch-servers.ps1`) is stopped, and its pause file `~/.claude/pc-kit/hold` stays as a second lock: a full
   `start-servers.ps1` run removes the pause and starts the Watcher.
4. The weekly docs and the retro: `docs_started` in the four `docs.json` files is 2099-01-01; put back the value of
   `docs.before-hold-2026-12-19.json` beside each (this replaces the end dates of "The stopgap").
5. Reminders of «Discuss: Технічна співбесіда Google»: `self_push.py off`, its waiter stopped; remove `"off": true` in its
   file in `~/.claude/dev-kit/self-push/` (there is no command for it).
6. L: Job was asked to delete its timer of 2026-12-23 16:12; tell it to turn its schedule and alert-push back on.

Left running: PC Service (no turn of its own) and the owner's other programs (PC logger, Zhratva app keeper), which spend no limit.

## Status

- Everything was switched back on 2026-12-23 15:46 by `enable-automation.ps1`, run by «Черговий» on the owner's word; every
  step went well, and «Черговий» is closed. After the PC restart of 2026-12-21 14:53 only «Черговий» came up.
- 2026-12-23: built on `c/automatic-switch`, not released and never run for real. Command `dev-kit-autostart stop | start |
  keep | list | check`; one stop file every starter looks at; the list `plugins/dev-kit/autostart.json`, held by the lint;
  a gate hook blocks timers and other sessions' messages in every session; a lead brought back runs no turn.
- Checked live on a throwaway haiku session: a blocked timer runs no turn, a timer survives a stop and resume, and
  `claude respawn` after a `/clear` runs no turn. Everything else: tests with throwaway state only.
- Docs, rule lines, versions and main are in; an independent review found 8 problems, all fixed and checked again.
- Rules and limits: `docs/features/stop-everything-automatic.md`. During a stop the Watcher and PC Service stay up on
  purpose, unlike on 2026-12-21.
- Not checked live: the real stop; a lead with Remote Control brought back by `claude respawn` (every logon after the
  release does this); held messages shown when the first turn after a stop is not the owner's; ScheduleWakeup.
- Spend: ~2.5% of the weekly limit, estimate; API: 0 USD.

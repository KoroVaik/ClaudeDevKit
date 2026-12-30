# Stop everything automatic

Epic: [Run all projects from the phone](../epics/run-all-projects-from-the-phone.md)

## Purpose
One word from you switches off everything on this PC that starts a paid Claude turn by itself, and one word switches it
back. One list shows every such start, so nobody has to search for them.

## Rules
### One stop for every automatic start
You tell a Lead or PC Service «вимкни все»; it runs one command. From then on no lead or session is started, moved,
restarted or woken by a script, no reminder, retro, weekly docs run or schedule begins, and a timer set inside a session
or a message of another session starts no turn. The one exception by kind is a session you talk with ("Sessions you talk with come back"). The stop also holds after a PC restart.
Why: owner, 2026-12-21: «заборонити абсолютно любу автоматику, типу як красна кнопка стоп на такі випадки»: a pause of the
retro and the docs alone still let the Watcher wake the leads at night, each time for a paid turn with nothing to do.

A weaker switch for a week with little of the limit left is [Save the weekly limit](save-the-weekly-limit.md).

### What still works during a stop
- Your own message to any live session, and your request passed through PC Service.
- Work that was already running: its helpers and background commands end as usual.
- The Watcher and PC Service stay up. Neither runs a turn of its own: the Watcher ends a timed stop and brings back the
  sessions you keep, PC Service waits for your message from the phone.

### It comes back on your word or by itself
«Увімкни» ends the stop. A stop may also have an end time (for example the weekly reset); then it ends by itself. The
Watcher then brings the closed sessions back. Messages that were held back are shown to their session at its next
turn, once (letters of other sessions already with your next message during the stop); what the Watcher had not sent yet it sends then. A plain «вимкни все» over a stop with an end time drops the end.

### Sessions you talk with come back
A talk with you («Discuss:», «Design:», «Interaction:») and a session PC Service or another session started for you is brought back also during
a stop when Claude closes it; a return runs no turn, save one that was cut in the middle of its work.
A new talk you asked for that waits for memory starts too. Why: owner, 2026-12-29: «ті сесії, з якими
я спілкуюсь, повинні бути мені доступні».

### Sessions you keep reachable
You may name more sessions that must stay reachable, such as a lead. When Claude closes one, the Watcher brings it back with no turn. Its timers and the Watcher's messages stay off, save one:
the idle ask, which a talk with you gets too, also one opened during the stop. Such a session that grew in your talk and holds at least 150 thousand tokens writes its notes after 50 minutes of silence, while its cache is warm, and your
next message starts the compact ([a paused session](catch-wasted-work.md)). One that is already cold is never asked: the notes would cost a
whole reread. Why: owner, 2026-12-26: a return to a cold, grown session costs more than the one turn.
A custom compact that such a session asks for in a turn you started runs as always: one turn that loads its notes. Why: owner,
2026-12-26: sessions wrote their notes and then waited until the command was typed by hand.
A named lead also gets a note with each of your messages: do only what is asked, start nothing by itself. Why: owner,
2026-12-26: «ліди не повинні автоматично там нічого робити в бекграунді, тобто не тратить токени». Before large work it asks once
whether to start now or after the limit reset, and says that the work is large; small work it does at once, and it gives code and long tests
to a cheaper helper. Why: 2026-12-27: a lead did a large change right after his «так», and he learned its size only afterwards. A named session that is
neither a lead, an active task session of one, a scheduled session nor one PC Service started gets a warning: the Watcher cannot bring it back.

### Sessions write to each other without waking anyone
During a stop a letter wakes another session only when it carries your request or your yes to close a talk, or when work stands on it and one of the two is a session
you keep: an answer to a question, an urgent question, a stuck session. Every other letter (finished, for information, progress,
waiting) stays unread at no cost; the receiver sees it with your next message to it, once. So a finished part of an open talk is merged when
you next write to its lead. The sender is told that nobody wakes, and each session you write to is reminded to
write to others as little as it can. Why: owner, 2026-12-26: «звести до мінімуму спілкування лідів із їхніми сесіями, щоб не будити лідів без надобності і
сесій також».

### A check after the stop
The check shows each known start and that it is off, then every automatic turn that still came after the stop, with its
session, time and first words. It says so when the Watcher has not confirmed the stop, or when Windows starts something
of Claude that the list does not know. It finds no turn: «ПЕРЕВІРЕНО: після стопу жоден автоматичний хід не пройшов.»

### A new automatic start must be in the list
The repo check fails when a plugin script gains a call that starts or messages a session and the list does not name it,
or when a start in the list does not look at the stop.

### A session brought back runs no turn
A lead or task session the Watcher brings back only stands ready until you or an event writes to it, also with no stop. A
turn that was cut goes on by itself. A lead whose plugins changed while it was down reloads its rules, and one that saved notes for
a custom compact loads them: one turn each. A paused one comes back in its old chat and stays [paused](catch-wasted-work.md).
Why: 2026-12-20: Claude closed idle leads on low memory, and each return cost a whole start with nothing to do.

### Known limits
- Claude's cloud tasks are not visible to the command: the list says so. New ones are refused during a stop.
- A session started before the release that brought the stop does not hold back its timers and messages until it restarts.
- A kept lead brought back during a stop, after a plugin update, keeps its old rules until its next restart.
- «Continue» after a limit reset, started by the Claude app itself, is held too; if you pressed it, write to the session.

## Commands
`dev-kit-autostart stop [--until "HH:MM" | "YYYY-MM-DD HH:MM"] [--keep "<session>"]`, `start`, `keep "<session>"`, `list`,
`check`; `--dry-run` with `stop` and `start` only shows what would change.

## Acceptance criteria
- You say «вимкни все»: the answer lists every automatic start as off; the check a few minutes later names no turn.
- The PC restarts during a stop: no lead starts; PC Service answers from the phone.
- A stop with an end time passes it: everything works again without you.
- A timer inside a session fires during a stop: no turn runs, also when its text is long.
- A talk session tells its lead that a part is ready during a stop: the lead does not wake; your next message to it shows the letter.
- Claude closes a kept session during a stop: it comes back and runs no turn.
- A kept session saves its notes for a custom compact during a stop: it is compacted within a minute.
- An agent adds a script that starts a session and leaves it out of the list: the repo check fails.

## Built in
- `plugins/dev-kit/scripts/autostart.py` (the command `dev-kit-autostart`), `plugins/dev-kit/autostart.json` (the list)
- `plugins/dev-kit/hooks/autostart-gate.py` (timers and messages of other sessions), `plugins/dev-kit/hooks/message-form.py` (the note
  to the sender), `plugins/dev-kit/messages.md`
- `plugins/pc-kit/scripts/autostart-lib.ps1`, read by the pc-kit scripts; `plugins/rules-kit/scripts/retro.py`,
  `plugins/rules-kit/scripts/autostart_stop.py`, `plugins/rules-kit/scripts/claude_benefits.py`,
  `plugins/dev-kit/scripts/docs_weekly.py`, `plugins/dev-kit/scripts/self_push.py`
- `plugins/dev-kit/skills/project-lead/SKILL.md` ("Switch everything automatic off or on"), `plugins/pc-kit/rules/hub.md`
- `tools/lint.py` (the list against the code)
- Tests: `tools/tests/test_autostart.py`, `test_lint.py`, `test_watch_servers_heal.py`, `test_start_servers_handoff.py`

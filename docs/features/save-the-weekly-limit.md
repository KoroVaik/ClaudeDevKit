# Save the weekly limit

Epic: [Run all projects from the phone](../epics/run-all-projects-from-the-phone.md)

## Purpose
When little is left of the weekly limit, nothing costly runs by itself any more, and what is left goes to the work you ask for. The
stronger of the two modes closes everything but the few sessions you keep, so you can still work with one of them until the reset.

## Rules
### Two modes
**Saving mode:** work goes on as always, only costly automatic starts are off. **Super saving mode:** all of them are off, and only the sessions of your
list stay open. [Stop everything automatic](stop-everything-automatic.md) stays a switch of its own: while it stands, no mode starts or asks by itself.

### When a mode starts
Per cent of the weekly limit left, divided by the days to its reset: at most 4.5 a day starts the saving mode, at most 1.5 a day asks you
for the super one (10% with 4 days left: saving; 3% with 3 days left: super). The saving mode starts by itself, with a push. The super one starts only on your yes: the push opens a chat with
the question and the list of sessions that would stay. After a no, or with no answer, the saving mode stays and you are asked again at most once a day.
Why: owner, 2026-12-29: «не треба там якісь суперформули видумати».

### When a mode ends
At the weekly reset, by itself; the closed sessions come back then. That runs no turn, save for one that
was cut in the middle of its work, which goes on, and a lead whose plugins changed meanwhile, which reloads its rules. You may switch either mode on or off by your word at any
time; a mode you switched off does not come back by itself before the reset.

### What still starts in the saving mode
- A letter that work stands on: finished work, a finished part or a closed talk to merge, a question, a stuck session, an answer, an order of
  a lead, your own request. Any other letter waits and comes along with the next one of these or with your message.
- A crash PC Service must tell you about, and a question to a session whose program holds memory others wait for.
- The news to a lead that its session is gone, hangs, stopped or ended with no report; a critical item of the retro.
- Going on after the 5-hour limit or a Claude error cut a session.
- The compact of a silent session (from [150 thousand tokens](catch-wasted-work.md) on) or an overfull one, the warning that a limit is close, a session you or a lead asked for that waits for memory.
- The question to the DevKit lead about an urgent plugin version (below).
- The return of a session Claude closed, with no turn, and the pushes of the mode itself.

Off: the retro, the weekly docs, schedules, timers inside sessions, Claude news, reminders of unanswered questions, a lead's restart for a
new plugin version (below). Why: owner, 2026-12-26: «щоб все працювало нормально, але не було автоматичних дорогих запусків, а були тільки ті, що
як критичні або дуже дешеві».

### Leads and large work in the saving mode
A lead starts nothing you did not ask for. Before large work it, or the talk you are in, asks once whether to start now or after the reset.

### A new plugin version in the saving mode
Leads do not restart onto it by themselves. When the version is an urgent one (marked critical), the DevKit lead asks you once whether to restart the
leads now; on your yes each restarts as soon as it is free. Any other version waits for the reset with no question; your yes takes along the ones already installed. The next urgent
version is asked about anew. Why: owner, 2026-12-30: «інколи є такі правки, які варто внести, а деякі нетермінові, то можуть чекати».

### Helpers in the saving mode
Every session is told of the mode and asks you before it runs more than five helpers at once, or a workflow; a Manager, or another session you do not talk in, asks through its lead, which
passes the question on to you and never says yes itself. Why:
owner, 2026-12-30: «в економії питати є сенс, якщо там більше 5, тобто реально багато роботи, нестандартно багато роботи».

### Sessions are closed after their compact
- Saving mode: a retro, a docs or a scheduled session is closed once it rests for 10 minutes, never in the middle of its work. A Manager stays: at rest
  it waits for its lead, and a closed one could not get the answer.
- Super mode: every background session outside the list is closed, leads too. One that grew and worked within the last hour writes its
  notes first, while its cache is warm; one still at work is closed after half an hour.
- Never closed: PC Service, a chat open in a terminal, and a session you open or write to after the super mode began; it joins the list.

Why: owner, 2026-12-30: «там достатньо токенів, щоб зробити компакти для всіх сесій, які будуть фактично вимкнені. Щоб не прокисав кеш.»

### The list of the super mode
It proposes the talks you wrote to in the last day; you add or remove sessions in your answer, and may add one later. With no such talk the chat you
answer in stays. A name that fits no open session, or two, switches nothing.

### What needs your yes in the super mode
- A new session: how many, the model, the reasoning, and why not in the current one. One you ask PC Service for has your yes already.
- More than two helpers at once in one session.
- Anything to another session: only on your own request.

### A finished talk in the super mode
After your «так» a script merges the talk's branch and closes the chat, with no lead. It pushes nothing. What it cannot merge (a conflict, a
deleted or renamed file) stays on its branch, and the chat closes all the same. The lead gets the letter about both after the mode. In the
other mode and with none, the lead merges and closes as always. Why: owner, 2026-12-30: «Це тіки для супер економії годиться підхід».

### Proof that nothing eats the limit
A quarter of an hour after a switch and once a day a script, with no Claude turn, looks through the records of all sessions for automatic turns the mode does not
allow. It names each to you in a push; with none you get nothing. `dev-kit-autostart check` shows the same at any time.
Why: owner, 2026-12-29: «доведеться дуже детально перевірити, чи нічого автоматично не їсть токени в цьому режимі. Це саме важливе з усього».

### Known limits
- A session started before the release that brought the modes treats either as the full stop until it restarts.
- A session open in a window of the Claude desktop app may refuse to close; it still gets no automatic turn.
- Helpers a workflow starts are not counted one by one: a workflow always needs your yes in both modes.

## Commands
`dev-kit-autostart save [--until "YYYY-MM-DD HH:MM"]`, `super [--keep "<session>"] [--drop "<session>"]`, `super --no`, `keep "<session>"`, `start`
(both off), `helpers <N>`, `leads` (your yes to restart the leads), `finish --text-file <file>`; `--dry-run` with `save` and `super` only shows what would change.

## Acceptance criteria
- 10% is left 4 days before the reset: one push, the retro does not start, a Manager's finished work is still merged at once.
- An urgent plugin version comes out in the saving mode: the DevKit lead asks you once; after «так» the leads restart. A usual one: nothing happens.
- In the saving mode a session wants a sixth helper at once: it asks you first.
- 3% is left 3 days before it: a push asks; you answer «так, без X»; within the hour only the rest of the list is open.
- In the super mode a session wants a third helper or a new session: it asks you first.
- In the super mode you end a talk with «так»: its work is in main or on its branch, and the chat is gone from the phone.
- The week resets: the closed sessions are back, and none starts new work by itself.
- An automatic turn the mode does not allow gets through: within a day a push names the session.

## Built in
- `plugins/dev-kit/scripts/saving_modes.py` (when, the list, the notes, helpers, the end of a talk, the proof), `plugins/dev-kit/scripts/autostart.py`
  (the mode and what passes it), `plugins/dev-kit/autostart.json` (`saving`, `super`: what of each start goes on)
- `plugins/dev-kit/hooks/autostart-gate.py`, `plugins/dev-kit/hooks/message-form.py`
- `plugins/pc-kit/scripts/saving-lib.ps1` (closing and bringing back), `plugins/pc-kit/scripts/watch-servers.ps1` (`Test-SendHeld`, `Test-WorkHeld`),
  `plugins/pc-kit/scripts/autostart-lib.ps1`, `plugins/pc-kit/scripts/pc_memory.py`, `plugins/pc-kit/hooks/raw-session-start.py`
- Tests: `tools/tests/test_saving_modes.py`, `test_watch_servers_saving.py`, `test_pc_memory.py`

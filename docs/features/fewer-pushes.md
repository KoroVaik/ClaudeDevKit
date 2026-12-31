# Push fewer times

Epic: [Work through a project lead](../epics/work-through-a-project-lead.md)

## Purpose
You get each «сесія чекає» push once, at a moment that fits how urgent the wait is, never two for the same moment.
Why: owner, 2026-12-08: «Їх треба зменшить, бо надто часто».

## Rules

### A talk is quiet unless critical
A talk («Discuss:», «Design:», «Do:»; it sends its own pushes) is quiet unless the Lead marks it critical: another session or another project's
Lead stands until its result. The Lead may set or take off the mark at any point.
Why: owner, 2026-12-11: «ліду потрібно там комусь віддати результат роботи цієї сесії, щоб хтось інший продовжив
роботу».

### When a quiet talk pushes
A quiet talk sends no 40-minute push, whatever its size (the watcher pauses a big idle talk
anyway). It pushes 5 hours after its last activity, then about every 24 hours from it, spread, until you close it or
say you want no pushes for it. While the talk is [paused](catch-wasted-work.md), its Lead sends the due push for it, so the
talk is not started for it; a Lead that is paused itself is started by it.

### A talk with no question to you
While a talk has no question open to you (it waits for another session or its own timer, or only told you a result), it sends no push, quiet
or critical. When it asks you something, the time runs from that moment and the push names no older question. A question you postponed keeps its pushes.
Why: owner, 2026-12-18: «Z значить, що від мене нічого не потрібно».

### When a critical talk pushes
A critical talk pushes after 40 minutes of your silence, then 5 hours after, then daily.

### A talk that works on
A talk with a grey line and its time left, «Прогін тестів (5 хв)», under its question does not wait on you, so no push comes; the wait starts with its next
reply without that line. The same when the reply says that nothing waits on you («Чекаю на тебе (0): нічого») while its helper works.
Why: owner, 2026-12-25: «Але ж ти не чекаєш на мене, а робиш роботу.».

### A waiting Manager
A Manager waiting on you never pushes itself; the Lead pushes for it after 40 minutes, 5 hours, then daily, naming it. A
Manager waits on you when its question stands in the Lead's queue; a taken-over session of yours, when it shows
«чекає на тебе». Several such sessions in one wake-up make one push that names the first and adds «і ще <N>». Each push goes
once, also across restarts. A Manager that waits on the Lead pushes nothing, and sessions outside the Lead's registry are not
covered.

### A command that waits for your permission
Claude itself sometimes asks you to allow a command, in any mode. When a background session, or its helper, has stood on such a prompt for
3 minutes, the watcher sends one push that names the session: «Чекає на тебе: «Discuss: Меню» - дозволь або відхили команду (5 хв)». At night it
waits for the morning, and does not come if the prompt is over by then. The next prompt gets its own push. Meanwhile the talk sends no push of its own, its title shows `(1!)`
([Session titles show open questions](session-titles-show-state.md)), and its Lead is told: it shows a task session as «чекає на тебе» until the prompt is over
([Lead messages](lead-messages-to-the-owner.md)) and sends no push of its own. A session you started yourself on the PC is left out: you see its prompt there.
Why: owner, 2026-12-31, on a prompt that had stood for 8 hours of the night: «Перевір чого вилізло це». The title had shown that the session worked, and
a push had asked for an answer nobody waited for.

### Night
Night 23:00-08:00: a 40-minute or 5-hour push moves to the morning; a daily one comes earlier, about 22:00.
The wait clock runs through the night, so the moved push comes in the morning: the owner sees which sessions wait
on him after the night (owner, 2026-12-14: «зранку непогано нехай показує ... що там за ніч трапилось»).

### Every critical item gets its own push
Every critical item (a crash, an urgent question, a risk to data or money) gets its own Lead push, even before you
answered the earlier one. The exceptions: a command to allow has the watcher's push instead (above), and a question for a blocked merge brings no such push
([Lead messages](lead-messages-to-the-owner.md), «Critical items reach your phone»).
Why: owner: «на кожну проблему свій пуш від ліда».

### One format
agent-kit's line template without bold (`plugins/agent-kit/rules.md`, "Message forms"); a session about itself:
`Чекаю на тебе: питання про видалення (5 год)`; the Lead about another session:
`Чекає на тебе: «M: Каталог» - питання про видалення (5 год)`, `Впала: «M: Кошик» (2 хв тому)`. No «відкрий Lead» tail: the push opens the sender.
A talk's own push names the question it waits on, taken by the script from the talk's last question; with
no question found it says «відповідь». With several questions it names the first and no number: the count stands in the
push's title ([Session titles show open questions](session-titles-show-state.md)).
Why: owner, 2026-12-18: «Чому не пишеш що очікує?».

### What the chat says
After a real push the chat says a grey «Пуш: надіслано (14:20)»; when the tool did not send it, a grey «Без змін:».

### A failed push
If a session's own push call fails, the Lead pushes for it.

### Pushes with their own rules
Pushes about Claude itself (big updates, temporary benefits, weekly rumours): [Claude updates news](claude-updates-news.md). The
watcher's pushes: [Start leads at logon and heal them](start-leads-at-logon-and-heal-them.md). A project may name its own push
kinds in its profile.

## Acceptance criteria
- A talk sends the Lead a question and stops with none to you: no push comes; the Lead answers and the talk shows you a result: a
  push comes 5 hours after that ("A talk that waits for another session").
- A quiet talk idle for 1 hour sends no push; at 5 hours it sends one in the one format ("When a quiet talk pushes",
  "One format").
- A talk that waits on a question pushes that question's text, not «відповідь» ("One format").
- A talk the Lead marked critical pushes at 40 minutes of silence ("When a critical talk pushes").
- A 40-minute push due at 01:00 comes in the morning ("Night").
- Two critical items in a row give two pushes ("Every critical item gets its own push").
- A helper of a «Discuss:» talk stands on a permission prompt from 14:00: at about 14:03 one push asks to allow or refuse the command; none
  comes for an answer ("A command that waits for your permission").
- The same from 03:00, allowed at 07:30: no push ("A command that waits for your permission").
- After a push the chat shows «**Пуш:** надіслано (<time>)» ("What the chat says").

## Built in
- `plugins/dev-kit/scripts/push_schedule.py`
- `plugins/dev-kit/scripts/self_push.py`
- `plugins/dev-kit/scripts/held_prompt.py`, `plugins/pc-kit/scripts/watch-servers.ps1` (`Invoke-HeldPush`)
- `plugins/dev-kit/scripts/sessions.py`
- `plugins/dev-kit/skills/project-lead/pushes.md` (section "Reminder push")
- `plugins/dev-kit/skills/project-lead/discuss.md` (section "The talk")
- `plugins/dev-kit/messages.md` (the `ПУШ` kind)

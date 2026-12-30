# Backlog checks the records can already answer

Task of «M: Перевірки за записами». Source: the «Check live» and «Look at» items of [BACKLOG.md](../BACKLOG.md). The same kind of pass was made on
2026-12-23 ([backlog-checks.md](backlog-checks.md)); do not repeat what it settled.

## What to do

1. Sort the items: whose occasion has already come since it was written, by the date inside the records (transcripts, `servers.log`, `memory.log`,
   `daemon.log`, the store by `dev-kit-records sql`)? Leave alone items dated later (from 2027-01-05 on) and those whose occasion has not come.
   Likely candidates, to be checked, not taken as true:
   - the benefit or rumour push due on 2026-12-27, 12:00;
   - ERROR-STOP, ERROR-PUSH and PUSH-DROPPED lines since 2026-12-22;
   - a lead brought back by `claude respawn` after a logon (the PC restarted on 2026-12-30 at 22:57), and a session closed for low memory that came back;
   - a session that works alone writes in English: a Retro and a Docs case;
   - the docs run the start hook starts by itself;
   - picture captions, and pictures standing right under their line;
   - a rule changed with no question and its one line «Правило змінено»;
   - the first full rounds of `design-kit` («Discuss: Моніторинг Claude», «Discuss: Меню на кілька днів»): what the owner said of the variants, how many pictures
     and redraws a page took, whether he found an obvious flaw. Only if those rounds are over. The question to him about web projects is not asked: give the Lead the facts.
2. An item proved by a record: remove it, with the fact in its feature where the feature says it was not tried. One partly proved: shorten it to what is left.
   One that shows a defect: a small one is fixed in this task, a larger one becomes a backlog item with its evidence.
3. What only the owner can see on his phone is not asked of him: the item stays, with that said.

## Limits

Read only: no live test, no session started or stopped, nothing sent to his phone. Reading goes to cheap helpers. Stop when the likely candidates and a quick sort
of the rest are done.

## Success criterion

Each candidate has a verdict (proved, partly, not come yet, defect) with its record (file or session id, time), and BACKLOG.md holds only what is still open.

## Status

Done 2026-12-31. Spend: ~0.3% of the weekly limit, estimate; API: 0 USD. Records read up to 2026-12-31, 00:45. No plugin file changed, no live test.
Ids are the first 8 characters of a session id; times are local (UTC+1).

### Proved, removed from the backlog

- A lead back after a logon: `servers.log`, 2026-12-30, 22:59:07-12: five leads «RESUMED ... no turn». Their next turns were only messages from others. The owner wrote to
  L: ClaudeDevKit at 23:00:28, so it was in his app (that this was the phone is assumed: he wrote to PC Service from Android within the same half minute).
- A real limit stop: `e7138db9` stopped at 12:09:51 on 2026-12-25 (5-hour limit), got LIMIT-RESUME at 12:15:33 and worked on.
- Title marks: `title-count/changes.log`, 2026-12-30: `>` in the same second or a second after his words (22:56:46, 23:05:07); `31f08b56` replied only with a launch line at 23:03 and kept `>` until
  its question at 23:17. «Discuss: Навчальна гра» lost `>` at 12:54:38 on 2026-12-29, its last turn before that was on 2026-12-25.
- A quoted heredoc moved to a file: `5e73d74d` (2026-12-24, 23:21), `75697d8a`, `226334da`, and others; each command ran.
- `FILL save` to a Manager: `434ebece`, 2026-12-30: order 16:21, handoff saved and its name sent to the Lead 16:30, a fresh Manager 16:35. Also `bc3a33c9`.
- A «Discuss:» in one chat: `fbdbd111` (Zhratva, 2026-12-30, 19:24-20:15): talk, a drawing by helpers, the result, his «Так.», the branch merged by the Lead, no Manager. `cf5143a4` built design-kit the same way.
- Look variants: `98ae3a97`, 2026-12-24, 20:15: four pictures of one screen, «Як було» first, one line each; two sets of three in `74a2fc04`.
- The short «Questions to the user» of an `M:` session: this session (`480cd568`) started with it, and the text itself says «The count line» is not given to it.
- The Unity operator's wait: `b61eadf7`, 2026-12-30: two runs of 25 and 29 minutes, 28 and 32 `unity-kit-wait` calls, each until ENDED, one notice each, none «is waiting on its own background work».

### Partly proved, shortened

The forced move of a busy session, the docs runs, «вимкни все», the return after low memory, the English of lone sessions, the changed rule with its line, the notice of a compact, the caption on the picture:
what is seen and what is left stands in each item of `BACKLOG.md`.

### Defects, now backlog items

- Helper waits in Zhratva: [wait-estimates](wait-estimates.md), «Check of 2026-12-31».
- No line of text over a set of pictures.

### Not come yet

- A benefit or rumour push. In the full stop until 2026-12-30, 16:00 the check was off; the first benefits were found on 2026-12-31 at 00:04. The Fable reset is marked as pressed, so its pushes are held;
  the other three are due at 08:00.
- ERROR-STOP, ERROR-PUSH, PUSH-DROPPED: no line since 2026-12-22, and no session met an error besides the 5-hour limit (seven refusals, 2026-12-25, 12:08-12:10).
- The 98% week: see the item. Items of a later release or date (cut sessions after a restart, TRIMMED, a saving mode, the weekly reset, a whole retro run, dates from 2027-01-05) were left alone.
- Not looked at closely, no sign found: a photo to a paused session, a letter to a paused Lead (all eleven moves of 2026-12-24 to 30 are logged only as an event or a schedule), a change of session kind, a PC break over 4 hours (the log has no gap over 3 hours),
  the queue closing Unity, the credit helper's sign-in, a message on the owner's ask, 8 hours of a session started by PC Service.

### The design-kit rounds (2026-12-30)

- **«Меню на кілька днів»** (`31f08b56`): three variants, 6 pictures sent, versions v1 to v7 by one drawer, 6 judge runs. To the first show he wrote only «Продовж.», read as a yes to variant 1. After the next one: «Але оцю
  стрілку біля вечері ти так і не прибрав. Поточний день непогано виглядає, тільки треба пофіксити, щоб сторінка справа не обрізалась.» So he found two obvious flaws the judge had passed. Both are fixed in v7, sent
  at 23:24 with no question; he has not answered. Not over.
- **«Моніторинг Claude»** (`8fff4eb6`): the skill's way with `dev-kit` helpers in place of the kit's own: three variants, 4 pictures sent, one drawer called 6 times. His words: «На другому скріні там справа якась літаюча табличка
  із графіком, незрозуміло, що воно показує взагалі.» The judge had not named it. Fixed and sent at 22:36 with no question; he has not answered. Not over.
- Together: in both rounds he found an obvious flaw after the judge's pass. In both the version shown had small edits after a judgement or the judge missed what stood on the picture.

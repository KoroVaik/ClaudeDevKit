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

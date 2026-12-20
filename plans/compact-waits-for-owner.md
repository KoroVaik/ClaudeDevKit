# After an automatic compact the new session waits for the owner's message

Owner, 2026-12-20 («Discuss: Здешевлення навчання», project Job, passed to the Lead): «У нас зараз є механізм, який
компактить сесію за 10 хвилин до того, коли кеш прокисне. І стартується нова сесія, тобто скомпакчена. Звісно, тут є
проблема, що стартує нова сесія, вона заново формується, на це тратяться токени, і потім через якийсь час і вона
прокисає. Відповідно, коли я пишу, то заново вивантажується вся сесія в кеш. І це дорого. Це потрібно буде переробити,
на це треба додати work-item dev-кіту, щоб коли автоматичний компакт відбувається, щоб нова сесія не стартувала, а після
clear нічого не відбувалося. І чекалось, поки я щось напишу, і воно після мого написано само підхватить файл з
компакченої сесії, завантажить і відповість на моє повідомлення. Ну це не зараз. Просто ліду додай цей work-item.»

## What the owner gets

After an automatic compact the session does nothing. His first message loads the handoff file and gets its answer in the
same turn.

## From the Job session

- Today's move: [Catch wasted work](../docs/features/catch-wasted-work.md), "Moving by a custom compact". This task
  changes only what happens after `/clear`.
- Measured there on one lesson session (17 transcripts, 2026-12-10 to 2026-12-20): a fresh session starts at 66-76K
  tokens of context, and its first 10 calls cost about 300-900K units (some of it real work).
- Idea, not checked: a SessionStart hook for `clear` adds the handoff text to the context with no model call; the owner's
  first message then loads all of it at once.

## To settle

- A question to the owner that was open before the move stays visible without the new session's turn.
- A message from another session wakes it the same way as the owner's.

## Status

- Not started; not now (owner).

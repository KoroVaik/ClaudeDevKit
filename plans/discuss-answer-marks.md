# Discuss: when the mark in a session's title goes away after the owner's answer

Talk «Discuss: Позначки після моєї відповіді», 2026-12-18. Feature: [Session titles show open questions](../docs/features/session-titles-show-state.md).

## The owner's words (chat of the Lead, 2026-12-18)

- 18:33: «А позначки в назвах сесії по кількості питань і статусах, точніше, як часто вони оновляються? Тобто я відповів у сесії, по ідеї ж має зникнути відразу позначка чи як?»
- 18:58, after the Lead's answer: «Стосовно того, що я маю чітко відповідати так або ні, я цього не знав. Запускай дискашн.»

## What the Lead answered him

The number goes away at once only on a plain «так» or «ні» in an ordinary session. Any other answer («1 так», words), and
every answer to a Lead, changes the number only when the session replies. A question with no advice stays after a plain
«так» until the next reply. `>` shows after about 10 seconds, at once when the «так» took questions off. Every minute a
script repairs marks.

## Where it lives now

- The rule: the feature file, "What changes the number" and "`>` comes after about 10 seconds".
- The code: `plugins/dev-kit/scripts/title_count.py` (`is_bare`, `fold`, `count_of`), hook `plugins/dev-kit/hooks/title-count.py`.
- The log of real changes: `~/.claude/pc-kit/logs/servers.log`, lines `TITLE`.
- The talk where the rule was agreed: [talk-title-unknown.md](talk-title-unknown.md).

## To settle with him

He expected the mark to go away as soon as he answers, in any words. What should the title show between his answer and the
session's reply, for a plain yes, a partial answer, an answer in words, a question back, and an answer to a Lead (which
shows 2 questions of a longer queue)? And what must he know about how to answer, if anything.

## Owner's approval

Not written yet.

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

State: agreed in the talk, 2026-12-18, not built; the owner's closing «так» is still to come.

The owner's words: asked «після будь-якої твоєї відповіді число зникає одразу, а якщо щось лишилось відкритим, вернеться з
відповіддю сесії ... без вимоги писати «так» чи «ні»?» he said «Так, хочеться. А може, якщо вона чекає, поки відпише, то чому
там число лишається, а не стрілочка, йде робота?»

### What the owner gets

1. Any message of his to a session with a number in its title, in any words (a plain yes, «1 так», an answer in words, a
   question back, a remark), takes the number and `!` off at once and shows `(>)`: the session works, nothing waits on him.
2. The session's reply sets the number again from its last line: `(1)` when one question is still open, `(Z)` when none is.
3. One rule for all: a Lead too (its whole queue comes back with its reply), and a plain «так» when questions to answer in
   words remain (`(5)` -> `(>)` -> `(2)`; before: `(2)` at once).
4. He need not know any way to answer.

### Settled by the session (how)

- Only his own message does this (`owner_text` in `title_count.py`): not a host notice, another session's letter or a
  self-push wake. With no number in the title nothing changes: `>` still comes after about 10 seconds.
- The script hides the number, it does not forget it. While the session works, `(>)` stays, also over a reply of only
  service lines (a launch, a status). When the session stands and its reply said nothing of questions (only service lines),
  the number returns, so no open question is lost. A plain yes still takes off the questions with advice in the stored
  number, so what returns is the rest.
- A session stopped by the usage limit or an error before it replied keeps the number hidden: his answer is given. The
  other marks (`(!?)`, `(?)`) work as now.
- The minute check must compute the same from the transcript, so it never puts the number back while the session works.

### Places

`plugins/dev-kit/scripts/title_count.py` (`fold`, `mark_of`, `handle`, `refresh`), its docstring, `tools/tests/test_title_count.py`; the
feature file: "What changes the number", "`>` comes after about 10 seconds", the acceptance criterion «Five questions ...».

### Success criterion

Tests: `(2)` + «1 так» -> `(>)` at once, then a reply with «Чекаю на тебе (1)» -> `(1)`; the same for a Lead; `(5)` with 3
advice + «так» -> `(>)`; `(2)` + words + a reply of only a launch line -> `(>)` while the helper runs, `(2)` when the
session stands; the minute check in the middle of the turn keeps `(>)`; a letter of another session keeps `(2)`.

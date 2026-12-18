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

State: points 1, 2 and 4 agreed 2026-12-18; point 3 and the number's return when a session goes silent were told to him and
wait for his closing «так». Not built.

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

- Only his own message does this (`owner_text` in `title_count.py`), also one typed in place of pressing a button of a
  question: not a host notice, another session's letter or a self-push wake. With no number in the title nothing
  changes: `>` still comes after about 10 seconds.
- The number is hidden, not forgotten: a field of its own in the state file (carried by `count_of`, `FIELDS`, `NOTHING`,
  `earlier`), set by each owner message while the stored number is above 0.
- Hiding ends at the first of: a reply that speaks of questions (it sets a new number); the session stands without such
  a reply (only service lines, an empty reply, a turn he interrupted, a stopped process): the stored number returns.
  Stands = the turn ended and no helper or background command of it runs. A turn whose start is under 10 seconds old never
  counts as standing, so the minute check cannot flash the number back.
- After the number returned: his next message hides it again at once (the title changes now, not after 10 seconds);
  a turn started by anything else shows `(2>)`, as now.
- The state file remembers up to which owner message the hiding ended, so the minute check, which recomputes from the
  transcript, does not hide the number again for an old message.
- Stopped by the usage limit or an error of Claude before it replied: hidden stays, the title is `(Z)`, since his answer
  is given. `(!?)` and `(?)` win as now; after `(!?)` goes away the title follows the rules above.
- What returns: for an ordinary session a plain yes or no has taken off the questions with advice, as now; for a Lead
  it takes off nothing (the `not lead` condition stays), so its whole queue returns.

### Places

`plugins/dev-kit/scripts/title_count.py` (`fold`, `count_of`, `FIELDS`, `NOTHING`, `mark_of`, `earlier`, `handle`, `refresh`) and
its docstring, `docs/tech/hooks.md` (the title-count hook), `tools/tests/test_title_count.py`
(`test_owner_message_and_reply_change_the_number` expects the old marks: change it); the feature file: "What changes the
number", "`>` comes after about 10 seconds", the acceptance criterion «Five questions ...».

### Success criterion

Tests, each by the hook and by the minute check where it applies:
- `(2)` + «1 так» -> `(>)` at once; a reply with «Чекаю на тебе (1)» -> `(1)`; a reply with no question -> `(Z)`.
- A Lead with `(6!)` + «так» -> `(>)`; it ends with only a service line and stands -> `(6!)`.
- `(5)` with 3 advice + «так» -> `(>)`; the reply's line -> `(2)`; stands with no word of questions -> `(2)`.
- `(2)` + words + a reply of only a launch line -> `(>)` while the helper runs, `(2)` when the session stands; his next
  message -> `(>)` at once; another session's letter in place of it -> `(2>)`.
- `(2)` + words + the usage limit -> `(Z)`; + a turn he interrupted -> `(2)`.
- The minute check in the middle of the turn and in its first seconds keeps `(>)`.
- Live, in a throwaway session: the title after an answer in words, and after a launch-line reply with a helper running
  (the job file may lag at the Stop).

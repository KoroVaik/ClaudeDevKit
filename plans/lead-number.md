# A Lead's title keeps an old number after it opened a talk

Status: done, waits for the merge (2026-12-24).
Spend: ~0.2% of the weekly limit, estimate; API: 0 USD

The owner's words (2026-12-24, with a screenshot of «(1) L: Zhratva»): «Схоже, через те, що сесія зобов'язана задавати якесь питання після відповіді, це ламає наш механізм для індикації.»

## Cause (checked by the Lead)
- `~/.claude/dev-kit/title-count/changes.log`, 2026-12-24 22:04:42: «L: Zhratva»: (>) -> (1), «відповідь сесії не змінила питань, відкритих лишилось 1».
- The owner answered the Lead's only question; the Lead removed it from its queue, opened a «Discuss:» session and replied with one line «**Відкрий:** [«Discuss: ...»](link) - ...».
- `SERVICE_RE` in `plugins/agent-kit/scripts/question_count.py` holds `Відкрий` / `Open`, so `verdict()` in `plugins/dev-kit/scripts/title_count.py` returns None and the old number comes back.
- By the Lead's rules (`plugins/dev-kit/skills/project-lead/discuss.md` and `interaction.md`) the line stands alone only when no question is open; with one open, the question window and its count line follow. So for a Lead a lone «Відкрий:» line means 0 open questions.

## Success criterion
- A Lead with (1) gets the owner's answer and replies only with the «Відкрий:» line, name as a link or plain: the title ends on (Z), (>) while something runs.
- «Відкрий:» with a window and a count line under it: the number of the count line, as now.
- Other service lines (launch, status, «Без змін», «Злито») and sessions that are not a Lead behave as now.
- A failing test first, in `tools/tests/test_title_count.py`; then the feature file `docs/features/session-titles-show-state.md` ("What changes the number") says it.
- Check the other readers of `is_service` (the Stop hook `question-line.py`, `self_push.py`) for the same case.

## Part 2: a Lead asks for a hand step without a question

The owner's words (2026-12-24, on the Lead's «Відповіси на 4 нові картки в «Перевірці»? (раджу так, бо ...)»): «Тобто воно задає питання, чи хоче відповісти. Ну, і мені, звісно, що я хочу, але нащо це питати? Можна просто сказати мені, дай відповідь там на якісь то питання. Тобто це правило потрібно якось зробити не таким грубим, що іноді, наприклад, в лід-сесіях питання задавати особливо сенсу немає.» This is his request for the rule change.

Cause: `interaction.md`, "A hand step in the Lead's chat" («Зробиш <what, where>?» as a queue question with advice), and the places in `SKILL.md` that point at it ("Message templates", the fourth exception; "Start an «Interaction:» session").

What he gets:
- A step he does himself elsewhere and whose result the Lead or a script sees by itself (cards answered in an app): one plain line that says what to do and where, no question, no advice line, no "+", not counted in the title. Sample: «**Можна зробити:** 4 нові картки в «Перевірці» - до того 4 правила діють не повністю». It stays as one line in later status messages until the step is done (tracked in PROGRESS.md "In flight"), and never sits in "Open questions".
- A step the work here stands on and whose result only he can tell: the existing «**Зроби:** ...» with "+", counted as 1.
- A question stays only where he really chooses (a yes and a no lead to different things). In general a Lead never asks a question whose only sensible answer is yes.
- The look at what waits first, the short/long test for an «Interaction:» session and the timed reminder stay.

Rule text goes through `rules-kit:edit-rules`; check the clash with `SKILL.md` («no words of the message say that something waits on the owner» when nothing is asked) and that `hooks/lead-reply-form.py` accepts the new line and `question_count.py` does not count it. Update the feature files (`docs/features/lead-messages-to-the-owner.md`, `session-titles-show-state.md`). One release mark for both parts; the new fixed line makes it `clean` (`.claude/dev-kit.md`).

## Built (2026-12-24)
- A Lead's lone «Відкрий:» line counts as 0 (`title_count.verdict`), and ends the wait on an earlier window for the no-change line (`unchanged_line.py`, the same case found on the way: it would have brought the old number back).
- `self_push.py` reads the count through `title_count`, so it follows. `question-line.py` is left as is: agent-kit does not know what a Lead is, and its stale count only gives the session a conditional note («if any still is»), never a number the owner sees.
- Hand steps: `interaction.md` "A hand step in the Lead's chat", `SKILL.md` "States" and "Owner queue and critical items".
- Decided in the build: a step a session stands on is «Зроби:» with «+» even when the Lead could see its result itself, so that a standing session never hides behind an uncounted line; it leaves once the Lead sees it done.
- After the review: a «Зроби:» step stands in "Open questions" (so its session's state and reminder push work as before), is repeated above the blocks, and may follow a «Готово:» line (`hooks/lead-reply-form.py`).
- Checks: the full test run passed before the review fixes; after them and the merge of main, lint and the tests of titles, the Lead's form, talks, pushes, the count line and sessions passed.

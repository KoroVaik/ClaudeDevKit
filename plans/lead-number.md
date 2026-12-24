# A Lead's title keeps an old number after it opened a talk

Status: not started (2026-12-24).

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

Out of scope: how a Lead words a request to act (the owner is asked about that apart).

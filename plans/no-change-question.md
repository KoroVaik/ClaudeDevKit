# The no-change line repeats the open question

Status: built 2026-12-02 (dev-kit 0.1.159, routine, clean), waits for the merge.

Spend: ~0.1% of the weekly limit, estimate; API: 0 USD

The one-item window itself keeps no closing line; only the no-change reply uses «Приймаєш мою пораду?».

## Owner's words (2026-12-02)

«Давай якщо треба відповідь від мене на питання, то ти повторюєш
Без змін.
Приймаєш мої поради до обох?»

The Lead's verdict named the weak spot (the question list may be far up) and the one-question form; the owner: «Так» (to «Записати?»).

## What the owner gets

- Forced output with nothing changed and a question open: two lines, «Без змін.» and the closing question of the window shown last: «Приймаєш мої поради до обох?» with two items, «Приймаєш мою пораду?» with one.
- No open question: «Без змін...» as today. The full window still comes with every other message.
- A bare «так» after it answers the window shown last, as today.

## Places

`plugins/dev-kit/skills/project-lead/SKILL.md` ("Message templates": Forced output, the question window's closing line, Exceptions, Reading the owner's answer), `plugins/dev-kit/hooks/lead-reply-form.py` (EXACT_LINES, CLOSING_RE), `tools/tests/test_lead_reply_form.py`, `docs/features/lead-messages-to-the-owner.md`. The rule edit goes through `rules-kit:edit-rules`; the idea is approved.

## Success criterion

The hook accepts exactly the two-line forms and «Без змін...», and refuses any free text beside them (tests for each); skill, hook and feature doc say the same.

# The no-change line ignores a Lead message that opens with «**Готово:**» or «**Відповідь:**»

Defect, 2026-12-13, L: ClaudeDevKit: at 18:36 the Lead showed a window with one question; at 18:42 it sent a message that
opened with «**Готово:** ...» and had no open question. Then `dev-kit-sessions unchanged` printed «Чекаю на твою відповідь
на 1 питання (з 18:36).», though no question was open. Owner was confused («вроді би воно і недавно це було, це питання,
але його важко знайти зараз в чаті»).
Likely cause (from the docstring of `plugins/dev-kit/scripts/unchanged_line.py`, line 14: «the last real Lead message in
the block form (its first line a block title) decides»): a message whose first line is «**Готово:**», «**Не вийшло:**» or
«**Відповідь:**» (allowed first lines of project-lead «Message templates») is not counted as a real message. Check the same
in `hooks/lead-reply-form.py` and the Stop hook's time check.

Success: a test with such a message as the last one gives the right line (no question open: «Без змін з <its time>»;
a window in it: its count and time).

Part 2 (Lead's ВКАЗІВКА, owner's «Так»): 4 or more messages (owner's and Lead's) after the window's message: the
forced output is the window again in full, time now (`unchanged_line.repeat`, REPEAT_AFTER = 4).

Done: cause confirmed - `waiting()` read only block messages, so a «**Готово:**» message was skipped. Fix: such first
lines count as block form. Repeat built in unchanged_line.py; hook flags a waiting line when the repeat is due; rule
in project-lead «Forced output»; feature doc updated. Tests in tools/tests/test_lead_reply_form.py.

Spend: ~2% of the weekly limit, estimate; API: 0 USD

# A paused session shows what waits, above the pause line

Owner, 2026-12-24, in the Lead's chat, on a phone screenshot of the paused «Discuss: Увесь беклог», where only the pause line and
a push line were on the screen: «Гадаю тут ще варто повторювать напоминадку про останнє питання чи те про що говорили, щоб
не гортать вгору і перевірять суть». To the whole question repeated there: «Та ні, просто стандартний запис про питання яке
чекає». To the question «Записати: перед рядком паузи стоїть рядок «Чекаю на тебе», якщо питання відкрите?»: «Так».

## What the owner gets

The last text of a session that pauses, when a question to him is open:

> **Чекаю на тебе (1):** доля ідеї про окремі сесії - приймаєш мою пораду?
>
> **Пауза:** НАСТУПНЕ ТВОЄ ПОВІДОМЛЕННЯ ЗАПУСТИТЬ КОМПАКТ (~40 с)

- The first line is the standard count line (agent-kit's rules, "The count line"), as in the session's last message that had one.
- The pause line stays last, unchanged. Nothing open: the pause line alone, as today.
- The question itself is not repeated. The same for every kind of session that pauses, a Lead included.

## Where

[A paused session](../docs/features/catch-wasted-work.md), [One look for service lines](../docs/features/one-look-for-service-lines.md).
`PAUSE_LINE` in `plugins/dev-kit/scripts/compact_pause.py`, printed by `handoff save --pause` in `plugins/dev-kit/scripts/sessions.py`;
the Watcher's `MOVE idle` text («exactly the line that command prints», `plugins/pc-kit/scripts/watch-servers.ps1`); what reads or
checks the last text of a session (`plugins/dev-kit/hooks/lead-reply-form.py`, agent-kit's count-line hook, the title marks,
`self_push.py`, `sessions.py unchanged`); the skills that say «the line the command prints».
Best where the command prints both lines ready to copy, so the model does not make up the first one.

Success criterion: a test where a session with an open question gets both lines from `handoff save --pause`, and one with none
gets the pause line alone; the hooks accept both; the title still counts the question after the pause; the reminder push still
names the right question.

## Second point (Lead, 2026-12-24)

Owner, on screenshots of «Discuss: Увесь беклог» right after its move from a pause: «Сесія проігнорувала питання після
автокомпакта»; «Так» to «Записати: після кастомного компакту сесія одразу цитує твоє питання, навіть коли відповідь ще шукає?».
The first text after the load opens with his message as a one-line quote, a status line included, and says the answer is being
looked for; a later «Без змін» or count line does not hide it. The same for each kept [owner] message and for a forced move's
carried ones. Done in `LOAD_HEAD` (`autostart-gate.py`) and `Get-GoCarryOver` (`watch-servers.ps1`); the Lead's reply check
lets the quote with a status line through.

Status: built; reviewed, the whole test run is left.

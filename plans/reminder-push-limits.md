# Reminder pushes: only while they help, repeat rarely, never at night

Status: done 2026-12-11. Spend: no paid API calls.

## Owner's words (2026-12-11)

- Asked why a reminder push came for a session that had waited 800 min: «Нащо ти кинув сповіщення? Пуш.»
- «так» to: «Записати: повідомлення-нагадування лише перші 60 хвилин очікування?», adding «але якщо питання дійсно
  потребує вирішення то можна повторювати кожні 10 годин потім».
- «так» to: «Записати: повтор нагадування раз на 10 годин, поки сесія чекає на відповідь? (може прийти вночі)
  Рекомендую: так - лише коли без відповіді робота стоїть.», adding «і звісно, що не треба кидати повідомлення в нічний час».

## Cause (reviewer, 2026-12-11)

`plugins/dev-kit/scripts/sessions.py` `stale_sessions` (about line 1449-1470) reports any wait of 20+ min with no top
limit; the wait was first seen at 800 min, and the Lead's skill («Reminder push» and the `stale:` bullet in «Wake-up»
of `plugins/dev-kit/skills/project-lead/SKILL.md`) pushed it.

## Task

1. The first reminder push for a wait only while it can still save the session's prompt cache: wait under 60 min
   (Watcher side: a top limit in `stale_sessions`; skill side: the Lead pushes only when N < 60).
2. Repeat: while a session stands and cannot go on without the owner's answer (an urgent queue item, ❗), remind
   again every 10 hours of that wait. Not for a session that asks and goes on.
3. Night: no reminder push between 23:00 and 08:00 local time (Lead's choice of hours); a repeat due at night goes at
   08:00.
4. Update the skill text, the event-line docs and tests; bump dev-kit with its release mark.

## Success criterion

Tests show: a wait first seen at 800 min gives no push; an urgent wait gives a repeat at 10 h; nothing is pushed
between 23:00 and 08:00.

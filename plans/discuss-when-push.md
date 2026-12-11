# Discuss: when sessions send phone pushes

Status: discussion started 2026-12-11 by the Lead on the owner's ask.

## Owner's words (2026-12-11, Lead chat)

«Напомни, по яким причинам ми шлемо push-нотифікації. Створи про це. Discussion треба обговорити, коли ми шлемо
нотифікації. Зараз є проблема, що шлються нотифікації, навіть коли контекст там біля 100 тисяч токенів, це не є
терміновим для дискашена про навчання, куди я регулярно і так повертаюся.»

## Pushes today (from plugins/dev-kit/skills/project-lead/SKILL.md, «Owner queue and critical items» and «Wake-up»)

1. Lead, critical item: a session cannot go on without the owner, a session crashed, a risk to data or money; once
   when the queue goes from no question to one.
2. Lead, reminder push: a session waits on the owner; first only under 60 min of the wait (to save the session's
   prompt cache), repeat every 10 h for an urgent wait, never 23:00-08:00 (dev-kit 0.1.225, 2026-12-11).
3. «Discuss:» and «Interaction:» self-push: 40 min after the session's last reply with no owner message, one push
   «чекаю на тебе» (the cache lives about 1 h; docs/features/fewer-pushes.md).
4. Watcher push requests (a failed move, a schedule missed and similar).
5. Project push kinds from a profile (for example Job's worthy vacancies).

## The problem he names

Pushes come even for a talk he returns to anyway (the learning talk in Job), where the cache saving is not urgent;
the context there is about 100k tokens.

## Open for the talk

Which pushes stay, for which sessions, by what rule (urgency, cost of a cold cache, the owner's own habit of
returning), and how a session knows. Not agreed yet.

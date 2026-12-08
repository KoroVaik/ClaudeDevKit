# Discuss: Пуш-повідомлення

Status: discussion started 2026-12-08 by the Lead on the owner's ask.

## Owner's words

2026-12-08, in the Lead's chat: «Запусти о говтрення пуш повідомлень. Їх треба зменшить, бо надто часто. Також коли
сесія кидає пуш то пише після цього Без змін»

## Lead's note

Push sources today (to check in the talk): the Lead's critical-item and reminder pushes (project-lead, "Owner queue and
critical items"), the 5-minute self-push of «Discuss:» and «Interaction:» sessions, the Watcher's push requests, test
pushes. After its own push a session may get a host demand for visible output and answer «Без змін».

## Success criterion

The owner's «так» to a short plan, with every agreed point in «Owner's approval» below, detailed enough for a Manager
to build without him.

## Owner's approval

Agreed 2026-12-08 in «Discuss: Пуш-повідомлення». Goal: fewer «сесія чекає» pushes. Data (store of records and
transcripts, 2026-12-06..08): 53 pushes; 23 were the 5-minute self-push of «Discuss:»/«Interaction:» sessions; of 45
Lead pushes read, 41 were the `stale:` reminder for such sessions (the same wait pushed twice), 4 were «N питання чекає».

1. Self-push of a «Discuss:» or «Interaction:» session: after each reply that waits on the owner the one-shot timer
   is 40 minutes, not 5 (text stays `<session name>: чекаю на тебе`, under 200 characters); an owner message
   cancels it, as now. Change it everywhere the 5-minute timer is written: `plugins/dev-kit/skills/project-lead/SKILL.md`
   ("Start a «Discuss:» session", the first prompt it gives and the self-push sentence there; "Reminder push"),
   and any other rule, prompt template or doc that names the 5-minute self-push (grep «5-minute», «5 хв», «self-push»).
2. The session's push failed only when the tool call itself returns an error (`is_error`). Any «Not sent ...» answer
   (owner at the screen, push turned off) and «Mobile push requested» count as done: no backup, since the owner is at
   the screen or the push was handed over (the store showed 0 push errors in 2026-12-06..08). A push that was requested
   but never reached the phone is not backed up; the owner accepted «лід тіки коли сесії не змогли». On a failed push
   the session sends the Lead one message asking for the push (a new kind in `plugins/dev-kit/messages.md`, or an
   existing kind if one fits).
3. The Lead, on that message, pushes once: `L: <project>: «<session name>» чекає 40 хв - кеш згорить за ~20 хв`;
   several such messages in one wake-up make one push naming the first and adding «і ще <N>», as the reminder push
   does now. Without that message the Lead's reminder push on a `stale:` line no longer fires for «Discuss:» and
   «Interaction:» sessions: change "Reminder push" (`plugins/dev-kit/skills/project-lead/SKILL.md` about lines 396-409,
   its "waits on the owner" sentence and its Why line about the backup) and the `stale:` handling (about lines
   1073-1075). The `stale:` line itself and the owner queue stay, so the Lead still knows the session waits. For other
   sessions that wait on the owner (20 minutes) the reminder push stays as it is. The critical-item push
   («N питання чекає на тебе», crash) stays.
4. «Без змін» after a push stays (owner: «Прибрати Без змін не вийде гадаю»); nothing to build there.
5. Update the owner-facing feature text: `docs/features/fewer-pushes.md` (new, short: one push per wait, after
   40 minutes, from the session itself, the Lead only as backup) and the feature «Hand work to the project lead»,
   section «Critical items reach your phone», where it describes reminder pushes.

## Talk notes

- 2026-12-08, owner: «Без змін» after a push stays (he thinks it cannot be removed); the goal is fewer «сесія чекає» pushes.
- Facts (investigator, store of records, last 3 days): 53 pushes; 23 are the 5-minute self-push of «Discuss:»/«Interaction:»
  sessions, 30 from Leads; the Lead's 40-minute reminder pushes again for the same wait.
- 2026-12-08, owner «Так»: one push per wait, not two (no Lead reminder on top of the session's own push); delay
  «не 15 а 20. Або навіть всі 40» - open, asked which.
- 2026-12-08, owner «Ні. Сповіщення через 40хв»: the one push per wait comes after 40 minutes of silence.
- 2026-12-08, owner «Сесії пушать, а лід тіки коли сесії не змогли»: a «Discuss:»/«Interaction:» session pushes itself
  after 40 minutes of the owner's silence; the Lead pushes for it only when the session's push failed (tool refusal or
  error; the session tells the Lead). The Lead's own 40-minute reminder for such sessions goes otherwise.

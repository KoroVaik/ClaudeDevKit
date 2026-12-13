# Fewer pushes

Epic: [Work through a project lead](../epics/work-through-a-project-lead.md)

## Purpose
You get each «сесія чекає» push once, at a moment that fits how urgent the wait is, never two for the same moment. Owner, 2026-12-08: «Їх треба зменшить, бо надто часто».

## Rules
- A talk («Discuss:», «Interaction:») is quiet unless the Lead marks it critical: another session or another project's
  Lead stands until its result. The Lead may set or take off the mark at any point. Owner, 2026-12-11: «ліду потрібно
  там комусь віддати результат роботи цієї сесії, щоб хтось інший продовжив роботу».
- A quiet talk sends no 40-minute push, whatever its size (the watcher compacts a big idle talk anyway). It pushes 5 hours
  after its last activity, then about every 24 hours from it, spread, until you close it or say you want no pushes for it.
- A critical talk pushes after 40 minutes of your silence, then 5 hours after, then daily.
- A Manager waiting on you never pushes itself; the Lead pushes for it after 40 minutes, 5 hours, then daily, naming it.
- Night 23:00-08:00: a 40-minute or 5-hour push moves to the morning; a daily one comes earlier, about 22:00.
- Every critical item (a crash, an urgent question, a risk to data or money) gets its own Lead push, even before you
  answered the earlier one. Owner: «на кожну проблему свій пуш від ліда».
- One format: «<who> <what> <how long> · <what is needed>»; a session about itself: `чекаю 5 год`; the Lead about another
  session: `«M: Каталог» - чекає 5 год`. No «відкрий Lead» tail: the push opens the sender.
- After a real push the chat says «Надіслано пуш (14:20)»; when the tool did not send it, the default «Без змін.».
- If a session's own push call fails, the Lead pushes for it.
- Unchanged: the watcher's pushes, projects' own push kinds, the shared minimum push format.

Details: [plans/discuss-when-push.md](../../plans/discuss-when-push.md), «Owner's approval».

Rules for the agents: `plugins/dev-kit/skills/project-lead/pushes.md`, "Reminder push", and `plugins/dev-kit/skills/project-lead/discuss.md`, "Start a «Discuss:» session";
the `ПУШ` kind in `plugins/dev-kit/messages.md`.

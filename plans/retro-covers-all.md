# The retro reads talks with helpers and looks at what runs by itself

Handed over by «Discuss: Увесь беклог» (its plan `plans/discuss-backlog.md`, points 5 and 6, on branch `c/discuss-backlog`), 2026-12-24.
Feature: [Fix agent problems in the retro](../docs/features/fix-agent-problems-in-the-retro.md). One Manager builds both parts: they share the picking, the
cap and the report.

Status: not started.

## 1. The retro reads talks between a session and its helpers (approved, build now)

Owner, 2026-12-24, to the advice to leave it an idea because no loss was found in a few talks: «Давай додамо якийсь базовий розбір, тому що
все треба, ретро має покривати усе. І відкидати перевірку тільки за те, що проблеми не сталося, це помилка вижившого.» With his
idea of 2026-12-07 («при спілкуванні сесій з помічниками, тобто для всіх видів спілкування»).

What he gets: each retro run also reads talks of sessions with helpers and records a loss that came from the talk itself: work
redone because the brief was unclear or lacked a fact or a ban, a report read wrong, a brief replaced after the launch.

How (technical, settled by the session):

- Size: 245-544 helper launches on each busy day of 2026-12-17 to 2026-12-24, about 0.7-1.5M characters of briefs and reports a day,
  so not all are read. Read: every talk since the last run whose helper was sent back (a SendMessage to it), or whose task
  was launched again; plus a few picked at random among the others, spread over helper types, coders always among them.
  The random ones are his point: they show what no sign shows. Say in the run's report how many were read of how many.
- One item to the reader: the brief, the report, each send-back and what the session did right after. Today `rules-kit messages`
  skips helper files and sends to helpers (`plugins/rules-kit/scripts/retro.py`, about lines 464-470), and the whole-session read
  shows only a launch's short description (`scripts/retro_talk.py`, about 305-307).
- The kinds are the reader's `unclear order`, `missing fact`, `reversed order` (built 2026-12-24) plus `misread report`; the reader is `rules-kit:message-reader`, as for the letters. Leave out the retro's own
  helpers and one-line checks such as `dev-kit:question-reader`, except in the random part.
- A cap on items per run, so a busy week does not grow the cost; what the cap left out is counted in the report, never silent.

Success: on 2026-12-23 the picked set holds the sent-back coders («Storage commands», «System, services, logs, processes», «Republish over
human values»), the reader marks no plain defect of the code as a loss of the talk, and a random talk is in the set.

## 2. The retro looks at what runs by itself (approved, build now)

Owner, 2026-12-20 ([compact-waits-for-owner.md](compact-waits-for-owner.md)): «ретро має [...] більше уваги приділяти до автоматичних
дій, бо я їх не замічаю, відповідно токени витрачаються незамітно.» With his words of 2026-12-24 in part 1: the retro covers everything.

What he gets: each retro run names automatic work that was needless or cost much: moves after a compact, wakes by the Watcher, scheduled
runs, helpers started by a rule.

How (technical, settled by the session):

- The sign for moves after an idle compact (built 2026-12-24) covers the moves. First list which of the other three kinds have a sign today and which have none; build only what is missing.
- Same way as part 1: every action with a sign (a turn that ended with no result, a cost far above the usual one of its kind) plus a few at
  random of each kind, with a cap and an honest count.

Success: on the week of 2026-12-17 the retro names the kinds with their counts and cost, and at least one random action of each kind was read.

When done: remove the task's line from PROGRESS.md, "In flight", and this file.

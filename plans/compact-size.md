# The size and the rate of compacts

Task of «M: Розмір і частота компакту». Feature: [Catch wasted work](../docs/features/catch-wasted-work.md), "A compact in a talk"; the payback figures: [custom-compact-payback](../docs/findings/custom-compact-payback.md).

## The owner's words (2026-12-31, 02:35, with a phone shot of «Interaction: Розробка додавання точок»)

«Давай коли робить кастомний компакт то буде вказувать скіки зайнято токенів на той момент, щоб розуміть що воно там компактить взагалі. Доречі цій сесії здається надто часто компакт робиться»

## Part 1: the tokens in the notice (his request, build it)

- The last line of a talk: «**Кастомний компакт:** за хвилину, зайнято 345 тис. токенів» («**Custom compact:** in a minute, 345k tokens in use»); while own work holds it: «... після цієї роботи, зайнято 345 тис.
  токенів». The figure is the context at that moment, by the way `dev-kit-sessions fill` counts it, given by the hook, never guessed by the session.
- The Lead's own line: «Компакт: 345 тис. токенів (30 с)» in the grey form (at most 36 characters), in place of «Перезапуск: кастомний компакт (30 с)».
- The figure moves by the turn, so the hook must not send a reply back only because the number differs a little.
- Every reader of these lines follows: `compact_talk.py`, `compact-notice.py`, `question_count.py`, `unchanged_line.py`, `lead-reply-form.py`, the Watcher, tests, skills, docs (search, this list may miss some). A session on the old text must not break.

## Part 2: too many compacts (his remark, checked: he is right)

Checked by the Lead in the transcripts and `servers.log`. Moves of that session: 2026-12-30 at 19:17, 21:21, 22:37, 23:36, 2026-12-31 at 01:33, 02:25. The limit is 33% of 1M. Each new chat starts at ~78 thousand, and
passes 250 thousand after 4 min (`39aa08ad`, 22:36:55-22:41:20 UTC), 12 min (`cab2c536`) and 3 min (`3346b13b`). The growth is mostly the main session itself reading code, plans and logs by `cat` and `sed`, 7-29 thousand characters a
call, often the same files as in the chat before; the `dev-kit:manager` skill (~45 thousand characters) and the handoff come on top. So about 80 thousand of the limit are left for the work.

1. Count it on more moves of several sessions (talks, Managers, Leads): the size at the start, after the reload, and what the reload read; which of it the chat before had read already.
2. Find the smallest fix of the main cause. To weigh, none taken as right: the load step of `continue-work-in-another-context` (a personal skill in the owner's global folder) sends the re-reading of code to a cheap helper; the handoff
   carries the code places and facts the next step needs; the first load reads less; another limit for a session whose work needs much code in view. The agreed floor of 150 thousand stays. Weigh the cost in units and what is lost for the work,
   not only the number of compacts.
3. Prove it on past moves as far as a replay can. A rule edit goes through the approver of the edit-rules slot. Raising the limit spends more of his weekly limit: that comes to the Lead first, with figures.

Limits: nothing is written to the session of Prishch or its files.

## Success criterion

Part 1: tests pass and a real or replayed notice of each kind shows the right figure. Part 2: a table with the cause, and a fix with its expected effect, or a plain word that none is proved. Part 1 may be handed in first, alone.

## State (2026-12-31)

- Part 1 built: `compact_talk.sized` and `is_notice` (the hook gives the figure; up to 50 thousand off is let through), `dev-kit-sessions handoff line` for a Lead's own line. The rule edit is approved.
- Part 2 measured: [the finding](../docs/findings/custom-compact-payback.md), "Why some sessions compact too often". The cause is new reading of code by the session itself; repeats are 29% of it, and a better handoff could spare about 15
  thousand tokens a chat at most (not proved, so not built). Sending the reading to a helper cannot be replayed: agent-kit's rule already asks it over 100 lines, and the session did not follow it.
- Proposed: a session that holds over 200 thousand tokens after its first 20 calls since a move gets the limit 45% in place of 33%. The Lead said yes to 40%, as a trial (2026-12-31). Built; this file and its scripts stay until the check of the trial in the backlog.
- Part 3 built. The rule edit is approved (a first reject found that the end of a talk dropped the owner's own compact, and that a Manager told «Не зливаю» counted as working; both mended).
- Spend: ~0.4% of the weekly limit, estimate; API: 0 USD.

## Part 3: no compact of a talk at its end (from the Lead, 2026-12-31)

His words, 03:01, with a shot of «Discuss: Пошук корисних ідей»: «Компактить немає сенсу вже дефакто завершену розмову». That talk asked «Це все, що хотів обговорити?» at 02:57:33, got `FILL self` 20 s later and was cleared at 02:58 (346 thousand tokens).

- The sign is read by script from the last reply (`compact_talk.ended`): `asked` (the one open question is «Це все, що хотів обговорити?» or «Закриваємо?»), `closed` («Обговорення закрито», «Сесію закрито», a Manager's line «Lead merges, closes» after its whole `ГОТОВО`).
  His next message or a `ВКАЗІВКА` of the Lead (but «Не зливаю») opens the talk again, and the usual limit holds.
- FILL: `check` gives no line, a held one is dropped at delivery. A `--go` given before the end is dropped with its marker and its `fill` mark. A compact he asked for himself still runs: only a go that answers an ask of the Watcher is dropped (`--by-watcher`).
- MOVE idle, by figures of 117 such questions since November: 107 were answered within 50 minutes, 10 were not. A late «Так» on a cold cache costs about twice the context (419 thousand units at 222 thousand tokens, some 700 at 346); a pause costs
  129 for the notes and about 184 for the first 8 calls of the new chat, 313 together. So it pays above some 160 thousand tokens when the answer does come late; of the 10, at least 3 did in the same chat, and 4 were moved.
  So an `asked` talk is still paused at 50 minutes (its chat stays readable), a `closed` one is not: no answer is awaited there.

Scripts of the measurements, for the backlog check of the trial (from `plans/compact-size/`; state files go to a scratch folder): `scan_moves.py <s.pkl>` (chats of 9 days), then `reread_and_cost.py <s.pkl> <this folder> <r.pkl>`, then `limit_table.py <r.pkl>`; `late_yes.py` alone (4 min, in the background).

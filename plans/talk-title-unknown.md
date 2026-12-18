# Talk: the «(?)» mark of a session title after a postponed question

Owner's words (2026-12-18, in «Scheduled: Вакансії»): «Зараз в назві сесії вказано що невідомий статус, хоча питань до
мене ти не маєш. Потрібно фіксити»; «Птпроси дев кіт запустить діскашен про це».

What happened: that session had one question under «Раджу погодитись» (put three applications into Joblog). The owner
answered «Поки не біля пк»; the session answered with plain text and no question («Добре, відкладаю Joblog... Напиши
«Joblog», коли будеш біля ПК»), then «Це все?» - «Так, на сьогодні все...». The title stayed
«(?) Scheduled: Вакансії».

Cause (read in the code by that session; the Lead saw the same functions, did not replay it): `fold()` in
`plugins/dev-kit/scripts/title_count.py` sets `?` on an owner answer that is no yes or no, and a reply with no question and no label of
`SETTLED_RE` leaves it there. It is documented behaviour: [the feature](../docs/features/session-titles-show-state.md), doubt = `(?)`.

To talk over:
- What the title shows when the owner postpones a question («потім», «поки не біля пк»): the bare name, the number, or
  a mark of its own. Risk of the bare name: a question really forgotten drops out of sight.
- Whether the session then writes a labelled line the script already reads («Чекаю на тебе: ...» or its «нічого» form).
- The wider case: about one free-text answer in four ends as `(?)` in the replay of 7 days
  ([the first talk](discuss-session-titles.md), «Owner's approval», point 5). The owner's earlier words: «краще невідомий ніж хибний».

Success criterion: the owner agreed what the title shows after a postponed question and after a free-text answer; the
replay of past talks shows fewer `(?)` with no wrong number.

## Owner's words in the talk (2026-12-18), not yet agreed point by point

The scope grew from the postponed question to the whole mark and to the form of a session's replies:
- A number = open questions to him. A `?` = the script failed to tell. One question recognised and another not: `1`,
  not `?` («одиничка більш інформативна, ніж знак питання в назві»).
- An urgent question adds `!` to the number.
- A state for «the session works now», an angle bracket inside the brackets («типу код працює»).
- For this sessions answer strictly by template. Questions may stand in two sections (the work, rule updates); after
  them the reply always ends with one line holding the number, «чи погоджуєшся ти з моїми 3 рекомендаціями».
- Questions that are not yes/no are also counted in that last line; the wording is to be talked over separately.

Replay of 7 days (347 sessions, script in the job's tmp): 27% of the replies after an answer to an open question left
`?`: 301 free-text answers, 151 plain questions outside a block. Of 60 free-text cases sorted by hand about a third were
real answers, the rest side remarks or questions back; only 2 postponed questions were found.

Lead, 2026-12-18: the wider scope is taken. `c/ideas-1218` already changes agent-kit "Questions to the user" (agreed by
the owner, do not ask again): a new question is shown with every open one, numbered through, and ends with
«Приймаєш мої поради до обох?» («усіх» for three or more); a request to act is plain text «Зроби:». Build the last line
on that text, only after it is in main; merge main before the build.

Owner, 2026-12-18: «якщо в сесії нічого не чекає, то в дужках писати букву Z, типу спить»: a session that neither works
nor waits on him is titled `(Z) <name>`, so a bare name is left only for a session the script does not follow.

Agreed, 2026-12-18 («Окей», «О, непогано придумав»): the number is read only from the reply's last line, no line = `(Z)`,
`(?)` = this mechanism broke. The last line: «**Чекаю на тебе (3):** приймаєш мої 3 поради?»; for one «**Чекаю на тебе
(1):** приймаєш мою пораду?»; mixed «**Чекаю на тебе (5):** приймаєш мої 3 поради? На 2 інші питання відповідай
словами.»; none with advice «**Чекаю на тебе (2):** відповідай словами.» The number in brackets is the title's number.
Owner's request: `(!?)` = something critical broke in the session apart from this mechanism; he looks at it first.

Owner's «Так», 2026-12-18: `(!?)` shows only when the session cannot go on without him.
Breakages a script tells for sure (investigator, 2026-12-18): a registered active session with no live process, not
stopped on purpose and with no hold (it is normally restarted in about 90 s, so the mark comes after 10 min); a last
transcript entry with a Claude error: `invalid_request` safeguards stop (never heals, at once), any other error still last
after 10 min with the session idle. Not marked: the usage limit (the watcher wakes the session after the reset), long
work (a hang has no sure sign), a session stopped or finished on purpose. With the login expired the title cannot change either.
Checked live: a title PUT works after `claude stop` (the app session is then archived, so the sweep must not mark it).

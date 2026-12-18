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
Crash checked live too: a killed process leaves the app session active and its title can be set.

Owner's «Так», 2026-12-18: `(!?)` shows in exactly these three cases: crashed and not back in 10 min; Claude refused to go on with the talk; an error of Claude last for over 10 min.

## Owner's approval

Agreed in the talk of 2026-12-18; state: approved, not built. What the owner gets: a session's title says at a glance how
many questions wait, whether one is urgent, whether the session works, sleeps or broke, and the same number stands in
the last line of the session's reply.

### The marks (agreed)

| Title | Meaning |
|---|---|
| `(3) <name>` | three questions wait on him |
| `(3!) <name>` | one of them is urgent |
| `(3>) <name>`, `(3!>) <name>` | questions wait, the session works on |
| `(>) <name>` | the session works, nothing waits on him |
| `(Z) <name>` | it neither works nor waits on him («типу спить») |
| `(?) <name>` | this title mechanism broke: the script cannot read the session |
| `(!?) <name>` | the session itself broke and cannot go on without him |
| `(M) <name>` | the owner started it himself; never changes, nothing else is done with it |
| `<name>` | the script does not follow this session |

`(?)` and `(!?)` stand alone, without a number or `>`; `(!?)` wins over `(?)`.

### The last line (agreed)

1. The number comes only from the last line of a session's reply, which the session writes while any question is open:
   - «**Чекаю на тебе (3):** приймаєш мої 3 поради?»; one: «**Чекаю на тебе (1):** приймаєш мою пораду?»
   - mixed: «**Чекаю на тебе (5):** приймаєш мої 3 поради? На 2 інші питання відповідай словами.»
   - none with advice: «**Чекаю на тебе (2):** відповідай словами.»
   - urgent: «**Чекаю на тебе (3!):** приймаєш мої 3 поради?»
   The line counts the questions of both sections, the topic and the rule edits. It replaces «Приймаєш мої поради до обох?».
   A bare «так» to it accepts every advice; the questions answered in words stay open.
2. No such line: nothing waits. A question the owner postponed («потім», «поки не біля пк») is not counted and not asked
   again; the session says in plain text how he can return to it («Напиши «Joblog», коли будеш біля ПК»).
3. While a question is still open, a reply that does not repeat it still ends with the line.
4. Only the number and `!` are written by the session; the script sets `>`, `Z`, `?` and `!?`.
5. Urgent = the work stands until he answers. A session that asks and works on writes no `!`.

### When `(!?)` shows (agreed)

Crashed and not back by itself in 10 minutes; Claude refused to go on with this talk (the safeguards stop); the session
stands on an error of Claude for over 10 minutes. Not the usage limit. With the Claude login broken no mark can be set.

### Settled by the session (follow from the points above; the Manager may improve the how)

- Every question counts, the next-step and «Закриваємо?» ones too. A request to act («Зроби: ...») counts as one; its
  last line is «**Чекаю на тебе (1):** підтвердження "+"» in place of «Чекаю на підтвердження "+"». A question with
  buttons keeps its count from the tool call.
- A Lead's number is its whole queue, its last line «**Чекаю на тебе (6!):** приймаєш мої 2 поради? Ще 4 питання в
  черзі.», in place of «і ще N питань» and the closing question; its forced line «Чекаю на тебе: відповідь на N питання» takes the
  same number form.
- Forgetting is guarded twice. A Stop hook sends back a reply that holds a question (a question block or a last line that
  ends in «?») and no last line, or a line whose number differs from the questions shown plus those still open; the session sends only the
  missing line. When the owner writes while questions are open, a prompt hook adds one short note «N questions were open:
  end with the line if any still is», so no second turn is needed.
- If the line is still missing, the script counts the questions it recognises, at least 1 («одиничка більш інформативна»),
  never `?`. A session on old rules is read the same way until it restarts.
- A bare answer to advice questions clears them at once, as now; any other message leaves the number until the next reply.
- `>` comes from the prompt and Stop hooks and is repaired each minute from `~/.claude/sessions/<pid>.json` `status`
  (`busy` or `shell`) and the job's `inFlight` (its own helpers and background tasks); it is set only after about 10 s of work, so short turns do not flicker
  and the API gets fewer calls.
- `(!?)`: the signs are in "Breakages a script tells for sure" above. Never for a session stopped on purpose, closed,
  finished, on hold or archived in the app.
- Push texts keep naming the question, not the last line; a push title carries the marks. English forms go into agent-kit's
  default values.

### Places

dev-kit: `scripts/title_count.py`, `self_push.py`, `unchanged_line.py`, `sessions.py` (`unchanged`), `hooks/title-count.py`,
`hooks/lead-reply-form.py`, `skills/project-lead/SKILL.md` ("The question window"), `pushes.md`, `interaction.md`,
`skills/discovery-round/SKILL.md`; agent-kit: `rules.md` ("Questions to the user", "Rule edits", "Message forms"),
`values.json`, a hook; pc-kit: the watcher passes what it knows of a crash. Rule text goes through the `edit-rules` slot.
Outside the repository: the owner's `~/.claude/agent-kit.json` (`accept_both`, `request_fallback`, `waiting`) and global
`CLAUDE.md`: the Lead's step. Feature file: `docs/features/session-titles-show-state.md` is rewritten to these rules.

### Success criterion

- Joblog case replayed: «Поки не біля пк» and a reply with no question give `(Z)`.
- The 7-day replay (`?` now after 27% of answers) gives no `?` for a readable transcript; a sample of 60 shows no reply
  with a recognised question titled `(Z)`.
- A throwaway session shows `(>)` while it works, `(1)` after a question, `(Z)` after the answer, and `(!?)` 10 minutes
  after its process is killed with no restart.

Who builds: a new Manager started by the Lead (three plugins and more than two briefs).

### Precise points from the closing check (win over the lines above)

1. The fallback count applies only when that same reply holds a recognised question; no line and no question is `(Z)`.
   Launch, status, news and no-change lines leave the number as it is, and the Stop hook skips them.
2. The "crashed" case of `(!?)` covers every background session, whoever started it: the job's `state` is `crashed` or
   `failed` for over 10 min with no live process (for a registered session also: active, no process, no hold). Never for one stopped on purpose,
   closed, finished, on hold or archived, nor for a job that ended before this feature is installed. The test session of the success criterion
   is a background one with its restart blocked. `(!?)` clears on the next live process or normal reply, and the earlier number returns.
3. The Stop hook sends a reply back only when the line is missing or its number is below the questions shown in that reply.
4. A bare «так» to a mixed line takes off only the advice count: `(5)` becomes `(2)`. Partial answers («1 так») and every
   answer to a Lead wait for the next reply.
5. A yes/no question with no advice («Закриваємо?», «Це все, що хотів обговорити?», a reading check): «**Чекаю на тебе (1):** так чи ні?».
6. The Lead's forced line: N is the whole queue, the time stays: «**Чекаю на тебе (6!):** ... (з 14:05)»; the sentence of
   `SKILL.md` "Forced output" that says "never the queue size" is replaced.
7. More places: `plugins/pc-kit/scripts/sync-app-titles.py` (it accepts only a number or `?` before a name),
   `plugins/rules-kit/scripts/talk.py`, `docs/features/lead-messages-to-the-owner.md`, `one-look-for-service-lines.md`,
   `fewer-pushes.md`, the tests of every changed script.
8. The line is a named exception to these agent-kit rules: an open question is never repeated, «Без змін» as the whole
   reply, the lone rule-edit form; in a scheduled run «так / ні» stands just above it.
9. A session stopped by the usage limit, or waiting on a question with buttons, shows no `>`.

### The sessions the owner starts himself

Owner, 2026-12-18: «Давай усім моїм сесія позначку М, тобто мануал, тобто це я запустив і більше не міняй. Такі сесії варто архівувати
після роботи». Their title is `(M) <name>` and never changes: no number, `!`, `>`, `Z`, `?` or `!?`.
- His = a running session with no job file (`~/.claude/sessions/<pid>.json` without `jobId`: the desktop app, a terminal, the phone),
  save PC Service. A background session (a Lead's, a scheduled one such as «Scheduled: Вакансії», a retro, docs) keeps the marks of the table.
- The file gives the bridge id and the name while the session runs. Checked live with his yes: a title set through the API on a
  running desktop-app session stayed for 45 s and the stored name stayed bare. The promise is the phone's session list; the desktop app's own
  list may keep its local title.
- Nothing else touches them: no archiving, no number, no check. Owner, 2026-12-18, asked whether to archive after his «так» to closing:
  «Якщо я сам стартонув сесію то вони уже не частина процесу того що веде лід, тому їй треьа позначить і ігнорувать».
  He archives them himself. The last line of a reply still applies there as a common agent-kit rule; only the title ignores it.
- Checked live: a background session killed in mid-work gets `state: crashed` in its job file whoever started it, and the host
  restarts it by itself in under 15 s (point 2).
- The script does it all, no Lead and no tokens.
- The script sets `(M)` once per session, tries again only while that call fails, then never reads or repairs it; a later rename by
  him stands. `sync-app-titles.py` accepts `(M)` too. A background session keeps the marks of the table, even one he started.
  A bare name is left to PC Service and to his session before its first mark.

## Build notes (branch c/title-marks-build, 2026-12-18)

Spend: ~1.1% of the weekly limit, estimate; API: 0 USD.

How it is built:
- One reader of a reply, `plugins/agent-kit/scripts/question_count.py`; dev-kit's `title_count.py` loads it by path.
- The Stop and prompt hook is `plugins/agent-kit/hooks/question-line.py`. It acts only in a session whose transcript holds
  the heading «## The count line» from a SessionStart text, so a session on old rules is never sent back; an error passes.
- Wording in new keys of `values.json` (`count_line`, `count_one`, `count_mixed`, `count_words`, `count_yes_no`, `count_request`);
  `waiting`, `request_fallback`, `accept_both` are no longer read. Before the Lead's step the rules show the English
  defaults, which every reader knows too; after it, the Ukrainian ones.
- `!?`, `?`, `>`, `Z` and `(M)` are set in `title_count.py`; the watcher passes only a hold (env `DEV_KIT_HOLD`).
- `dev-kit-sessions unchanged` repeats the window's own count line with its time; a window with no line gets the old form.

Choices of the Manager:
- An answer that empties the number shows `(>)` at once, not after 10 s: the title changes anyway, so it is one call.
- Digits («1 так») are a partial answer in every session, so they wait for the next reply.
- A push test step (`**Тест пушу:**`) needs no count line.
- `(M)` waits up to 10 minutes while the session's name is still an automatic one (`nameSource: derived`).
- PC Service is told by the home folder plus `entrypoint: sdk-cli`; a phone session its server opens there gets no `(M)`.

### The Lead's step outside the repository (right after the merge)

`C:/Users/korov/.claude/agent-kit.json`, `values.templates`: delete `waiting`, `request_fallback`, `accept_both`; add

```json
"count_line": "**Чекаю на тебе (<N>):** приймаєш мої <N> поради?",
"count_one": "**Чекаю на тебе (1):** приймаєш мою пораду?",
"count_mixed": "**Чекаю на тебе (5):** приймаєш мої 3 поради? На 2 інші питання відповідай словами.",
"count_words": "**Чекаю на тебе (2):** відповідай словами.",
"count_yes_no": "**Чекаю на тебе (1):** так чи ні?",
"count_request": "**Чекаю на тебе (1):** підтвердження \"+\"",
"count_none": "**Чекаю на тебе (0):** нічого"
```

`C:/Users/korov/.claude/CLAUDE.md`, "Reply language", the last point: replace `"Waiting for confirmation"` with
`"**Waiting on you (3):** do you accept my 3 pieces of advice?" (the count line)`.

### Found in the live test: a woken session took the marked title as its name

A session stopped under the title «(2) M: X» and woken by `claude --bg --resume` made «(2) M: X» its own name, so prefix
checks («L:», «M:») and sends by name failed. The cause is already in main; with a mark on every title it would hit every wake.
Built: `title-count.py` on SessionStart (`resume`) sets the app title bare before the session reads it, the mark returns after
15-20 s; a prompt of a session that did take it over gives the bare name back; the script ignores a mark in a name. Facts:
`claude-facts.md`, "A woken session takes the app's title as its own name". Limit: a background session in a project that does
not enable dev-kit has no such hook.

### Checks

- Replay of 7 days (356 transcripts, 4677 replies): no `?`; the Joblog case gives `(Z)`; in a sample of 60 no reply with a
  question of a known form is `(Z)`. The misses seen were old one-line forms («...? Рекомендую: так», «+ або -»), now read too.
- Live, a throwaway session with this branch's plugins: `(1)` after a question, `(Z)` after «Поки не біля ПК», `(>)` in long
  work, its own name bare after each wake. Killed in mid-work with its folder moved away
  (job `failed`): `(!?)` on a check 11 minutes later, `(Z)` again after it was brought back. The `(>)`, `(1)` and `(Z)` were read in
  the real app; `(!?)` on a local copy of the API, and the check ran by hand: its "the PC was off" note, set by the gap between
  my two runs, was cleared first.
- Not seen live: `(M)` in the phone's list by this script (only against a local copy of the API), the Ukrainian wording (it comes
  with the Lead's step).
- Reviews: the rule reviewer and the code reviewer; their confident findings are fixed.

### For the Lead to know

- The daily list of «Scheduled: Вакансії» asks «На які подаємо? ...» in the middle of its text and ends with a code word. The
  script cannot see that question; the number shows only once the session writes the count line (the common rule asks for it,
  above or below the code word). If it does not, the Job project's skill needs the line in its list.

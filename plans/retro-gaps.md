# What the retro misses

Status: talk started 2026-12-04 in «Discuss: Що пропускає ретро».

Owner's words (2026-12-04, L: ClaudeDevKit): «Чи звертає увагу ретро на спілкування між сесіями? Це дуже важливо, бо часто сесії переписуються надто багато між собой, коли цього можна уникнути»; then «Обговорення. Схоже ретро багато чого ігнорує».

Checked by the Lead (2026-12-04): rules-kit's retro (plugins/rules-kit/scripts/retro.py, packets.py) counts only failed SendMessage sends between sessions, not their number or need. The Lead's open question «count first how many needless messages between sessions there were in a week» was folded into this talk.

## Talk notes

- Checked 2026-12-04: the retro's signs are fixed patterns; an owner correction needs a strong word, «?», «ще раз» or a repeat of his own message (packets.py:50-58), so a calm "ні, не так" is missed. Messages from other sessions count as "other" and get no check except a failed send. The process-mistake path (`~/.claude/docs/process-mistakes.md`) catches only what the session itself noticed.
- Checked 2026-12-04: a week had about 330 sends between named sessions; a sample put the avoidable share at about 20-30% (bare acks, repeated «редактор вільний?», «main moved, pull», ПРОДОВЖУЮ pings). Owner messages in a week: about 850, about 170k characters in all.
- Owner, 2026-12-04: «Потрібно якимось чином аналізувать всі повідомлення до сесії як від інших сесій так і від юзера. Від юзера звісно найважливіше, бо там часто я перепитую і пишу що щось не так»; «Повідомлення мої зазвичай короткі, тому можна аналізувать відразу пачками»; «заставить сесії спілкуваться використовуючи строго типізовані повідомлення, щоб потім аналізувати їх простіше і також сесії отримувачі легше сприйматимуть інфу».
- Checked 2026-12-04: `plugins/dev-kit/messages.md` already sets a kind word at the start of each message (ГОТОВО, ПИТАННЯ, ВКАЗІВКА...), but the body is free text and no hook checks the form.
- Owner, 2026-12-04: on «Частоту вкінці проговорим» - his messages are read by a model in batches; how often is open till the end. On strict typed fields «хз»; then «Ок» to: keep free text, but a send with no kind word, or a bare ack, is refused.
- Owner, 2026-12-04, new idea under talk: «щоб сесії спілкувались не напряму а типу шляхом лісенерів і івентів. Тобто сесія пише у файл іншой сесії повідомлення, а та інша сесія читає його коли їй зручно. А якщо повідомлення термінове то напряму. Це щоб зменшити кількість випадків коли посеред роботи сесія отримує сповіщення і вимушена відповісти замість того щоб доробити заплановане. Найбільший виграш для лідів, де чат засмічується постійно».
- Owner, 2026-12-04: on «щоб нічого не пропустить. Бо фолс позітіви гірші», then «Ок» to: a model reads all messages between sessions in batches too, as with his; a script only counts them.
- Checked 2026-12-04: the retro runs when the Pult watcher's `rules-kit due` says so (about every 3 days) and its scan reads only what was added to each transcript since the last scan (`retro.py` lines 31, 193).

Success criterion: the owner approves a short plan of which problems the retro must start to catch (messages between sessions first), written in this file's «Owner's approval» section in builder detail.

## Owner's approval

The owner agreed the goal of each point 2026-12-04 in «Discuss: Що пропускає ретро» (his words in "Talk notes" above and in each point). The finer details in each point (which sessions, what counts as a find, exemptions) are the session's own choice under that goal, made to keep his rule «нічого не пропустить»; builders may change them only to serve that rule. Builders: rules-kit (retro) and dev-kit (send check). Every rule text change goes through `rules-kit:edit-rules`.

1. **A model reads the owner's messages (rules-kit retro).** At each retro run, a cheap model (sonnet or haiku, builder's choice by a test on real batches) reads, in batches, every owner message added since the last run in every session of the project that the scan covers today (Lead, Managers, «Discuss:» sessions; not subagents, not «Retro:»/«Docs:»). Each owner message comes with the session's reply just before it, so the model sees what he answered. It looks for: the owner asking again or re-asking the same thing; the owner saying something is wrong, in any words (a calm «ні, не так» too, not only the strong words `packets.py:50-58` needs today); the session asking him again what he already answered; the session ignoring or misreading his words. Each find becomes a retro record (problem, session, transcript line, the owner's words) and goes the existing way: part-reader, rule fix, approver, replay. The owner's words: «Від юзера звісно найважливіше, бо там часто я перепитую і пишу що щось не так, тому на це особлива увага». The process-mistake notes file (`~/.claude/rules-kit/notes.md`) stays as is; a find that is already a notes line is not a second record.
2. **A model reads all messages between sessions (rules-kit retro).** At the same run, the same kind of model reads in batches every SendMessage between named sessions added since the last run (sender's transcript; sends to subagents are out), grouped by sender-receiver pair in time order. It looks for needless messages: a bare ack («прийняв», «ок»), a repeat of an earlier message, the same question asked again with the same answer (e.g. five rounds of «редактор вільний?»), a question the receiver could answer from files, a relay of something the owner already saw, a mechanical ping a script or flag could replace («main moved, pull»), a ПИТАННЯ with no ВІДПОВІДЬ. Each find becomes a retro record, as in point 1. A script also counts the messages per kind and per pair for the retro's report; the count only feeds the model and the report, it never makes a record by itself. Owner: «важливіше нічого не пропустить. Бо фолс позітіви гірші» - so the model reads all of them, not only those a script marks.
3. **When the retro runs (rules-kit due).** The retro is due after 100 new messages (owner's plus between sessions, counted since the last run in the project) or 3 days, whichever comes first; the existing due reasons stay. Owner: «А може краще не до інтервалів часу привязаться а до кількості повідомлень?», then «Так» to «100 нових повідомлень або три дні, що раніше». A weekly run is too rare: «Раз на тиждень це дуже рідко. Повідомлення швидко назбируються».
4. **A send without a kind word or a bare ack is refused (dev-kit hook).** A PreToolUse hook on matcher `SendMessage` refuses (permissionDecision `deny`, with a reason that says what to fix) a message to a named session whose text does not start with a kind word from `plugins/dev-kit/messages.md`, and a message whose whole content after the kind word is a bare ack. The body stays free text: no fixed fields (owner on strict fields: «хз»; then «Ок» to this). Sends to subagents (hex ids) and the Pult watcher's machine lines are not checked; `messages.md` gets the rule line. Checked live 2026-12-04: a PreToolUse hook with matcher `SendMessage` gets `to` and `message` in `tool_input` and its `deny` stops the send, the reason reaching the model; it did not fire under `claude -p --safe-mode`. The hook must read stdin as UTF-8 (the test read Cyrillic as mojibake on Windows).

Builder details settled by the session after the closing check:
- The 100 messages are counted per project (the retro is per project). At last week's rate the busiest project hits it about daily; that is intended («Повідомлення швидко назбируються»), and a retro run cost under 1% of the weekly limit per project last week (`spend-kit stats --detail tasks`, 2026-12-04).
- A named session for the hook: a `to` that is not a bare hex subagent id (the scan of 2026-12-04 told them apart by that pattern) and not a `uds:` pipe.
- A bare ack for the hook: after the kind word and ` - `, the text is only one of «ок», «ok», «прийняв», «прийнято», «зрозумів», «дякую», «+» (case and closing punctuation ignored). ПРОДОВЖУЮ and ЧЕКАЮ pings stay allowed by the hook; point 2's model judges whether one was needless.
- Model choice in points 1-2: the cheapest model that finds every owner correction in a hand-marked batch of one past week of one project (no miss), the owner's rule being that a miss is worse.

Out of this plan: messages through a mailbox file in place of a direct send is a separate backlog entry («Messages between sessions through a mailbox, not straight into the chat»).

## Build (M: retro-gaps-build, 2026-12-04)

Spend: see the last line of this section.

Design:
- Point 4: dev-kit hook `plugins/dev-kit/hooks/message-form.py` on matcher `SendMessage` (kinds read from the table of
  `messages.md`), test `tools/tests/test_message_form.py`, rule line in `messages.md`. Done.
- Points 1-2, script: new command `rules-kit messages --project DIR [--batch N]` (retro.py). It reads, for the
  project's main transcripts (no subagent files, no «Retro:»/«Docs:» sessions), the lines added since the project's
  message cursor (`messages_cursor` in the project state: `{path: line count}`; a path with no cursor starts at
  `last_review`, else 3 days back by line timestamp). It collects owner messages (`parts.prompt_kind` "owner", each with
  the session's last assistant text before it, cut to about 600 characters) and SendMessage calls to a named session (`to`
  not a bare hex id or `uds:`; the `message` text and whether the send failed). It writes batch files under
  `<retro folder>/messages/<project folder>-<YYYYMMDD-HHMMSS>/`: `owner-<n>.md` (owner messages grouped by session in
  time order, each with a ref `<title (id8)> L<line>`, plus the session's notes.md lines of those days) and `sends-<n>.md`
  (sends grouped by sender session and `to`, time order, ref per send), and a `counts.md` (sends per kind word and per
  pair, owner messages per session). It prints the batch paths and a one-line count summary, and stores the new cursor
  as `messages_pending` in the project state; `done` moves it into `messages_cursor` (an aborted run reads the same
  lines again).
- Points 1-2, model: new agent `rules-kit:message-reader` reads one batch file; returns lines
  `<ref> | <find kind> | <why>` or `none`. Owner find kinds: `owner re-asks`, `owner says wrong`, `session re-asks`,
  `session misread`; send find kinds: `bare ack`, `repeat`, `same question again`, `answer in files`, `relay seen`,
  `mechanical ping`, `question without answer`. A find already in the batch's notes lines is not returned.
- Points 1-2, records: new command `rules-kit message-finds --project DIR --file ANSWERS` reads the readers' lines,
  writes each find as a finding line (`owner correction` for owner kinds, new kind `needless message` for send kinds)
  into `new/` of the project's own set, a problem record for it, and a part packet (the part of that transcript that
  holds the ref's line, general sign = the find) for `rules-kit:part-reader`; prints the packet paths. From there the
  retro goes the existing way.
- Point 3: `retro_reasons` gets two details: `<N> new messages` when the owner messages plus named sends since
  `last_review` reach DUE_MESSAGES (100), and `3 days since review` when `last_review` is DUE_DAYS old and at least one
  new message waits; the REVIEW_HOURS gate stays for the other details. The count is kept incrementally in the project
  state (`message_count`: `{path: [byte offset, count]}`, reset by `done`), so `due` every 15 minutes reads only new bytes.
- Retro skill step 1 runs `messages`, one reader per batch, `message-finds`, then `parts` as before; the closing
  `ГОТОВО` result line carries the count summary.

Model test (2026-12-04, one week of ClaudeDevKit, 179 owner messages; reference: an Opus labeller, disputes settled by
an Opus arbiter):
- Batches of 40: Haiku and Sonnet each missed about half of the reference, blatant ones included; at 12 per batch
  Sonnet caught them on a hand-cut sample. So `OWNER_BATCH` = 12, `SENDS_BATCH` = 20, and the reader answers every item.
- At 12: Haiku still said `ok` to «які ще збори що за херню ти пишеш!??!» (fails). Sonnet and Opus left 11 reference
  items each; the arbiter found 2 of them real corrections. Sonnet missed both (one not in the notes); Opus missed one,
  already a notes line. So the reader runs on Opus (low reasoning), the cheapest with no record lost.
- The reader first missed every finding a notes line held (it dropped them); now it marks them `| noted` and
  `message-finds` only counts them.
- The Lead chose Opus for the reader on 2026-12-04 (the plan takes the cheapest model with no miss; the test showed Opus).
- Known, not from this task: `test_retro` `test_old_statuses_are_read_as_the_new_ones...` fails on main too (a fixed date
  that has now expired).

Spend: ~2% of the weekly limit, estimate; API: 0 USD.

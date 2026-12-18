# Discuss: the title when a session waits for the owner's verdict with no question

Talk «Discuss: Коли сесія чекає на вердикт», 2026-12-18. Feature:
[Session titles show open questions](../docs/features/session-titles-show-state.md).

## The owner's words (chat of the Lead, 2026-12-18)

- 22:42: «Скажи, а інші сесії підхопили нове правило виявлення статусу для вказання в тайтлі сесії? Наприклад, сесія, в якій
  я зараз проводжу дизайн сторінки для проєкту «Жратва».»
- 22:44, after the Lead answered that it shows `(Z)` because nothing waits on him: «Але ж там чекається на мою відповідь,
  вердикт. Проаналізуй останні там переписки. І запусти дискашн краще, щоб я там продовжив це.»

## What the Lead found (checked in the transcript, read-only)

Session «Design: Виправлення перед пілотом» of Zhratva, transcript
`C:/Users/korov/.claude/projects/C--Users-korov-MyRepositories-Zhratva-design-sandbox/51aa23c0-ca3d-4ffe-ba8d-b31936e8f9da.jsonl`:

- 22:27-22:29: three replies end with «Чекаю на тебе (1)»: a number in the title.
- 22:31 and 22:37 (lines 1233 and 1307): the reply is «**Пофіксив:** ...» with a link and shots, with no question and no
  count line. The title is `(Z)`, "it neither works nor waits on you". In fact the session stands until he looks and says
  whether it is right: at 22:36 he did answer the first one («Трохи мені не подобається, що ...»).

So the title script works as agreed. The cause is the rule of a «Design:» session: `design.md` of the project-lead skill,
"Two messages per item", has the result message say what changed "with no ask from him", so nothing tells the title (or
him) that his verdict is waited for. Read that bullet with its reason before proposing anything: he agreed the short
messages himself.

## To settle with him

- What the title shows after a result he should judge (a number, or a mark of its own), and when it goes away: his next
  message, also one about another item, or his words that it is fine.
- Whether the result message itself says that it waits for his verdict, and how, without a question per item.
- Several results he has not judged yet: one or their number.
- Which other sessions have such waits (a test step in «Interaction:», a mockup, a report he is to read), and which not.
- Whether the pushes of a waiting session follow the same mark.

## Said in the talk (2026-12-18)

- Accepted («Зрозумів ти правильно»): `(Z)` only when a session waits for its next run or another's work; else a number. His
  meaning of the marks: «Z значить, що від мене нічого не потрібно. І, відповідно, сесія не виконує ніяку роботу, просто чекає
  на щось інше. Одиничка, звичайно, або любе число, коли є питання.»
- Accepted («Ну окей», to «Хай скрипт сам дивиться в листи сесії, кого вона чекає?»): when a session he talks with stops with
  no question, the script looks at the messages it sent to other sessions. One with no answer yet: `(Z)`. None: `(1)`. A
  session that waits for another and sent nothing must send one message, once for the whole wait. A usual reply to him needs
  nothing extra from the session. A Lead and the sessions that work without him keep `(Z)` when they ask nothing.
- Settled from his words: any message of his takes the number off, as today; a result message stays short, with no count line.
  Several results he has not judged are `(1)`. A postponed question («поки не біля пк») still gives `(Z)`, as agreed before.
- Accepted («Okay.»): no phone reminder while the session waits for another session. His question before it: «Чому це робиться
  через зчитування назви, а не через якусь централізовану перевірку чи сесію, в якому стані сесія?»; so one shared check gives
  the state, and the title and the reminders both take it from there.

## Owner's approval

Agreed in this talk on 2026-12-18. Builder: this session, through helpers (no screen, no paid call, this repository only).

1. **One state check.** One function gives a session's state: works, waits for the owner (with the number and `!`), waits for
   something else, needs nothing. `title_count.py` (the title) and `self_push.py` (the reminders) both take it from there;
   neither reads the title's mark. No model call and no tokens.
2. **The number after a result.** A session the owner talks with («Discuss:», «Design:», «Interaction:») that stopped, with
   nothing of its own running and no question or count line in its reply, waits for the owner: `(1)`. So after «Пофіксив» the
   title is `(1)`, also when several results are not judged yet. A reply with a count line keeps that line's number.
3. **It waits for another session: `(Z)`.** The check looks at the messages the session sent to other sessions, by the mailbox
   and by SendMessage, counting only those really sent (the command's or tool's result says so; `--text-file` letters too). A
   `ПИТАННЯ`, `ЗАСТРЯГ`, `ЧЕКАЮ`, `ГОТОВО` or `ЗАКРИТО` is a wait; any other kind is none and does not hide an earlier wait.
   - It ends with a message from the session it was sent to, with the sender's own `ПРОДОВЖУЮ`, or with a message of the owner
     in this talk (the reply to him is then judged by point 2). A `ЧЕКАЮ` about a third session names it, and ends with that
     session's message or `ПРОДОВЖУЮ`. An unrelated message ends nothing.
   - A question to the owner that is still open wins: the number shows.
   - A timer the session set itself in the turn that just ended (ScheduleWakeup, CronCreate) is such a wait too. A monitor is
     none: it may run for days, and a result shown meanwhile must give `(1)`.
   - Known limit: the owner writes while another session's answer is still awaited, and the reply asks nothing: `(1)`.
4. **A wait with no message.** A talk session that starts to wait for another session and has sent it nothing sends one
   `ЧЕКАЮ`, once for the whole wait, to the session it waits for (the Lead too). A usual reply to the owner needs nothing extra.
5. **All other sessions** (a Lead, «M:», «Docs:», «Retro:») keep `(Z)` when they ask nothing. `(M)`, `(?)`, `(!?)`, `>` and the
   usage limit stay as they are.
6. **What takes the number off.** Any message of the owner, at once, as today; the session's next reply sets it again.
7. **The result message stays short**: «Пофіксив» gets no count line and no question. The title then shows `(1)` with no such
   line in the reply (a named exception to "the same number stands in the last line").
8. **Reminders.** None while the state is "waits for something else"; when that wait ends and the session waits for the owner,
   they run as today, counted from that moment and with no older question in their text. The reminders of a
   postponed question stay as today.
9. **A postponed question: `(Z)`.** When the owner postpones («поки не біля пк») and nothing else waits on him, the session's reply
   ends with «**Чекаю на тебе (0):** нічого» (his «Добре», after «І який тоді буде статус у сесії?»). An explicit `(0)` is the
   state "needs nothing". Each later reply is judged by itself: no line and no question is `(1)` again. The line goes into
   agent-kit's "The count line" (today: "Nothing open: no line"), only for this case; the form is the existing `count_none`.

### For the builder (found by the closing check)

- `sessions.last_sent_kind` cannot be used as it is: it skips `--text-file` letters, gives only the last kind and does not read
  the result of the send.
- The wait is stored like the count, so it outlives a custom compact or `/clear` (a new id, a new transcript).
- `self_push.arm` keeps the old `since` and question after a push: reset them when a wait for another session starts or ends.
- The title hook and the reminder hook run on the same Stop in no set order: the shared check works from the transcript and the
  hook's own reply, never from the other script's file. A talk with no bridge id keeps its reminders as today.
- `plugins/dev-kit/messages.md`: a talk session may send `ЧЕКАЮ` and `ПРОДОВЖУЮ` (today only a Manager may), to
  the session it waits for, the Lead too: change the "When" and "Receiver does" cells as well.
- `docs/features/session-titles-show-state.md`: "The last line of a reply" ("No such line: nothing waits on you"), "What changes
  the number", the meaning of `(Z)` and the criterion «так», `(>)`, `(Z)` now hold only outside talk sessions;
  `docs/features/fewer-pushes.md` gets point 8. Tests that expect `(Z)` for a talk change too.
- The count line's wording is being changed on another branch (`<що чекає>` after the colon): read both forms.

## Acceptance criteria

- A «Design:» session ends on «Пофіксив» with a shot: the title is `(1)`; the owner writes: `(>)` at once.
- A «Discuss:» session sends the Lead a `ПИТАННЯ` and stops with no question to the owner: `(Z)`, and no reminder comes; the
  Lead answers and the session shows the owner a result: `(1)`, and reminders run.
- A talk that sent `ЗАКРИТО`: `(Z)`; the owner writes there again and the reply asks nothing: `(1)`.
- A Lead or an «M:» session that stops with no question: `(Z)`.
- The owner writes «поки не біля пк»: the reply ends with «**Чекаю на тебе (0):** нічого» and the title is `(Z)`.

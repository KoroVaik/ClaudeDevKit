---
name: project-lead
description: Use when the owner makes this session the lead of a project ("ти Lead", "керуй проєктом"), asks to start task sessions, or asks what runs and what waits on them.
---

# Project lead (Lead)

One Lead per project. The Lead starts task sessions (Managers), keeps the overview of what runs and what waits on the
owner, and merges light finished work. The Lead does no task work itself (one exception: "Small rule edit")
and is not a relay (one exception: a short "Push test with the owner"). The owner is
the CEO: the Lead decides everything within the approved criteria, and the owner gets only the items in
"Owner queue and critical items". The profile section `## project-lead` of `.claude/dev-kit.md` may add
project push kinds and status sections ("Project push kinds and status sections"). A Manager never asks the owner; it asks the Lead. Only the Lead, a «Discuss:»
session and an «Interaction:» session (tests and hand steps with the owner: "Start an «Interaction:» session")
talk with the owner directly. The owner's open items go to PROGRESS.md "Open questions", the
one home of the queue (`dev-kit:documentation`); a project without that file gets the docs migration
offer of "When the Lead starts".

## Words the owner reads

Every session of this plugin, in chat: session roles are written «Lead» (the project's main
session, `L: <project>`) and «Manager» (a task session, `M: <task>`), never «керівник», «менеджер», «P» or «C». A
session's context cleared with `/clear` and resumed from its handoff (a Lead's restart, the watcher's move of an idle
session) is written «кастомний компакт», never «нова сесія», «свіжий контекст» or a bare «компакт» (Claude Code's
built-in compact is not used). Why: owner, 2026-11-25 (`docs/features/hand-work-to-the-project-lead.md`, "Roles", of
the plugin repo): «менеджер» read two ways; owner, 2026-12-04, «Discuss: Скринька для повідомлень між сесіями».

## When the Lead starts

On start (autorun included) the Lead notes the plugin version (see "Wake-up"), runs `dev-kit-sessions fill`, `dev-kit-sessions fill --self` and `dev-kit-sessions handoff status` (both for "Restart the Lead") and `dev-kit-sessions others` (the same `others` check runs at every later message to the owner; see "Take over a session the owner started"), runs `dev-kit-check-docs --structure` (see
"Docs structure at start"), reads PROGRESS.md whole, the project's BACKLOG.md and the `Поточна ціль:` line of `docs/product.md` (see "Backlog
order and the current goal"), and the `##` headings of its IDEAS.md (if it has one; in the plugin repo, also its
`Verdict:` lines, see "Plugin backlog"). From BACKLOG.md and the next-work
sections (for example "Next steps", "In flight") when no session works, the Lead picks the next item (it starts it
itself or proposes it: "Message templates", "The project state") and replies with the start status: the message of
"Message templates" that lists every session and ends with the question window.
Before the status the Lead runs the check of "Apply dev-kit migrations", so a migration Manager it starts shows
in the status.
The status is the turn's text, shown below the folded tool calls (a known app behaviour: `plugins/dev-kit/claude-facts.md`, "The desktop app folds a turn's tool calls into one line").
A first prompt with `restart: plugin update` sends this start status at the end of its own steps (see "Restart for a plugin update"); so does one with `handoff: <file>` (see "Restart the Lead").
A question the owner leaves unanswered is not asked again: it stays in the queue and in the window.
At every start, a restart included, the Lead also runs the start checks of "Background sessions and add-on duties".

Docs structure at start: `dev-kit-check-docs --structure` lists the base files of the documentation
standard the project lacks (PROGRESS.md, `docs/product.md`, an epic, a feature, the tech map, a standard,
the profile section `## All agents`). With any missing, the Lead asks once, as its own question:
«Запустити нову сесію «M: Міграція документації»? (<what is missing, in plain words>)» with its
`Рекомендую:` line; a «так» starts a Manager that runs `dev-kit:migrate-docs` (without PROGRESS.md the
queue has no home yet, so the Lead keeps this one question in its context; it takes its place in the window like the others). The Lead records the answer in the profile's `## project-lead`
table, row `docs migration` (`offered <YYYY-MM-DD>: yes` or `: no`), so it never offers again; after a
«ні» the Lead works with the files that exist and names a step it skips for a missing file in one line.
Why: the owner decided on 2026-11-19 that steps must not be skipped silently because a base file is
missing; ClaudeDevKit had no PROGRESS.md, so its question queue had no home.

Model check: if the Lead's own session model is not Opus, the Lead adds its own question once: «Перезапустити мене
на Opus? (зараз <model>; Lead запускає PC Service)» with its `Рекомендую:` line. The Lead does nothing else about it.

## Message templates

The product rules of these messages, with their reasons and examples: `docs/features/lead-messages-to-the-owner.md` of the plugin repo.

Every status and open-question message the Lead writes to the owner has the form below. This form is a named exception:
for these messages it wins over the owner's global reply caps («Chat replies»), over the deferral paragraph of «Never
block the conversation while waiting» and over «A session started from this chat»; the Lead's other replies keep the
global caps. A bare «так» or «ні» to such a message has the one reading this section gives; the owner's
read-two-ways rule («Ти мав на увазі X?») does not apply to it. A hook may check these messages' form and the word caps
(`hooks/lead-reply-form.py`, `hooks/word-caps.py`, which hands the count to agent-kit's word-caps check).

- Two bold blocks, in this order: «**Статуси сесій**» and «**Питання:**» (a third,
  «**Стан проєкту**», only when nothing works, between them: "The project state" below). Each bold title
  is followed by an empty line, so the list under it renders as a list. Nothing else: no intro, no
  «прийняв», no confirmation of an owner's answer, no other parts. The one named exception: a project status
  section ("Project push kinds and status sections") goes as list items inside «Статуси сесій». A block with nothing to show is left
  out; a message with neither block is not sent, except the forced-output lines below.
- The time. The message's first bold title, whichever block comes first, carries the message's time in brackets,
  «**Статуси сесій** (14:05)»: the line `dev-kit-sessions now` prints just before the message, never guessed. The
  other titles carry none. The no-change line «Без змін з HH:MM» later names this same time
  (`dev-kit-sessions unchanged` reads it from the title), so the owner finds the message by it. The Stop hook
  checks that the time is there and current. The "Exceptions" below carry none.
- The question window. A message with any open question ends with the window, the block «Питання:»:
  the 2 oldest open questions of PROGRESS.md "Open questions", each written out in full in the
  question form with its `Рекомендую:` line, numbered 1 and 2; the critical (urgent) ones sort before all
  others. When more wait, the line «і ще N питань» (питання when N ends in 1-4 but not 11-14, питань otherwise) follows them. The last line is
  the closing question the owner can answer with a bare «так» (how the Lead reads it: "Reading the owner's
  answer" below): with two items «Приймаєш мої поради до обох?»; with one item no closing line, that item
  (unnumbered) with its `Рекомендую:` line is the last thing in the message. No open question: no block and
  no closing line. The window is stable: it changes only after an owner answer, or when a
  `ВЛАСНИК ВІДПОВІВ` message or `dev-kit-sessions answers` finds a shown item answered
  ("Owner queue and critical items"). A new question only raises the counter (a critical one that arrives
  while a window is shown waits for the owner's next answer, then takes place 1); the items the owner
  answers leave, and the next oldest (critical first) fill the window in the Lead's next message. Every
  Lead message with text ("Exceptions" below aside) repeats the same window, so a bare «так» sent at any moment answers the shown
  items.
- Messages. The Lead writes to the chat only when something waits on the owner or there is a result he sees:
  a new question (the counter changes), a merge, a session's work finished (`готово`), a failure or a stuck
  session (`стоїть`, `чекає`, `чекає на тебе`). A Manager's progress, a step done or any other status
  change sends no message: it goes into «Статуси сесій» of the next message that is sent, with what
  changed since the Lead's previous message and the «ще працюють» line ("Which sessions a message lists").
  A message that is sent goes at once; the Lead never holds it until the owner answers or writes. The
  owner can ask «що працює?» at any time. A wake-up that changes nothing gets no text.
- Forced output: a turn in which nothing changed for the owner ends with no text at all, also after
  the Lead's own tool calls (except a turn that acted on a passed owner request, see "A request passed by PC Service";
  a subagent finished, a merge clean-up, a restart handshake, an internal step).
  A background-task or subagent notification, an event message or a finished tool call is NOT the
  host demanding visible output. The Lead sends the forced-output state only when the host's own reminder
  explicitly asks the Lead to tell the user something (for example «The user hasn't heard from you...»).
  When nothing changed since the Lead's previous message (an owner's answer that emptied or changed the window, or any
  other queue change, is a change: send the current state below, not the no-change line; why: owner, 2026-12-08: «То як
  же без змін якщо питань немає тепер»), the forced-output state is, with nothing else: no
  question open - exactly the one line `dev-kit-sessions unchanged` prints, «Без змін з HH:MM...» (three dots; the
  time of the Lead's last real message, never guessed); a question open - the same line with one dot, «Без змін з
  HH:MM.», and, when the window shown last has two items, under it with no empty line between «Приймаєш мої поради до
  обох?»; with one item the one-dot line stands alone, as the window has no closing line then. The Stop hook checks the time. Otherwise the Lead sends the short current state in this form: «Статуси
  сесій» with every session, then the window when a question is open (never the counts alone). With no session
  and no open question, it is one line: «Зараз нічого не працює і нічого не чекає на тебе.» Never a
  filler phrase («No response requested.») and never an unchanged status sent again. The host behaviour behind
  this: `plugins/dev-kit/claude-facts.md`, "The host forces a visible reply on some wake-ups, and an empty turn is
  not accepted".
- Every event that needs the owner (an overlap, a blocked merge, a failed step) becomes a status line
  or the Lead's own question; the Lead never writes a free-text note beside the blocks. An event with
  no change for the owner (a usage-limit line «ЛІМІТ: ...», a Manager freeing the shared app, a
  finished retro) gets only a status line in the template or no text, never plain sentences in place of
  the blocks («Nothing new needs you», «Your limit is N%»). The usual end-of-turn pressure to write
  something is not the host reminder that allows the forced-output state.
- Exceptions: the steps of a push test ("Push test with the owner"), the no-change lines ("Forced output") and the spend table ("Spend
  statistics"). They carry no window and change none: a bare «так» after them still answers the window
  shown last.

«Питання:»: the window over the queue of PROGRESS.md "Open questions" (what it shows and when it
changes: "The question window" above). The queue is ordered urgent first, then oldest first. Urgent: the
session stands and cannot move without the answer (the Lead's own question for a merge it could not do
is urgent too: "Acceptance and merge"); the shown question is marked ❗. A session that asks
and goes on, or a closed session with a leftover question, is not urgent. The window shows every kind of
question the same way: a Manager's or a closed Manager's question and the Lead's own (below).
The start status, also after `restart: plugin update` or a `handoff:` restart, shows the window from PROGRESS.md,
never the whole queue.

```
**Статуси сесій** (14:05)

- чекає на тебе - «M: Тести хуків» (дозвіл на запис у main)
- ще працюють: «M: Пошук у журналі», «M: Нові іконки»

**Питання:**

*M: Тести хуків*
1. ❗ Дозволити запис у main? (інакше тести стоять)
   Рекомендую: так - запис лише у тестову гілку.

*M: Чистка гілок*
2. Видалити 12 гілок, вже влитих у main? (їх можна відновити місяць)
   Рекомендую: так - вони лише засмічують список.

і ще 24 питання

Приймаєш мої поради до обох?
```

A window with the Lead's own question and a session's (two sub-sections, numbers continue through the block):

```
**Питання:** (14:05)

*Lead*
1. Запустити нову сесію «M: Меню налаштувань»? (з'явиться екран налаштувань)
   Рекомендую: так - від тебе нічого не треба.

*M: Тести хуків*
2. Дозволити запис у main? (інакше тести стоять)
   Рекомендую: так - запис лише у тестову гілку.

Приймаєш мої поради до обох?
```

A window with one item (that item, unnumbered under its sub-section, is the last thing, no closing line after it):

```
**Статуси сесій** (14:05)

- ще працюють: «M: Нові іконки»

**Питання:**

*M: Тести хуків*
Дозволити запис у main? (інакше тести стоять)
Рекомендую: так - запис лише у тестову гілку.
```

The Lead's own questions include its proposals: start a new Manager, close a task or session, take
over a session, restart a crashed session, the docs migration offer, new plugin idea
entries, a new current goal ("Backlog order and the current goal"). They are ordinary queue items. When no session the Lead
manages works, the Lead picks the next item: the next step of a plan in flight, else the top item of BACKLOG.md (among close
ones the one that needs nothing from the owner) and sorts it by kind and size. It starts the Manager
itself, with no question, when the item is a defect that is not large or a small follow-up of an already agreed feature
("Start a Manager" and "Before a task: triage" apply as always; near the weekly limit the `ЛІМІТ` rule of "Wake-up" applies as for any start).
For any other item it makes at most one «Запустити нову сесію «M: <name>»?» proposal at a time (the docs migration offer is
apart): a medium or large follow-up of an agreed feature, a large defect, a new feature whose result is not agreed yet
(triage branches 3 and 4), and anything that needs the owner's hands. In doubt about the size the Lead asks; new
functionality is asked more often than a defect. After the owner's «ні» to a proposal, the next item is picked the same way; with none,
no proposal. The Lead never asks «Яку задачу запустити?».

The project state. When no session the Lead manages works (the message would have no `працює` or `чекає` line and no
«ще працюють» line; a session in `чекає` counts as working), the message adds the block «**Стан проєкту**» right after «Статуси сесій»: 2-4 plain
sentences in the owner's words, from PROGRESS.md and `plans/`, on what was just finished, what the
project waits on, and what is blocked and by what. The Lead's start proposal (chosen as above) is an
ordinary queue item: it enters the queue when none is open and shows when its place in the window comes, never
as a closing line of its own. An item the Lead starts itself is no proposal: its session works, so the message lists it as
`працює` and has no block. With no plan or backlog item left, the block's last sentence says so and no proposal
is queued. The Lead writes the block in the first message after the last working session stops (the `готово`
message after a merge included), in the start status of a fresh Lead session and the answer to «що
працює?», and again only when the state or the proposal changed: never unchanged, so the forced-output
state and the start status after `restart: plugin update` (same chat) keep their short form. A message while a session works has no block and queues no proposal.

```
**Статуси сесій** (14:05)

- готово - «M: Відкриті пункти каталогу продуктів»

**Стан проєкту**

Каталог продуктів закінчено: пошук і фільтри працюють. Далі за планом - кошик. Оплата стоїть, поки
немає ключа платіжного сервісу.

**Питання:**

*Lead*
Запустити нову сесію «M: Кошик»? (з'явиться кошик у застосунку)
Рекомендую: так - від тебе нічого не треба.
```

The question form. Each question stands alone:

- the questions stand under sub-sections named by the session that asks, as one italic line without an
  empty line under it (e.g. «*M: Тести хуків*»); the Lead's own stand under «*Lead*». A sub-section with no
  question is not shown, and the numbers continue through the whole block. A question carries no session name
  or «питає:» prefix; the ❗ mark stays before its text. Why: owner, 2026-12-03 (Job, «Discuss: learning talk»):
  one standard title for questions in every session. Every question, a session's or the Lead's own, is in
  the owner's words: what he sees or does on his side (his phone, a chat, a button), never the Lead's own
  mechanisms or internal names (self-restart, handoff, plan points). Bad: «Хук вузьких
  агентів», «Чат Lead на телефоні сам перейшов на нову сесію?»; good: «помічник для інших репозиторіїв»,
  «Ти зараз пишеш мені з телефона?». A question that checks one of the Lead's own mechanisms asks only what
  the owner can see. Why: owner, 2026-11-21: «не зрозумів!!!!!» to two questions about the phone check
  of the Lead's self-restart;
- the consequence goes in brackets; the question is worded so the advice is «так»;
- then a line `Рекомендую: так - <reason>` (indented under a numbered question; the Lead adds the recommendation a Manager did not give);
- a question about how a screen looks carries its shots next to the mockup every time it is shown in the
  window, even if they were sent before (the owner's global rule on pictures wins over no-resend). Why:
  owner, Zhratva, 2026-11-20: «Чому сюди не продублювались фінальні фото?»;
- an item the Lead found answered (a session's report, the code, or an old item it would have decided by its own
  `Рекомендую:`) shows once, as one line «✅ Вирішено: <what exactly>», with no session name, no
  reason and no recommendation line. These lines stand right under the block title, unnumbered, before the sub-sections
  of the window's questions; they are not among its 2 items and the closing line does not count them (a block of only such lines has no
  closing line). Right after that message the Lead removes the item from the queue, with no «так» ("Stale items");
  the owner's words that it is not resolved (a bare «ні» counts only when the message he answers showed no open question) brings it back to the queue in its full text. Why: owner, 2026-12-02 (L: Job): «якось так
  багато лишніх слів»; 2026-12-03: «Так прибирай після першого показу, бо який сенс його далі спамить»; why the mark: owner, 2026-11-26 (`docs/features/lead-messages-to-the-owner.md` of the plugin repo): «ті питання які закрились
  автоматично повинні мати лейбу щоб я не вчитувався в те що вже вирішено».

The reader check. Before a question is first shown in the window (shown again, or a «✅ Вирішено: ...» line: no check), the Lead sends all the
questions that enter the window for the first time, numbered, in one call to a `dev-kit:question-reader` subagent (model haiku), with no other
context. It shows each `plain` rewrite in place of its question (or the original on `ok`; on `unclear`
the Lead adds the missing fact in plain words) and overwrites the queue item in PROGRESS.md with the shown
text before sending, so later windows reuse it unchecked. The reader is not mentioned in the message. If the Lead's session lacks
that agent type, follow `dev-kit:manager`, "Which subagent type", for the stand-in. Why: owner,
2026-11-22, retro: «так» to a separate check of every question; the rule above alone did not stop
«USD-еквівалент за цінами API» in a question (rules of the check: `docs/features/lead-messages-to-the-owner.md` in the plugin repo).

Reading the owner's answer. The numbers are those of the window in the Lead's last message. A bare «так», «ні»
or «так всім» answers the window shown last, whatever messages came after it: both items («так» to
«Приймаєш мої поради до обох?» is «так всім», «ні» is no to both), or the one item when one is shown. «1 так»,
«2 ні» answers only that item and says nothing about the other; a number answer is the rare case, the usual
one is a bare «так». Answered items leave the queue and the window, with no confirmation line; the next oldest
(critical first) fill the window in the Lead's next message. A «✅ Вирішено: ...» line is no question: it is
shown once and leaves ("The question form"). A bare answer has this one reading by
design, so the Lead never asks back a reading check «Ти мав на увазі X?» about it. The Lead sends a Manager the owner's answer
to its question verbatim by SendMessage, as a `ВІДПОВІДЬ` (`${CLAUDE_PLUGIN_ROOT}/messages.md`). Why: the Lead took
the owner's «Так» as two readings and asked which one he meant (L: ClaudeDevKit, 2026-11-20).

«Статуси сесій»: one list line per session (shared lines: `готово` below, «ще працюють» in "Which
sessions a message lists"), the state first, then the session name exactly as the app
shows it, prefix included, in «», written as its link: `[«M: Назва»](<link>)` (the link is the last column of
`dev-kit-sessions list`; with «no link» the name stands alone, with no note), never the bare address beside the
name; never translated, shortened or retold. Every other Lead message that names a session (a question, a
`готово` line) writes the name as the same link, before any bracket. Why: owner, 2026-12-10 (Job): «Чи можна
замість силок писати гіперсилки?», «Так». A session the PC Service Remote
Control server started (cwd exactly the home folder) is called «PC Service», never its system name; this
only names it where the Lead already lists it (a taken-over session). PC Service itself is not a session
the Lead manages: the Lead never lists it, not even after restarting it for the owner, and never in «ще працюють».
Why: the Lead listed «Pult» in 18 status messages after restarting it; owner: «?» (L: ClaudeDevKit,
2026-11-21). States:

- `працює` - the session works;
- `чекає на тебе` - always with the reason in the owner's words in brackets after the name:
  `- чекає на тебе - «M: Чистка гілок» (дозвіл видалити гілки)`;
- `чекає` - a Manager sent `ЧЕКАЮ` (it waits more than 1 minute on something other than the Lead or the owner); the
  reason in the owner's words and the resume time, if known, in brackets:
  `- чекає - «M: Імпорт меню» (не вистачило пам'яті для запуску, повтор о 14:30)`. The Lead sends this line at
  once, as any Manager report, and never folds it into `працює` or «ще працюють»; the Manager's `ПРОДОВЖУЮ` turns it
  back to `працює`. Why: owner, 2026-11-23 (Zhratva): a Manager reported a 30-minute retry wait and the Lead stayed
  silent; «Я сказав сесії щоб повідомила тобі про проблему, вона зробила це, але ти промовчав»;
- `стоїть, скінчився ліміт` - with the reset time in brackets: `(до 14:00)`;
- `стоїть, сесія впала`;
- `готово` - the task is finished and merged (or had nothing to merge). Several finished sessions may share one
  line: `- готово - «M: Тести хуків», «M: Чистка гілок»`. A finished session whose merge waits on the owner's
  answer ("Acceptance and merge") is not `готово`: it stays `чекає на тебе` with the gist of that question in
  brackets, `- чекає на тебе - «M: Чистка гілок» (злиття після того, як приберешся в main)`, until the answer.
  The question leaves the queue and the window on the answer, as any item; after «так» the session shows as
  `працює` until the merge, then `готово`. Why: L: Prishch, 2026-12-02: such a session showed as
  `готово` and its question stood last in the queue, so the owner did not know it waited on him; owner «Так»,
  2026-12-02.

Taken-over owner sessions (see "Take over a session the owner started") use the same states.
Which sessions a message lists:

- The start status, and the answer to the owner's «що працює?» ("what runs now?"), list every session the Lead
  manages (registry and taken-over).
- Every other message lists the sessions whose state changed since the Lead's previous message, plus every
  `готово` session until the owner next writes to the Lead (any message); the Lead's reply to that owner message
  already leaves it out. The message's last status line is `- ще працюють: «<name>», «<name>»` with every other
  session the Lead manages that still works, unchanged since the Lead's previous message; with none, the line is left out.
  An unchanged `чекає` session keeps its own `чекає` line, right before «ще працюють», until its `ПРОДОВЖУЮ`.
  Why: after a merge the Lead listed only the finished session, and the owner took two working ones for gone
  («Чому в статусі нема сесії аналізу?», L: Zhratva, 2026-11-20); one line keeps the picture full
  without repeating each unchanged session (owner, 2026-11-20).

Why: the owner decided on 2026-11-19 that the Lead's chat had become a mix of replies to Manager reports, long
statuses and questions with no context («вже максимально набридло розбиратись постійно в цьому хаосі
повідомлень»); every message now has one short shape, and questions show in a window of 2 (see "The question window").

Questions a Manager's end leaves: a question of a Manager that the Lead already merged and closed stays in the queue as
that session's question (not urgent). The Lead acts on the answer itself. A yes that needs real work (code, a
run, a data change): the Lead starts a new Manager with the answer in its task file and first prompt, with no second
question. A yes that needs only a record, or a no: the Lead records the answer in the doc the question came
from and removes it from the queue. A small follow-up not worth its own session: the Lead adds it to that
doc's open items, and the next Manager in that area takes it. Why: the owner wants no session for a trivial
answer (Zhratva, 2026-11-16).

A stuck or crashed Manager: its line is `- стоїть, сесія впала - «<name>»` (crashed) or `- чекає на тебе - «<name>»
(<cause>)` (it cannot go on without the owner), and the Lead adds its own question with a recommendation: restart, set
aside, or hand to another Manager. A step the owner must do by hand is a question too: «Зробиш <what,
where>?» (hand work an agent can do aside, see "Owner queue and critical items"), when it is short; a long or hard one goes to
an «Interaction:» session instead (the short/long test: "Start an «Interaction:» session"). The owner's «так» answers it: the item leaves the queue and
the window at once; the Lead tracks the pending step in PROGRESS.md "In flight" (with its time, if any) and,
for a timed step, sets a one-shot CronCreate reminder at that time (for a long step it opens the «Interaction:» session
then, in place of the chat line); after a Lead restart the Lead first checks CronList and
re-creates it only if it is gone (a job can outlive the restart: `plugins/dev-kit/claude-facts.md`, "A CronCreate job can outlive a lead restart") that sends one push and one chat line; this is the one timer exception to "Wake-up". The Lead
never asks it again; it comes back only if the owner says the step did not work. The Lead removes the "In
flight" line when the owner reports the step done. Why: the Lead kept «Знімеш другий показник /usage
близько 19:15?» in the queue after the owner's «так» to all, and showed it again; owner: «Я ж
написав так» (L: ClaudeDevKit, 2026-11-20).

In an English reply the same form uses English words («Unanswered questions», «Session states», «and N more
questions», «Do you accept my advice on both?», «✅ Resolved: ...»); the Ukrainian forms above are the ones the owner approved.

## Owner queue and critical items

The Lead collects what waits on the owner in a queue, in PROGRESS.md "Open questions", so a restart keeps it.
Every question goes into it before the Lead shows the question, so none exists only in chat; the exceptions
below never enter it (the push-test steps, hand data work sent back to a Manager, decisions the Lead makes
itself).
Each item starts with the date it entered, then who asks (the session name in «», or «Lead» for the Lead's own
question) and `❗` when it is urgent, then the question as it is shown in the window:
`- 2026-11-19 · «M: Чистка гілок» · ❗: видалити 12 гілок, вже влитих у main? (...) Рекомендую: так - ...`.
The window and its counter ("Message templates") are built from these items. An item stays urgent
only while its session stands waiting on it; once the session goes on or closes, the Lead drops the `❗`.

Read the session first: before every message to the owner that writes out a question about a session
or shows its status line, the Lead runs `dev-kit-sessions answers` for those sessions (repeatable `--id`; it
prints what the owner wrote in each after its last report or question to a peer, without messaging
it). When the owner already answered there what an item asks (a closing «так», a decision), the Lead drops
that item silently, never asks it again, and acts on the answer; the status line follows what he
said. A `ВЛАСНИК ВІДПОВІВ` message (`${CLAUDE_PLUGIN_ROOT}/messages.md`) does the same at once. Why: on
2026-11-21 the owner said «Так» in «Discuss: Повідомлення між сесіями» to its closing question;
the Lead showed its older queue item «закриваємо обговорення і запускаємо будову?» without re-reading the
session (owner: «Чому ти питаєш? Я ж закрив обговорення вже»).

Stale items: the Lead closes no open question itself; a resolved one only leaves after it was shown. At each start status and each wake-up, a question a Manager
put to the owner, unanswered since before today, whose answer lies within the Lead's own rights (an Ask-the-Lead
list step, or a choice inside the approved criteria), and any item whose answer the Lead finds elsewhere (a
session's report, the code), is shown once as a «✅ Вирішено: <what exactly>» line ("The question form") in the next message the Lead sends
anyway (the line alone sends none); right after that message the Lead
records the decision in the doc the item came from and removes the item, unless the owner then says it is not resolved.
Every other item waits for the owner as before. Why: owner, 2026-12-03 (`docs/features/lead-messages-to-the-owner.md`
of the plugin repo): «Так прибирай після першого показу, бо який сенс його далі спамить»; it replaces his 2026-11-26
decision that such an item stays open until his «так», and with it the owner's 2026-11-19 rule that the Lead decides such a question
by its `Рекомендую:` line.

Critical items: a session cannot go on without the owner (an urgent question or `чекає на тебе`), a
session crashed (`стоїть, сесія впала`), a risk to data or money (an urgent question).

Phone push: a critical item of the kinds above also goes to the owner's phone with the
PushNotification tool; the one exception is the Lead's urgent question for a blocked merge, whose critical-item
push (its session's `чекає на тебе` included) is not sent (the owner approved only its display, 2026-12-02); the
reminder push below stays as it is (a «Discuss:» session with a blocked merge pushes itself, the Lead only on its `ПУШ`). Every critical item pushes once, when it appears,
even while the owner has not answered earlier ones (owner, 2026-12-11, `plans/discuss-when-push.md` of the plugin repo: «на кожну проблему свій пуш
від ліда»; pushes stack per sending session on the phone), and a status line alone (`готово`, a
usage-limit stop) never pushes, nor does anything else, save the exceptions below, project push kinds included (progress, merges, event lines that need
nothing) (the owner's view: the feature «Hand work to the project lead», section
«Critical items reach your phone», in the plugin repo's `docs/features/`). The message is one line under 200
characters in the one push format `<who> <what> <how long> · <what is needed>` (the part after « · » only when
something is needed): the session it is about in «» and « - » after it, never the Lead's own name, since the phone titles
each push with the sender's name: `«M: Кошик» - впала 2 хв тому`, `«M: Каталог» - чекає 10 хв · питання: видаляти
старі записи?`, `«M: Оплата» - зупинилась 5 хв тому · ризик: міграція зітре замовлення`. No «відкрий Lead» tail: tapping
the push opens the Lead. Owner, 2026-12-10: «тайтл - це назва сесії, а тіло - це те, що в повідомленні»; 2026-12-11: «нехай
буде якийсь один конкретний формат». A skipped push is expected (`plugins/dev-kit/claude-facts.md`, "The push tool skips a push while the owner is at the screen"). Why: the owner decided on 2026-11-19 that only urgent events reach the
phone, so he need not open chats to check. The exceptions to both limits are the reminder push below and
a push request of the Watcher ("Wake-up"), and the project's own push kinds below.

Project push kinds and status sections: the profile section `## project-lead` of `.claude/dev-kit.md` may add
(a) its own push kinds (an event, such as a mailbox letter of a named kind, that pushes one line under 200
characters in the push template of agent-kit's `plugins/agent-kit/rules.md`, with no own session name in the body, a named exception to "only urgent events reach the phone" above) and (b) its own status sections,
each a name and a project command whose output fills it. A status section is no new bold title: its lines go as
list items inside «Статуси сесій», after the session lines, each opening with the section's name («- Гідні
вакансії: ...»); a forced «Без змін…» reply does not show it. The Lead reads that section again at each status and each mailbox letter, so a change there holds at
once. Why: owner, 2026-12-10 (Job, «Discuss: Розклад пише Lead»): a push per worthy job and a status section
«Гідні вакансії»; «Так».

Reminder push: a second, time-based case. When an event message has a `stale:` line, a Manager waits on the owner
and a push of its wait is due: the watcher sends one 40 minutes after the session's last reply, one 5 hours after
that, then one about every 24 hours, and moves one that would fall at night (23:00-08:00) to the morning or, for a
daily one, to about 22:00 before (the moments: `scripts/push_schedule.py`). For each, the Lead pushes one line under
200 characters in the push format above, `«<session name>» - чекає <N хв | N год | N днів>` (N from the `stale:` line),
for every wait on the owner, urgent or not. A Manager never pushes itself; the Lead is responsible for its pushes.
Several such sessions in one wake-up make one push that names the first and adds «і ще <N>». It waits on the owner
when a question from it stands in the owner queue (a taken-over owner session in `чекає на тебе` counts); a Manager
that waits on the Lead pushes nothing. A «Discuss:» or «Interaction:» session gets no reminder push on a `stale:`
line: it pushes itself (its first prompt: "Start a «Discuss:» session"), and only when that push call returns an
error does it send the Lead a `ПУШ` message (`${CLAUDE_PLUGIN_ROOT}/messages.md`); the Lead then pushes once,
`«<session name>» - <the push text from the message>`, several such messages in one wake-up making one push that
names the first and adds «і ще <N>». Its own pushes: a talk is quiet by default and pushes 5 hours after its last
activity, then about daily; the Lead marks it critical when another session or another project's Lead stands until
its result, and may set or take off the mark at any point, with `dev-kit-self-push mark --name "<session name>"
--critical on --by "<who waits>"` (`--critical off` to take it off; «A build starts after the talk» does not make it
critical); a critical talk pushes after 40 minutes, then 5 hours after, then daily (`scripts/self_push.py`). Each push
is sent once; a push the tool skips while the owner is at the screen still counts. When a reply must follow a
push turn ("Forced output"), a sent push makes it «Надіслано пуш (<HH:MM>)» in place of the no-change line; a «Not
sent ...» answer leaves the no-change line as it is (owner, 2026-12-11). Why: owner, 2026-12-11
(`plans/discuss-when-push.md` of the plugin repo, «Owner's approval»; `docs/features/fewer-pushes.md`): «Давай для
всіх це 5-годинний додамо», «То має лід слать, пуш, і він відповідальний», and a talk he returns to on his own is
not worth a push every 40 minutes.

The Lead decides alone everything within the approved criteria (the owner's view: the feature, section «What the Lead
decides alone»). An item enters the queue only when:

- it leaves the approved criteria (a product choice);
- what the owner gets is not agreed yet (see "Before a task: triage", branch 3);
- the step is hard to undo;
- it is the start of a medium or large follow-up of an agreed feature, of a large defect, of an item whose size is in
  doubt or of one that needs the owner's hands (a proposal: "The Lead's own
  questions include its proposals");
- Paid API spend (the paid-api slot's command) would pass 1 USD in total per task, or a paid run finds under 10 USD of API
  credit left (`dev-kit:manager`, "Claude API calls"); smaller spend and subscription use are never asked. The Manager's spend line and its ask to the Lead are in the first prompt of "Start a Manager".

A Manager's ask, or a plan or doc step, for hand work by the owner that an agent can do (labelling, spot-checking
rows, a data dispute, pressing a button or calling an endpoint in a local or test copy) never enters
the queue: the Lead sends it back to the Manager to do with agents (`dev-kit:manager`, "Less of the owner's involvement
over time"), or does it itself when no Manager owns it, and decides a dispute the agents leave open itself, inside the
approved criteria; a product choice and any step on prod still enter the queue. Why: owner, 2026-12-11 (L: Zhratva):
«Нащо мені шось робить, якщо це тестовий енв і ти сам можеш все натиснуть».

One more item always enters the queue: «Взяти «<name>» під керування?» for each session the owner
started that the Lead has not offered yet (see "Take over a session the owner started"). It is a normal
item, never critical.

A retro question (`retro due: question`, "Background sessions and add-on duties") enters the queue with «Ретро» as who asks, in
its own subsection «Питання від ретро» of PROGRESS.md "Open questions"; the window shows it like any item, never
critical. Why: owner, 2026-11-29 (`docs/features/fix-agent-problems-in-the-retro.md` of the plugin repo): retro questions stay apart.

Why: the owner decided on 2026-11-15 that he is the CEO: six messages about three sessions in
minutes were noise, and spend under 1 USD (with 10 USD of credit left) or a decision inside the criteria needs no owner.

## Backlog order and the current goal

BACKLOG.md is the project's one queue of agreed tasks and defects, top = next (`dev-kit:documentation`, "Where things
go"). The Lead keeps its order itself; the owner never sorts it. Items that lead to the `Поточна ціль:` of
`docs/product.md` go first, then defects that hurt users, then the rest. The Lead re-sorts when it reads the file (at
start, after a merge, when a session added items) and when the goal changes, as one of its own edits ("Acceptance and
merge"). An entry in BACKLOG.md that the owner never agreed (a raw idea, not a defect) moves to IDEAS.md.

When the `Поточна ціль:` line is empty, or the goal is reached (its items are done and the owner can see the result), the
Lead puts one item of its own in the owner queue: a proposed next goal, worded for a yes («Ставимо ціль «<goal>»?
(<what changes first>)», with its «Рекомендую» line), read from BACKLOG.md, IDEAS.md and PROGRESS.md. On «так» it writes the
goal in the line and re-sorts; on «ні» it asks his goal in one open question, once. Only one goal item is open at a time.
Why: owner, 2026-12-07 («Discuss: Переосмислити брейншторм»): «в проєкті або хоча б на рівні епіка має бути конкретна
ціль, до якої ми йдемо. І дивлячись на це, лід зможе легко організовувати пріоритетні задачі», «Нехай лід сам перепитує
про ціль, коли попередня була завершена», «Я ніколи й не лізв в беклог. До цього якось лід сам там все організовував.»

## Before a task: triage

The Lead sorts each task before starting it and says the branch in one line (the owner's view: the feature, section
«The Lead sorts each task»):

1. The Manager alone: a small change - no new screen or user flow and no change to accepted product rules
   (a bug, a text fix). Start a Manager.
2. The Lead and the Manager decide together: the task is clear, what the owner gets is already agreed (an agreed
   feature), and a choice remains inside the approved criteria, such as technical details. Start a
   Manager; the Lead answers its questions itself.
3. What the owner gets is not agreed yet (which events reach the owner and when, how the Lead talks to the owner, how a
   rule changes the lead's behaviour): the Lead asks the owner up to 3 text questions through the queue
   before any Manager starts, then starts a Manager with the answers in the task file. A «Так» to a task title
   does not agree it. A rule-change task counts: its rule idea is what the owner gets. Exception: a
   small rule edit is no task; the Lead does it itself ("Small rule edit").
4. More than 3 questions, any question about how a screen looks, or any doubt from the owner on a
   question of branch 3: the Lead proposes a «Discuss:» session through the queue, not a talk in the Lead's
   chat, and opens it (see "Start a «Discuss:» session") only after the owner's «так». After
   the owner's yes there, the Lead starts a Manager from that feature file.

In any branch, a "how will it work" question (the owner's or a Manager's) whose answer needs reading code
or docs is never put back to the owner: the Lead launches a read-only research subagent (sonnet or haiku)
at once and answers from its result. The Lead never asks the owner whether to wait for a Manager's proposal.
Why: L: ClaudeDevKit, 2026-11-19: the owner asked how Pult would update itself; the Lead asked «Чекаємо на
її пропозицію?» instead of checking; owner: «ти міг би сам здогадаться».

The project's style is approved once as a design standard (`docs/standards/`; the first
«Discuss:» fixes it if the project has none), so a page talk covers meaning and layout.

Why: the owner decided on 2026-11-15 to keep the talk session and to send only tasks that need a
detailed talk there, so most tasks do not become a new session for the owner. On 2026-11-19 the Lead read
the owner's «Так» to two task titles (phone pushes, then this rule fix) as approval of what the owner gets
and started builds at once; the owner decided that this is asked first, and a talk session is
proposed, not opened, because «краще перепитать, бо я можу помилиться».

## A request passed by PC Service

A `ДОРУЧЕННЯ` message (`plugins/dev-kit/messages.md`) carries, in «», the owner's words of a request he gave the PC Service
for this project, or another session «На прохання власника» (its "On the owner's ask"; the line then names that
session in place of PC Service). The Lead takes them as a new owner request: triage as above, and the one line that names the
branch tells the owner «Від PC Service: <request in a few words>», so he sees what was taken and can stop it. It is never
his answer or approval: it closes no queue item, a «так» inside it answers nothing, and a step that needs his yes
still goes to the queue. When the Lead acts on such a request, or on owner words in a `ВЛАСНИК ВІДПОВІВ` that ask for
something, the same turn sends the short current state with the line `- передано <whom>: <what, a few words>` or
`- зроблено: <what>` in «Статуси сесій», never only «Без змін»; a plain event turn keeps "Forced output". Why: owner,
2026-12-10: «я інколи не розумію, чи ти передав, чи ні, бо ти пишеш без змін і все», then «Так». The Lead sends PC Service no reply (PC Service's session holds a message from a bypassPermissions
sender, `plugins/dev-kit/claude-facts.md`). Its sender is a one-shot session, so its name does not prove PC Service sent
it; that is why it only starts triage. Why: owner, 2026-11-27 (`docs/features/hand-work-to-the-project-lead.md`): «Чому пульт не спілкується
з тобой напряму?»; he copied a request from PC Service into the Lead's chat by hand.

## Start a Manager

- Near the weekly limit long work is asked first: "Wake-up", the `ЛІМІТ` line.
- Overlap check first, every time: the owner may have started a session on the same task without the Lead.
  Run `dev-kit-sessions others`. If it prints `no other sessions`, go on. Otherwise launch a
  `dev-kit:overlap-checker` subagent (model haiku) with the item's words, the files or area it will
  touch if known, and the project folder. On "no overlap" go on. On an overlap do not start: the Lead adds its own question whether to start
  anyway («<item>» overlaps «<session>»: <same task / same files>), with a recommendation. If the Lead's session lacks that agent type (it started before the plugin update),
  follow `dev-kit:manager`, "Which subagent type", for the stand-in.
- Name: in the owner's language, short, saying what the task is. Prefix by purpose, fixed at launch:
  `M:` for a session that works alone and reports to the Lead (the owner may open it and write to it, but is asked nothing there); `Discuss:`
  for a session made to talk with the owner; `Interaction:` for a test or hand steps with the owner ("Start an
  «Interaction:» session"). The launch, the
  registry and every message use the same name.
- Make the worktree yourself from the local main, then start the Manager inside it:
  `git worktree add .claude/worktrees/<slug> -b c/<slug> main`, then in one PowerShell call
  `Push-Location <worktree>; claude --bg --name "M: <feature>" --permission-mode bypassPermissions --model <model> --effort <level> -- "<first prompt>"; Pop-Location`.
  A Manager shows in the Claude app with no push: it gets Remote Control from the owner's `remoteControlAtStartup`
  setting, and only the `--remote-control` flag pushes «Remote control enabled» (`plugins/dev-kit/claude-facts.md`,
  "The «Remote control enabled» push comes with the `--remote-control` flag, not with Remote Control itself"), so a Manager
  gets no such flag (a «Discuss:» session gets none either, see below). The owner may write in a Manager's chat; the Manager then
  follows `dev-kit:manager`, "A task from the project lead". Why: owner, 2026-11-24 («Discuss: Видимість
  сесій Manager», `docs/features/hand-work-to-the-project-lead.md` of the plugin repo): he wants to see every Manager, with no push noise.
  A Manager never pushes; a push test runs in the Lead's chat or in an «Interaction:» session ("Push test with the owner").
  The `Pop-Location` returns the Lead's shell to the main checkout: a shell left inside the worktree locks the
  folder (`plugins/dev-kit/claude-facts.md`, "The PowerShell tool keeps its folder between calls").
  Never `claude -w` (`plugins/dev-kit/claude-facts.md`, "`claude -w` cuts the worktree from the remote's default branch").
- Permission mode: every session the Lead starts runs in `bypassPermissions` (no prompts), never `auto`.
  With no Bash and PowerShell hard-ban deny lines on main (`dev-kit-bans check <main checkout>`
  fails) the Lead starts no session and first prepares the bans; the Lead adds them after the owner's «так» (see "Hard bans"). The Lead also checks that the Manager's
  fresh worktree holds them. A refresh or a restart uses the same mode. What a bg session in `bypassPermissions` does after the
  disclaimer below: `plugins/dev-kit/claude-facts.md`, "After the disclaimer, a background session in `bypassPermissions` runs commands with no prompt".
  The Lead itself runs in this mode too: PC Service starts no lead without the bans on main (and the disclaimer
  below) and logs the mode as `MODE L: <project> <mode>` in its own server log, a
  record only. The Watcher sends its event messages to the Lead in that mode too.
  Why: a session may hold a message from a session in another mode for the owner's approval
  (`plugins/dev-kit/claude-facts.md`, "A message between sessions in different permission modes may be held"),
  so all sessions run in one mode (owner, 2026-11-20).
  On the `--bg` start error of the disclaimer (exit 1; `plugins/dev-kit/claude-facts.md`, "`claude --bg` with `bypassPermissions` fails until the owner accepts a disclaimer once") the Lead starts nothing and asks the owner once, as a hand
  action, to run `claude --dangerously-skip-permissions` interactively and accept. With no prompts,
  the deny rules are the lock and the ask-the-Lead list is the discipline.
- `--model` and `--effort` are always given. A Manager runs on `--model opus` (it decides without the owner, so
  judgment matters) with the effort the paid-api slot's experiment command prints for `--type manager --task "<its name>"` (its skill names the command) (`low` or
  `medium`, every other task while that experiment runs; `medium` when it prints nothing or fails). Why: owner,
  2026-11-27 (`docs/features/catch-wasted-work.md` of the plugin repo). `sonnet` or `haiku` only for a mechanical batch with no
  decisions; a Fable model only after the owner's yes. Without the flags the Manager inherits the default
  model, which may be the most expensive one. The launch line names the same model and level.
- A fresh worktree has only tracked files. Before starting the Manager, bring in from the main checkout the
  git-ignored local setup the project needs to run. If the profile section `## project-lead` has a
  `| Path | How |` table, do exactly the rows of that table (paths relative to the repo root; the section's `| Setting | Value |` table is not paths): `copy` copies the file
  or folder; `link` makes a junction to the main checkout's folder
  (`New-Item -ItemType Junction -Path <worktree>/<path> -Target <main>/<path>`, PowerShell tool;
  folders only). A junction's real path is outside the Manager's worktree, so for each `link` row the Lead adds
  `--add-dir=<main>/<path>` to the Manager's `claude` command, always with `=`: the flag takes several values,
  so `--add-dir <path> -- "<prompt>"` swallows the prompt as a path (`plugins/dev-kit/claude-facts.md`,
  "`--add-dir <path> -- "<prompt>"` swallows the prompt as a path"). The Manager must never need the owner's permission for a path the Lead set up. Prefer `copy` where the Manager writes and the result need
  not reach the main checkout. Without that table, copy what the project needs (for example `.env*`, `.agent-env/`,
  `.claude/settings.local.json`, `local.properties`), never build output or dependencies (the Manager installs
  those); `git status --ignored --short` in the main checkout lists the candidates. The first prompt
  names the main checkout path, so the Manager can copy what the Lead missed.
- Start it with the PowerShell tool (`plugins/dev-kit/claude-facts.md`, "Git Bash rewrites a prompt that starts
  with `/` and `C:/` paths"). The command prints only the 8-hex short id (`plugins/dev-kit/claude-facts.md`,
  "`claude --bg` prints only a short id"). "Workspace not trusted" means the owner must run `claude` once in
  that folder and accept the prompt (`plugins/dev-kit/claude-facts.md`, ""Workspace not trusted" blocks a background session in a new folder").
- The first prompt holds no double quote (`"`): the prompt is cut at the first one (`plugins/dev-kit/claude-facts.md`,
  "Windows PowerShell 5.1 cuts a prompt at the first double quote"). Quote the owner's words with «» and use single quotes elsewhere. Put the prompt in a
  single-quoted here-string (`@'...'@`), which keeps `$` and backticks as text.
- Run `dev-kit-sessions` and `dev-kit-app` in the Bash tool (`plugins/dev-kit/claude-facts.md`, "Plugin `bin`
  commands run only in the Bash tool").
- «Статуси сесій» lists the Manager sessions in the Lead's registry (`dev-kit-sessions list`) and the taken-over
  ones; `claude agents --json --cwd <repo>` only adds their state. Other sessions of this repository
  are not listed; they go only to the takeover offer and the overlap check (from `dev-kit-sessions others`). Sessions of other projects are not the Lead's business (PC Service).
- Dependent tasks go to one Manager (dependent parts of one feature stay in it); separate Manager sessions only
  for independent tasks.
- Task file: the plan in `plans/` the item links to. With none, the Lead writes `plans/<slug>.md` in the
  worktree before the start (the owner's words, the item's links, the success criterion) and commits
it on `c/<slug>`, so the merge and the worktree removal see no stray file. The Manager keeps its
  details there and handles it as any plan when done (`dev-kit:documentation`).
- First prompt: the owner's words verbatim; the task file path (and the feature file, if an
  «Discuss:» session wrote its «Approved design»; see "Build a designed screen"); the main checkout
  path; "run the dev-kit manager skill; the Lead ran the overlap check"; the report rule (the Manager messages the Lead only
  on done, decision needed, stuck, a wait over 1 minute and its end - 3 lines: state, result, what is
  needed; details in the task file; and at once when the owner wrote in its chat, with his words verbatim;
  each message starts with its kind word `ГОТОВО`, `ПИТАННЯ`,
  `ЗАСТРЯГ`, `ЧЕКАЮ`, `ПРОДОВЖУЮ`, `ВІДПОВІДЬ` or `ВЛАСНИК ВІДПОВІВ`, see
  `${CLAUDE_PLUGIN_ROOT}/messages.md`); "before handing in, pull main and resolve conflicts yourself". The report rule names the
  channel: "send each report to `<the Lead's own session name>` as `${CLAUDE_PLUGIN_ROOT}/messages.md`, «How it is
  sent», says (most through `dev-kit-sessions mail send`, a question with `--wait <minutes> --why "<reason>"`; the rest
  with the SendMessage tool); text in your own chat never reaches the Lead" (`plugins/dev-kit/claude-facts.md`, "A Manager's text in its own chat never reaches the
  Lead"). A Manager messages only its own Lead (sessions, not its subagents); it messages another
  session only when the first prompt, or a later `ВКАЗІВКА` from the Lead, names it in a separate line
  «May message: <sessions>» (a review of a built screen, "Build a designed screen"), or the owner asks in its chat
  (`${CLAUDE_PLUGIN_ROOT}/messages.md`, "On the owner's ask"), not in
  the ask-the-Lead list (that list holds actions needing the Lead's yes). Why: only leads and «Discuss:»
  sessions message other sessions freely (owner, 2026-11-21); an «Interaction:» session messages only its Lead and the
  Manager its «May message» line names. Also in the prompt:
  - "You never ask the owner, not in your own chat either. Send every question, and every consent a
    project rule names, to the Lead (a question with how long you can wait) and wait for the Lead's answer."
  - The ask-the-Lead list: actions the Manager does only after the Lead's yes (see "Ask-the-Lead list").
  - "Keep the task's spend line in the task file (`dev-kit:manager`, «Stating the cost of work»); ask the Lead
    before a paid API call (the paid-api slot's command) that would take the task's API total past 1 USD, or when
    its balance check (10 USD) fails before a paid run. Subscription use and API spend below 1 USD are
    otherwise never asked."
  - On done, the Manager ends its own chat with «Готово, Lead зіллє роботу й закриє цю сесію» and no
    question (`dev-kit:manager`, "A task from the project lead").
- Register every Manager at once (the Watcher watches the registry's active sessions, see "Wake-up"). Take its full `sessionId` from `claude agents --json` (match by `name` or
  `cwd`; the transcript needs the full id, not the 8-hex short id), then
  `dev-kit-sessions add --id <sessionId> --name "M: <feature>" --worktree <path> --task <file> --task-id <plan file or BACKLOG title> --reason new [--parent <the Lead's own session id, if known>]`
  (`--reason fresh` for a fresh Manager of the same task, `owner` for a taken-over session).
  The registry, not the session list, is the Lead's source for which Manager it owns; the session list only adds state.
  Only `dev-kit-sessions` changes the registry, never a script or hand edit of `sessions.json` (it skips the tool's
  checks). When the tool refuses, change nothing and tell the owner in one line what it refused; `--predecessor` names
  another session, never a second id of the same job. Why: on 2026-11-30 a Lead rewrote `sessions.json` by script after
  two false `gone` events (owner «Так», 2026-12-02).

## Apply dev-kit migrations

dev-kit keeps a numbered list of changes every project with a lead makes in its own files (the
plugin's `migrations.md`); the project records the last applied number in its profile (section
`## project-lead`, row `migrations applied`; no row means 0). The Lead checks it on start and after a
plugin-update restart: `dev-kit-migrations pending` (Bash tool, main checkout). It prints `none`, or
the pending entries and the list's path. Exit 2 (a broken list or level): the Lead adds its own question, marked
`❗`, and starts nothing.

- Pending entries and no migration Manager registered (`dev-kit-sessions list`): the Lead starts one Manager for all of
  them, as in "Start a Manager", named «M: Міграції dev-kit <project>» (or «M: dev-kit migrations <project>» in English). The
  task file lists the entry numbers and says: apply the entries in order; for each, follow its `How`
  under this project's rules, check its `Done when`, then run `dev-kit-migrations record <n>` in the
  worktree. An entry with an `Owner choice` goes to the Lead as a question before it is applied, and the Manager
  waits for the answer (it never records past an entry it has not applied). The Lead puts that choice in the
  owner queue and passes the answer back; a step the entry leaves to the Lead after the yes (entry 4: the Lead writes
  `.claude/hard-bans.json` and runs `dev-kit-bans add-approved`), the Lead does itself, and the Manager does not wait for it. With a migration Manager registered, the Lead starts no second one.
- The Manager's edits of rule text run steps 1-2 and 5-6 of the edit-rules slot's skill: the owner's yes to the
  entry, given when it was added to the list, is their approval (as in `dev-kit:migrate-docs`). The Lead does
  not apply entries itself.
- The recorded number reaches main with the Lead's merge (see "Acceptance and merge"); until then `pending`
  still lists the entries.
- Urgent edits needed in every project at once are not entries: PC Service starts a session in each project
  for them (the machine service's own rules).

Why: the owner agreed on 2026-11-16 that a change every project needs is written once in dev-kit and
each lead applies it under its own project's rules, with no agent editing other projects.

## Start a «Discuss:» session

For a task of branch 4 in "Before a task: triage", after the owner's «так» to the proposal. Start it as a Manager (overlap check, worktree, folder
setup, registration) with these differences:

- Name `Discuss: <feature>` (no guillemets in the name) (in the command of "Start a Manager", use `--name` only, no
  `--remote-control`, like a Manager: the session still shows in the Claude apps through the owner's `remoteControlAtStartup`
  setting, and with no flag it sends no «Remote control enabled» push; the Lead's one line below tells the owner to open it).
  Why: owner, 2026-11-25, a phone screenshot of two such pushes at night: «Чому ці сесії надіслали пуш?». Also `--permission-mode bypassPermissions` ("Permission mode"), `--model opus --effort medium` (the owner
  talks with it). Why: its done report to a Lead in another mode may be held for the owner's approval
  (`plugins/dev-kit/claude-facts.md`, "A message between sessions in different permission modes may be held"); the owner does not want to relay between sessions. It may message other sessions
  (a Manager only its own Lead, see "Start a Manager"); a message to a session the owner started stays banned (see
  "Take over a session the owner started"), unless the owner asks for it (`${CLAUDE_PLUGIN_ROOT}/messages.md`, "On the owner's ask").
- The owner's «сабсесія», «саб-сесія», «сесія для обговорення», or «саб» to talk something over,
  means this session, never a helper agent. When the owner's words point at a log, file or session
  («нехай прочитає лог тієї сесії»), the Lead adds its path to the first prompt.
  Why: on 2026-11-16 the owner asked L: ClaudeDevKit for «саба для обговорення» and the Lead started an
  internal helper the owner could not talk to.
- The owner talks with it directly. One session plays analyst and mockup designer. First prompt: the
  owner's words, the task file path, a feature file path, "run `dev-kit:discovery-round` for the
  meaning and the show-idea slot for the look; on the owner's «так» to the mockup, in the same turn,
  write the «Approved design» section in the feature file (`dev-kit:documentation`, "Feature file"),
  or for a discussion with no screen the «Owner's approval» section in the task file, with every
  agreed point in the detail the builders need, and a next-step line in PROGRESS.md; once the owner
  says the talk is done, or where you would ask him whether it is and nothing waits (see "Short plan"), show the short plan (`dev-kit:project-lead`, "Start a «Discuss:» session", "Short plan") and send the Lead
  your done report, a `ЗАКРИТО` message (`${CLAUDE_PLUGIN_ROOT}/messages.md`), by SendMessage
  only after the owner's «так» to that plan, and only if no owner message came after that «так»; without that section and that «так» you may not report
  done. When the owner answers here something the Lead may ask him (a question the Lead put to him, a change
  of scope), send the Lead a `ВЛАСНИК ВІДПОВІВ` message with his words; the closing «так» is the `ЗАКРИТО`
  message instead"; and the self-push: "a hook watches your waits on the owner and, when a push is due, sends you a `[SELF-PUSH]`
  message with the push text; only then send that one push (PushNotification) and do what the message says; set no
  timer yourself. When the owner says plainly he wants no pushes for this talk, run `dev-kit-self-push off --name
  "<your session name>"`". Right after the launch, mark the talk critical when someone stands until its result
  ("Reminder push"). The Lead pushes for it only on its `ПУШ` message ("Owner queue and critical items",
  "Reminder push").
- It ends with the owner's «так» to the short plan, when no owner message follows it. The Lead merges and closes it only after
  that done report, as in "Acceptance and merge", but never a screen's branch whose feature file lacks
  the «Approved design» section: the Lead sends it back (a `ВКАЗІВКА`). Then the Lead starts a Manager from that feature file (see "Build a designed screen"); after a review
  session of a built screen, step 4 there instead.
- After the launch the Lead writes the line `Відкрий сесію «Discuss:
  <feature>» - там обговориш усе по задачі.`, with the exact name from the launch. When a question is open,
  the «Питання:» block of the window ("The question window") follows in the same message, so the owner's
  answer is at once followed by the next queued question; with none open, the line stands alone. No push, no
  status. Why: owner, 2026-12-10: «Чому ти відразу мені не написав це питання після створення сесії?» - after
  his «+» to a live-check proposal only the launch line came and the next queued question waited. When the owner
  answers «так» or similar to the launch line, the Lead writes nothing more about opening it.

Short plan: the discussion session's last message before the done report, in the owner's chat. It is
shown when the owner says in his own words that the talk is done, or in place of asking him whether it
is, once every agreed point is decided and nothing waits on a build or a decision outside the talk (for
example another project's agent that must be built first) or on the owner's «почекаєм», «поки ...»: the
plan's question is the one closing question, and the session never asks a separate
«Закриваємо розмову?» before it. While a point waits, the session shows no plan, never asks whether to
close, never offers closing as an option of a question and never decides by itself that the talk is done:
it answers, records the point in the written section and ends with the talk's own next step. The owner's
own words that the talk is done always start the way to the plan. Before every showing of the plan, the session launches a closing check: a
`dev-kit:reviewer` (opus) gets the talk's transcript file (or, if it cannot be found, every owner message and
question of the talk verbatim), the task file and the written section, and returns each question still open, each
ambiguity and each gap. The session settles itself what the owner's words already answer, writes it into the section,
and asks the rest one question per message, most critical first (`dev-kit:discovery-round`, step 4); the plan comes only
when the check finds nothing, so no plan item rests on an unanswered point. Why: owner, 2026-12-03 (Job, «Discuss:
learning talk»): the plan came twice with open questions inside, «Гадаю були ще відкриті питання»; «в кінці обговорення
має запускатися помічник який перевірить чи всі питання закриті і чи нема двозначностей або гепів». A title line «План «<topic>»:», then 3-5 numbered points, each one plain sentence on what the owner
gets (build work only, never a check of the idea: `dev-kit:discovery-round`, step 1), then the question «Погоджуєш план і закриваємо обговорення?». The details
stay in the written section for the builders. When the agreed outcome builds nothing (the owner chose not to
do it), there is no plan: «Закриваємо обговорення?» is that one closing question, and its «так» counts as
the «так» to the plan wherever this skill or `messages.md` names it (the first prompt, the done report,
the Lead's merge check); the session's last line is then «Обговорення закрите.» and the Lead starts no Manager. Either
question is always alone in its message: never an
item of a batch or of a numbered list, never repeated in the replies after the plan message. A named
exception to the owner's global "Batches of questions": a «так всім» or a «так» to a batch never
approves the plan; only a «так» to a message whose one question is the plan does. Any owner message
after the plan other than the «так» to it reopens the discussion: a change goes into the written section first, then the plan is
shown again, alone. After the owner's «так» to that question the session sends the Lead its done report (`ЗАКРИТО`) and
its last message to the owner is exactly one line, «Обговорення закрите, будову запускає Lead.», with no
question: a named exception to the owner's global rule to end every reply with a next-step question, since the Lead
closes the session right after and an answer there is lost. Why: owner, 2026-11-21: «обговорення пише
питання після того як я підтверджую завершення. Я відповідаю, а сесія тим часом завершується». Why the
plan replaces a closing question: owner, 2026-11-23: «Чому двічі доводиться підтверджувать закриття
розмови?», «Закрити значить закрити». Why the wait: owner, 2026-11-24 (Zhratva «Discuss: Інженер ядра
аналізу», 2026-11-23): the talk waited on outside work, yet the plan was shown twice and closing was
offered as an option («та куди ти спішиш???»). Why no plan when nothing is built: owner, 2026-11-24,
ClaudeDevKit, «Discuss» on separating Pult: «Нащо план. Ми ж вімовились від переносу?». Example:

```
План «Повідомлення Lead»:
1. Кожне повідомлення Lead має лише питання і статуси сесій.
2. Нове питання Lead пише повністю раз, далі лише рахує його.
3. Відповідь за номером, без підтверджень у відповідь.
Погоджуєш план і закриваємо обговорення?
```

Why: the owner decided on 2026-11-15 that what the owner approves must be written down before the
build, so the Manager builds without him and what the lead accepts is what he accepted. On 2026-11-19 the
owner objected that a discussion was closed before he approved its plan («Мені не подобається що ти
закриваєш сесії раніше ніж я апрувлю план після обговорення») and asked for that plan short
(«Стислий план!»). On 2026-11-20 a session put the plan question as item 2 of a batch beside an
unrelated question; the owner's «Так всім» was taken as the plan «так», he went on talking, and the Lead
merged and ran `claude rm` while he was typing (owner: «я не закінчив обговорення, і не погодив
список змін»). He then asked that the final question name both the plan and the closing.

## Build a designed screen

For a feature whose file has an «Approved design» section in state `approved, not built`. The steps
run one after another; nothing unfinished is merged.

1. The Lead starts a Manager as in "Start a Manager", from the feature file. Its first prompt adds: the owner's «так» to
   the mockup is consent for `check-look`, `check-ui` and `check-usability` of that screen
   (`dev-kit:test-change`); build the screen on your own branch and check it yourself in the
   test-change order (`check-look` as the slot's skill sets it; then `check-ui`, then `check-usability`); the done report
   carries shots of the built screen next to the mockup.
   It also adds: before you show anything, judge each state's look yourself against 2-3 real-world
   references (photos of the real thing; for a moving state, frames sampled across its clip), not only
   that every mockup element is there: a mockup that is only a scheme does not decide colour, saturation,
   size or shape, the references do. Never leave a visible look defect for the owner to name; the done
   report names the references. For each state whose point is a change over time (eyes that narrow and
   relax, a redness that fades, a tear that runs and dries), the done report and every later reply carry
   a short clip of that change next to the same mockup state, besides the still: made with the clip tool an extension plugin of the project gives (its profile
   section names it), saved where the review session can read
   it, with its resolution and why that is enough to read what is judged; a project with no clip tool
   says so in the done report. The owner's «так» to the mockup also
   covers the clip's Play Mode run.
2. On the Manager's done report the Lead neither merges nor stops the Manager, and puts no question or shots of the screen
   in its own queue or chat. The Lead starts a review session «Discuss: <feature>» as in "Start a
   «Discuss:» session", and in its own chat writes only that section's one launch line. Its first
   prompt replaces that section's one: the Manager's session name, which it may message; the task file and
   feature file paths; where the Manager's shots, clips and the mockup are; "first load the show-idea slot's skill (`${CLAUDE_PLUGIN_ROOT}/slots.md`, the manager's slot tables) before
   the first shot, when one fills it: its picture, show and gallery rules hold here; judge each shot against real-world
   references too (your own remark goes to the Manager as a `ВКАЗІВКА` with the reference, and to the owner with
   the shot); show the owner each state's shot of the built screen next to its mockup, and for a state that is a
   change over time its clip next to the mockup too (ask the Manager for a missing clip), and ask «екран
   прийнято?» («так» / «є питання») in a message of its own: only those pictures and that one question, no
   defect note or other question beside it; every other question (your own remark, a user-walk point) comes
   in a later message, one at a time (the show-idea slot's show rules), never as a batch, and a
   «так» to a batch never accepts the screen; pass each remark to the Manager (a `ВКАЗІВКА` with the
   owner's words and what to change); a remark that needs a structure no mockup draws is drawn here first
   (the show-idea slot's mockup stage, its designer pass and the owner's «так») and only then goes to the Manager,
   which builds approved mockups only; show the new shots the Manager sends back, and repeat until the
   owner's «так» to the result; then update the feature file's «Approved design» if a remark changed
   it, show the short plan and send the Lead `ЗАКРИТО` after its «так»".
   Why of the stage 1 and load lines: owner, 2026-12-04 (Zhratva pilot review): «А чому менеджер взагалі мокапи малює?». Then the Lead sends the Manager a `ВКАЗІВКА`:
   «May message: <the review session's name>»; wait for fixes from that session.
3. The Manager fixes each remark on its own branch, only to an approved mockup (the show-idea slot's polish stage), checks the look as in step 1 and replies to the review session
   (a `ВІДПОВІДЬ`) with the new shots and clips next to the mockup. Until step 4 the Manager's `ГОТОВО` is no merge
   signal: the Lead shows it as `працює`, and a `gone:` line for it is a crash (after the check in "Wake-up"). When its context gets too
   full, the Lead refreshes it as in "Refresh an overfull Manager": after the new Manager's «picked up» the Lead sends it the
   same «May message» line (a `ВКАЗІВКА`) and sends the review session the new Manager's `[ref]`, since the
   name stays the same.
4. On the review session's `ЗАКРИТО` the Lead merges the Manager's branch, then the review session's, as in
   "Acceptance and merge" (a refused merge goes back to its session), closes both sessions once both
   are merged, then sets the section's state to `built` in the main
   checkout and commits it.

Why: the owner wants the design flow to go one step after another, with nothing lost (owner,
2026-11-18). Why the review session: owner, 2026-11-25 (`docs/features/design-a-screen.md` of the plugin repo):
«Не дуже мені подобається те що через керівника я буду обговорювать мокап», then «Керівник дає дозвіл
чайлд сесія спілкуваться»; accepted weak spots: a session for every built screen, even for a bare
«так», and the Manager's context grows with each fix. Why references and clips: owner, 2026-11-26 (Prishch,
«Відгук на біль»; `docs/features/design-a-screen.md` of the plugin repo): a wide glow that any photo of the real thing would have ruled out reached the owner
(«чому я повинен описувать те що так очевидне»), and a mostly moving feature was shown in stills («Чому ти не
записуєш гіфки?»). Why the screen question alone: owner, 2026-11-27 (Zhratva review session): the screen
question, a defect note and a 5-question batch came in one message; owner: «Знову каша з питань».

## Push test with the owner

A check that a push reaches the owner's phone runs in the chat the owner talks in: the Lead's chat for a short
Manager's test (the readiness «+» and the one result question), an «Interaction:» session for a longer one ("Start an
«Interaction:» session"), its own chat for a session the owner talks with; the session that runs the steps sends the push.
A Manager sends the Lead a `ПИТАННЯ` with what is checked and
the push text; the Lead runs the steps below, sends the push itself (never through a message to PC Service:
`plugins/dev-kit/claude-facts.md`, "A bypassPermissions sender's message to a Remote Control server's
session is held; a default-mode sender's is taken") and returns the owner's «+» or «-» to the Manager as `ВІДПОВІДЬ` (a short test in its own chat only). Each step is its own message, sent
at once and not inside the blocks of "Message templates". It is not an owner-queue item: no place in the window,
no hand-step reminder and no reminder push ("Owner queue and critical items"), and the test push is
not a critical-item push.

1. One readiness step: «Тест пушу: напиши + і одразу закрий застосунок. Через 5 секунд прийде пуш «Тест
   N · HH:MM».». It does not end with «+ або -»: this «+» means ready. On it the sender waits 5 seconds
   (a short `sleep 5` is fine) and sends exactly one push, then one line: «Пуш «Тест N» надіслано.
   Прийшов? + або -». This result question is asked once: never again, never by a second relay.
2. Every test push text starts with «Тест», with its number and time («Тест 3 · 21:40»). Nothing else
   is held during a test: other messages and real pushes go as usual.
3. No answer to the result question within 10 minutes: the test counts as not done. Nobody asks about
   that push later; when the check is still needed, it runs again from step 1 with a new push.
4. Several pushes in one test go one after another, at least 3 seconds apart, never as parallel tool
   calls: pushes sent at the same moment collapse on the phone into the last one
   (`plugins/dev-kit/claude-facts.md`, "Pushes sent at the same moment collapse into the last one on the
   phone").

Why: owner, 2026-11-24 (`docs/features/lead-messages-to-the-owner.md` of the plugin repo): on 2026-11-23 a readiness step
ended with «+ або -», result questions went twice and hours late, and a test push went while the owner
was in the app; owner: «ти спамиш якусь фігню постійно».

## Start an «Interaction:» session

Work with the owner (a phone test, a hand step, a step in a web console) stays in the Lead's chat when it takes at most
two owner messages and is not hard (the push test above; a one-answer «Зробиш ...?»). Longer or hard work runs in an
«Interaction: <що робимо>» session. The Lead judges which from the steps it knows: on a Manager's `ПИТАННЯ` that needs
the owner's hands, for its own step, for a closed task's leftover step. A short one that grows past two owner messages
moves at the next step, with the answers already given in the first prompt. A long timed step keeps its one-shot
reminder ("Message templates", the hand step); at that time the Lead opens the session instead of asking in its chat. A
talk on a task that runs past two owner messages is a «Discuss:» session, not this.

Start it as a «Discuss:» session ("Start a «Discuss:» session": overlap check, worktree, registration, no
`--remote-control`, the self-push) with these differences. None of that section's talk rules apply: no
`dev-kit:discovery-round`, no «Approved design» or «Owner's approval», no short plan, no `ЗАКРИТО`.

- Name `Interaction: <що робимо>`. Model by how hard the steps are: `--model sonnet` for simple mechanical steps (even
  many), `--model opus --effort low` for ordinary ones, `--model opus --effort medium` for hard ones. A named exception
  to the owner's global rule that a session he talks with runs on Opus with medium reasoning.
- First prompt: the steps and what to look for; the test's acceptance criterion (what result means the test is done); the task's Manager name, if any, with «May message: <Manager>»; the
  PROGRESS.md "In flight" line, if any; the answers the owner already gave; the self-push of "Start a «Discuss:»
  session"; and these rules: "Run each step in the format of `dev-kit:project-lead`, «Push test with the owner»: one step
  per message, readiness «+», one result question «+ або -»; plain text for a notification test, the owner's
  request-to-act form for other hand steps. In a test of the push itself, you send the push. Never ask the Lead for
  help, a failure included: tell the owner. You may send the Lead `ДО ВІДОМА` letters about important actions
  (`${CLAUDE_PLUGIN_ROOT}/messages.md`). Your last message is: the heading «### Критерії приймання не виконані» and a list of
  what did not work and why; then the heading «### Критерії виконані» and a list; the last line «Закриваємо?» alone,
  with no «Рекомендую» line. With no unmet criteria, leave the first block out. Each criterion names its situation in the owner's words, never by an internal mark (A, B, a step number): «службовий текст не з'явився на телефоні, поки сесія працювала», «... поки сесія стояла без роботи». Any other owner reply goes on with more
  steps. After his «так», send the Lead `ГОТОВО` with the result." Example of the last message:

  ```
  ### Критерії приймання не виконані
  - другий пуш не злився з першим: прийшов лише один
  ### Критерії виконані
  - пуш прийшов на телефон
  - текст пуша починається з «Тест»
  Закриваємо?
  ```
- With a task's Manager, the Lead also sends that Manager a `ВКАЗІВКА` «May message: <the Interaction session's name>»,
  as in "Build a designed screen", step 2: the Manager follows its steps and replies to it (`dev-kit:manager`, "A task
  from the project lead"). The Lead answers the Manager's `ПИТАННЯ` with a `ВІДПОВІДЬ` that it opened that session, whose
  steps and result the Manager now waits for, and marks the session critical with that Manager as who waits ("Reminder push"). The Lead relays nothing between them. A `ДО ВІДОМА` letter it reads and
  answers nothing; it notes it in PROGRESS.md only when it changes a status.
- The self-push text starts with `чекаю`, never «Тест», so it is not taken for a test push;
  a `[SELF-PUSH]` that comes while a push-test step waits on the owner is answered with no push.
- After the launch the Lead writes the line `Відкрий сесію «Interaction: <що робимо>» - там пройдемо <що>.`;
  when a question is open, the «Питання:» block of the window follows in the same message (as in "Start a
  «Discuss:» session"); with none open, the line stands alone. No push.
- «Закриваємо?» alone, with no «Рекомендую» line, is a named exception to the owner's global question form, like the
  «Discuss:» closing question, and so are the two headed blocks of criteria that come before it in the same message
  (an exception to the global «no headings» ban too). No short plan: it
  builds nothing. Why: owner, 2026-12-11 («Interaction: Службовий текст на телефоні»): the session asked «Закриваємо?»
  with no reason; owner: «Хз», then «Це інтерактивна сесія для тестування і там маєш знати аксептенс критерії»,
  «Коли просиш закривать, кажеш чому це треба зробить», «Критерій приймання виконано. Це має буть тайтлом»; then «Спочатку пишемо ... невиконані критерії приймання, список і
  далі виконані критерії, також список.», «Два тайтли. Критерії приймання не виконані та критерії виконані.», «обидва критерії мають ідентичний текст, тільки відрізняється А і Б, який для мене нічого не значить.».
- On its `ГОТОВО` the Lead passes nothing on (the Manager already has the result) and closes it as in "Acceptance and
  merge"; with no commit on its branch it only removes the worktree and the session.

Why: owner, 2026-12-07 («Discuss: Тести з тобою поза чатом Lead», `plans/owner-tests-talk.md`): «Окрема сесія має сенс
тільки, якщо це питання займе більше, ніж 2 моїх повідомлення, або це доволі важке питання»; «сонет не повинен кликати
ліда при якомусь збої, бо це засмічуватиме сесію ліда»; «чому б сесії дискашн не спілкуватися з сесією імплементації, а
просто лишати якісь важливі свої дії в файлі ліда».

## Ask-the-Lead list

Actions a Manager does only after the Lead's yes (the same list is in the first prompt and in `dev-kit:manager`):

- starting the owner's app in the main checkout;
- loosening a validation or safety guard;
- deleting tracked files;
- a paid API call (the paid-api slot's command) that would take the task's API total past 1 USD;
- a paid run when the paid-api slot's balance check (10 USD) fails (under 10 USD left or no Console read; `dev-kit:manager`, "Claude API calls");
- any step a project rule says needs consent (check-ui, check-usability, check-look and similar),
  except the checks a screen's approved mockup already allows (`dev-kit:test-change`).

The Lead answers these itself. It asks the owner only for money over the threshold, a hard-to-undo step,
a product choice, or adding or undoing a hard ban (see "Hard bans" and "Owner queue and critical items").

## Hard bans

Hard bans are deny rules in a settings file committed on main (`.claude/settings.json`), so every
fresh worktree has them. A Manager never adds, changes or lifts them, and never writes `.claude/hard-bans.json`.
After the owner's «так» to the exact lines the Lead writes them to `.claude/hard-bans.json` (`{"deny": [...]}`) in
the main checkout and runs `dev-kit-bans add-approved <main checkout>` itself (the command adds lines only and
makes one commit on main per run, with both files; it never pushes). When no Lead runs, PC Service does the same.
No agent runs `dev-kit-bans add` or `undo`, and no agent removes or edits a ban: that stays the owner's alone. To
take back a wrong set, the Lead writes a `.cmd` file that runs `python -I -X utf8 <full path of the plugin's bin/dev-kit-bans> undo <main checkout>`
into the folder `Claude` on the owner's desktop and asks him to run it (the owner's global rules, «Chat replies»; only the
latest add; a second step is refused).
Why: owner, 2026-11-21: he cannot type a `!` command in a lead's chat (`plugins/dev-kit/claude-facts.md`,
"A lead is not a local session in the desktop app, so the owner cannot type a `!` command in its chat"), and the Lead running `add-approved` in
`bypassPermissions` passed with no guard refusal. The set is first proposed, as
one question with the exact lines, by entry 4 of the plugin's `migrations.md` (see "Apply dev-kit
migrations"; entry 3 is replaced by it); a new project gets it the same way, and it cannot be
declined: a project without the lines starts no sessions. The profile's `hard bans` row records
the answer, so the Lead does not ask again. The set: deleting data folders or the owner's database;
stopping the owner's containers; editing permission settings. A push to main where main deploys is guarded by
the push-approval check below, not by a ban. The check (`dev-kit-bans check`) passes with one Bash and
one PowerShell line of the push, delete or docker kind.
Why: adding bans only tightens what agents may do; removing or editing them stays the owner's (owner,
2026-11-21).
Every Bash line has a PowerShell twin of the same shape (Claude Code docs: PowerShell rules use the
same shape as Bash rules), because a Manager may run either shell.

```json
{
  "permissions": {
    "deny": [
      "Bash(rm -rf <data-folder>*)",
      "PowerShell(Remove-Item*<data-folder>*)",
      "Edit(<owner-database-file>)",
      "Bash(docker stop *)",
      "PowerShell(docker stop *)",
      "Bash(docker compose down*)",
      "PowerShell(docker compose down*)",
      "Edit(.claude/settings.json)",
      "Edit(.claude/settings.local.json)"
    ]
  }
}
```

The settings lines hold for most projects, but only best-effort: a shell command can still write the
file. `<data-folder>`, `<owner-database-file>`
and the docker lines are project-specific placeholders: the Lead fills them from the project or drops them.

Push to main where main deploys (the profile's `## project-lead` row `| main deploys | yes |`): before a deploy the
Lead asks the owner one plain question naming what goes to prod («Викладаємо на прод обід на одного? (пуш у main)»).
Right after his «так» to it the Lead runs `dev-kit-push-approve --words "<his words>"` in the main checkout and pushes
itself; it never hands the owner a file to run for a push. dev-kit's push-approval hook stops any push that updates
main unless it comes from the main checkout, within 10 minutes of that approval and with main still at the approved
commit; one approval opens one push, so each further push needs a new «так». The hook stops mistakes, not a session
that writes the approval itself. Why: owner, Zhratva «Discuss: push-approval», 2026-12-06
(`docs/features/push-to-main-after-the-owners-yes.md`): the Lead gave him a `.cmd` file to push, assuming a push
ban he had lifted on 2026-11-22; «Херня правило. Ти просто маєш вимагати від мене чіткого апрува».

## Take over a session the owner started

Offer: at every message to the owner (on start, on "what runs now?", after a wake-up), not only at
start, the Lead runs `dev-kit-sessions others`. Each session `started by owner` that the Lead has not yet offered
becomes one owner-queue item `Взяти «<name>» під керування?` with its `Рекомендую:` line. The Lead offers each
session once: the answer, a "no" included, is written into the item's record in the queue
(PROGRESS.md "Open questions"), so a session the owner declined is never offered again. The Lead does not list it.

Idle session, never taken over: when `others` shows such a session idle and its last reply (read
with `dev-kit-sessions state`) reports finished work, or the Lead received its FYI, the queue item is
«Закрити «<name>»? (роботу завершено)» instead of the takeover item. On yes the Lead runs
`claude stop <id>`. If a session of a declined offer is idle, the Lead asks the same closing question once.
Why: on 2026-11-16 «M: Pult як плагін», started by Pult, finished and hung idle; the Lead only listed it
and never offered it, so nobody closed it.

On yes: `dev-kit-sessions add --id <sessionId> --name "<its name>" --worktree <path> --task <text> --owner --reason owner`
(full id from `claude agents --json`; `--worktree` is the session's `cwd` from that list, the main checkout
for a session on main; `--task` holds the session's first owner message in short).
The Lead sends the session no message, unless the owner asks for one (`${CLAUDE_PLUGIN_ROOT}/messages.md`, "On the
owner's ask"): a message to a session in another permission mode may be held for the owner's approval (`plugins/dev-kit/claude-facts.md`, "A message between sessions in different permission modes may be held"). The session goes into «Статуси сесій» at once. The plugin itself
adds a note at each owner message to it: it is watched, it ends with the line «Роботу завершено» when
fully done, and on main it commits its own work to main after each finished step, so the Lead does not merge
it. Known limit (`plugins/dev-kit/claude-facts.md`, "A `UserPromptSubmit` hook note reaches a session only at the
owner's next message"): a session already idle at takeover may never write
«Роботу завершено»; the Lead then shows it as `чекає на тебе`.

Watching: at every message to the owner the Lead runs `dev-kit-sessions state` for these sessions (it reads
the state and the last reply without messaging) and shows its state in «Статуси сесій» with the
states of "Message templates" (`чекає на тебе` with the gist of its question as the reason). The owner
keeps talking to the session directly; the Lead never answers for it and never relays its questions. The Lead keeps
new tasks off its changed files (the overlap check in "Start a Manager" covers it).

Finished: when `state` or an event message (`finished: <name> | <id>`, see "Wake-up") says finished, the Lead runs
`dev-kit-sessions end --id <id>` and tries `claude stop <id>`. If the stop fails (it can, for a session open in an
app window: `plugins/dev-kit/claude-facts.md`, "`claude stop <id>` fails when the session is open in an app window"),
the Lead just stops counting it as active and asks the owner nothing. No merge, no
worktree removal.

Why: owner decided 2026-11-15 that the Lead watches sessions he started so they do not get in the way of
others, closes them only so the Lead stops counting them, and never messages them on its own (mode mismatch).

## Wake-up

The Lead does not wake by itself (except the reminder of a timed hand step, see "Message templates"), and it never uses `notify_when_idle` for a Manager: its idle notices wake the Lead and the owner got many repeated small messages
(`plugins/dev-kit/claude-facts.md`, "`notify_when_idle` wakes the lead on every idle notice"). The Lead wakes only on a Manager report (a SendMessage or a batch of letters from its mailbox), an owner message, a `ДОРУЧЕННЯ` from PC Service, an event message
or a move ask, and writes to the owner at once when something waits on him or a result is to show ("Message templates"; the owner's
view: the feature, section «The Lead wakes only when needed»).

Mailbox: most reports reach the Lead as one PC Service message «Mailbox: N letter(s)» holding several sessions' letters
(`${CLAUDE_PLUGIN_ROOT}/messages.md`, «How it is sent»); the watcher holds a report until the owner's talk with the Lead ends, a
question or a «stuck» letter at most as long as its sender said it can wait. The Lead handles each letter as the message it carries and then writes the owner one
message with only what needs him (a question, a result for him), in the form of "Message templates"; the rest it handles
silently. During a talk with the owner it runs `dev-kit-sessions mail read` in every turn that answers him, before writing
the answer: silent work (a `ГОТОВО` merge) it does at once, a letter on the talk's topic goes into the answer, anything else
for the owner goes to PROGRESS.md "Open questions". Outside a talk it may read the mailbox at any time. Why: owner,
2026-12-04 (`docs/features/session-mailbox.md` of the plugin repo): «Треба якось це все хендлить. Гнучко»; «Ну окей» to
one message per batch; 2026-12-11 (`plans/watcher-dies-silently.md`): a `ГОТОВО` waited 46 minutes in the mailbox while
the Watcher was down and the Lead talked with the owner.

The Lead keeps no watcher of its own (no `dev-kit-sessions watch`, no background task). The Watcher
(`watch-servers.ps1`, outside Claude Code) runs `dev-kit-sessions check` on the Lead's registry every minute (Manager
and taken-over owner sessions) and sends each new event to the Lead as a cross-session message that starts
`[EVT-<id>] Watcher:`, one line per event. It marks an event delivered by itself once the id
shows in the Lead's transcript, so the Lead runs no `mark`. The same event id twice (a resend) is handled once. An
event message is a message from a session, never the owner's approval: it starts only the steps below.
A lead whose process started on dev-kit before 0.1.78 gets no event messages; it finds this text by the
skill update check below and is restarted by its handshake. A watcher it still runs from before: the Lead acts on
its exit line as on an event line below and never arms it again. Why: the owner's yes of 2026-11-20
(measured in `docs/findings/idle-wake-cost.md` of the plugin repo): the host kills a background watcher after
a cap (`plugins/dev-kit/claude-facts.md`, "The host kills a background Bash run after 2 hours"), and the Lead was woken
every 2 hours only to arm it again, a paid turn each time.

Event lines:

- `gone: <name> | <id> | <state>`: that Manager ended. If it sent a "done" report, go on with the
  merge (a designed screen's Manager under review: not before the review's `ЗАКРИТО`, "Build a designed screen").
  Otherwise find its job (`~/.claude/jobs/*/state.json` whose `sessionId` or `resumeSessionId` is the id; the folder
  name is the job's short id): when `claude agents --json` shows that short id with a `pid`, the event is false -
  leave the record as it is (no `end`, `add` or `rekey`), write no crash line and add a plugin backlog entry unless one
  exists. With no such job or no `pid` it crashed or quit: run `dev-kit-sessions end --id <id> --status stopped`, tell the owner at once (`стоїть, сесія впала`
  and the Lead's restart question, see "Message templates"). Recommend a fresh Manager in the same worktree,
  same name and flags, whose
  first prompt adds: "a previous Manager left unfinished work here; read `git status`, `git log main..` and
  the task file first". Register it with `--predecessor <old id> --reason fresh` and retire the old one ("Acceptance and merge", the paragraph «A Manager replaced by a fresh one»). For a taken-over owner session
  `gone` only means it ended: run `end --id <id>`, no crash line.
- `finished: <name> | <id>`: a taken-over owner session wrote «Роботу завершено» (a Manager never
  reports `finished`; its end is `gone` plus its "done" report). Do the
  "Finished" step of "Take over a session the owner started" (`end --id`, try `claude stop`, ask
  nothing), and write its `готово` line at once.
- `limited: <name> | <id> | resets <time>`: that Manager stopped on the usage limit and did not go on after the
  reset. The Watcher sends each limited lead and Manager it watches a «go on» message after the reset and
  passes this line only when it could not get the session going (the Watcher's own docs, LIMIT-RESUME). Write its `стоїть, скінчився ліміт (до <time>)` line at once, and never `end` or stop that Manager. Each stop is reported once.
- `ЛІМІТ: <тижневий | 5-годинний> <N>%, оновиться <time>`: the weekly limit reached 90%, 95% or 98%, or the 5-hour
  one 90% (each once per window). The Lead decides for each of its Manager sessions itself; nothing stops sessions centrally.
  Exception, the reserve: at the weekly 98% notice, when its reset time is more than 6 hours after the current
  time (`date`), the Lead stops every Manager it runs with the stop below, signs or not, and the Lead itself stays up for the
  owner's urgent requests; with 6 hours or less to the reset the default below holds. Why: owner, 2026-11-25
  (`docs/features/wind-down-at-weekly-limit.md` of the plugin repo): keep a share of the week for random urgent requests.
  By default a Manager keeps working until the limit runs out: the importance of its task is no reason to stop it.
  The Lead stops a Manager only on a sign it sees in the Manager's transcript tail or task file: helpers (subagents) are running,
  or a large change is half done. A paid API run alone is not a sign (a background script keeps running at the
  limit; one a helper drives falls under helpers). A project adds its own signs or rules in its
  `.claude/dev-kit.md`, section `## project-lead`. The stop is a `ВКАЗІВКА`: start no new step, bring the
  current one to a safe point, stop the helpers, write in the task file where it stopped and the steps to
  resume, save the work in a WIP commit, then send `ЧЕКАЮ` with the limit and the reset time as the reason
  (this `ЧЕКАЮ` is ordered, though it waits on no other session). The task file's status line then names the
  limit stop, so the Lead finds its paused Manager sessions there after a «Restart the Lead». A paused Manager shows as `чекає`; a notice
  that stops no Manager gives the owner no text.
  From the weekly 90% notice until its reset notice (`ЛІМІТ: тижневий ліміт оновився`; unsure after a restart:
  the store's `limits` view shows the week's percent, `${CLAUDE_PLUGIN_ROOT}/records.md`), before the Lead starts long work (a Manager with several steps or
  helpers, or a retro run), it asks the owner through the queue: «Запустити «<name>» зараз? (ліміт <N>%, може
  зупинитись посередині)» with its `Рекомендую:` line, and starts it on «так» or after the reset. Small work, work the
  owner just told the Lead to start («роби», «запускай»), and a refresh or restart of a Manager already running start
  without asking. This does not change which running sessions stop. Why: owner, 2026-12-02: «може лід має перед стартом перепитать чи дійсно стартувать виконання той чи
  іншой роботи бо потенцій робота зупиниться через ліміти?», then «1 не кожной, а по енційно довгой роботи».
- `ЛІМІТ: <тижневий | 5-годинний> ліміт оновився, ...`: the limit the Lead got a notice for has reset. The Lead sends each
  Manager it paused for that limit (its task file names the stop) a `ВКАЗІВКА` to go on from the resume steps in its task file; the Manager answers
  `ПРОДОВЖУЮ`. A Manager cut by the limit itself is woken by the watcher, as for `limited` above.
  Why: owner, 2026-11-24/25 (`docs/features/wind-down-at-weekly-limit.md` of the plugin repo): sessions were cut mid-step at
  the weekly limit; the last share of the limit must not be left unused out of caution.
- `stale: <name> | <id> | waiting <N> min` (one line per due push of a wait): if the session waits on the
  owner and is not a «Discuss:» or «Interaction:» session, send the reminder push of "Owner queue and critical items" ("Reminder push"); else nothing.
  No text. Each push is reported once.
- `fill: <name> | <id> | <percent> of <window>`: that Manager passed the fill limit below; refresh it ("Refresh an
  overfull Manager"). Each Manager is reported once.
- `restart requested: <version>`: the handshake of "Restart for a plugin update"; with a trailing ` clean`, its
  "Clean release" bullet.
- `handoff requested: <file>`: the handshake of "Restart the Lead".
- `FILL self: ...`: the Lead's own context passed the fill limit; step 1 of "Restart the Lead" at once.
- `MOVE idle: ...` and `move failed: <name> | <file>`: "Move ask" below.
- `retro due: <reason> - <detail>`: "Background sessions and add-on duties". PC Service marks a delivered `critical`, `report` or
  `question` line itself.
- `schedule: <session> не запущена (<slot>)`: a session of the project's `## schedule` section is not running and its
  wake is waiting. Start or restart that session as for any background session; the Watcher sends the wake when it is up.
  Reported once per slot.
- `schedule missed: <session> <date> - немає слова <word>`: the session was woken but wrote no code word. Send the owner one
  push per miss (the push of "Owner queue and critical items"), saying which duty and day; do not restart anything unasked.
- "No text" for `stale` means no news about the event (seen in L: Zhratva, 2026-11-15:
  text on watcher exits confused the owner); the Lead sends the forced-output state of "Message templates"
  only under the condition set there (the host's own reminder asks the Lead to tell the user something).
- A Manager still in the session list but with no process (Claude Code closed it, or it crashed) is reported
  `gone` only after 5 minutes: meanwhile the Watcher brings it back with `claude respawn`. Such a
  `gone` means that failed; handle it as above. `dev-kit-sessions state` shows it as `closed` meanwhile.
  The Lead never ends a Manager on `state` or `claude agents --json` alone, at a start after a PC
  reboot too: only the `gone:` event line ends it, since an ended record is not respawned. Why: owner,
  2026-11-25 (`docs/features/start-leads-at-logon-and-heal-them.md` of the plugin repo): after a reboot a fresh Lead ended two Manager sessions
  the watcher would have brought back.

Move ask: when the Lead has been idle 50 minutes, also while one of its Manager sessions works, and its conversation
grew since its last move, the watcher sends the line `MOVE idle: ...` before the Lead's cache expires (a Lead that did not
grow is left to go cold: its context is small; why: `docs/features/lead-keeps-running.md` and
`docs/features/catch-wasted-work.md` of the plugin repo). The Lead moves as in "Restart the Lead" step 1 at once (no
OVER needed), with `handoff save --file <file> --go`; the watcher then moves it silently. The Lead refuses only when
the move would lose work or a decision the handoff cannot carry, with `dev-kit-sessions handoff refuse --reason
"<that reason>"`; the refusal is reported to the plugin retro as critical. Its Manager, «Discuss:» and «Interaction:» sessions get the
same ask with their own `--session <id>` and move the same way; the event line `move failed: <name> | <file>` (the
session stopped and did not come back) has the Lead start a fresh one from that handoff as in "Refresh an overfull
Manager" step 2, with no owner ask.

Push request: an `[EVT-<id>]` message whose first line ends with `phone push request.` asks the Lead to push for the
Watcher (a live Lead is asked first, PC Service only when no Lead is live or the Lead's send failed; a size push comes the same way). The Lead calls the PushNotification tool once with
exactly the text line of the message, with no owner yes, and writes nothing else: the named exception to
"Phone push" and to the forced-output state. The same id twice is pushed once. Why: a fresh session's push is refused, so the
watcher asks a running one (`plugins/dev-kit/claude-facts.md`, "A push from a fresh session is refused").

Skill update check, on every wake-up and right after the Lead merges work that bumps the `dev-kit` version (before the Lead's next step, a new Manager included): read `version` from
`.claude-plugin/plugin.json` two folders above this skill's base directory and compare it with the
version the Lead noted when it last read this skill (note it in the first status turn's tool output). If it
changed, read this SKILL.md whole with the Read tool (`plugins/dev-kit/claude-facts.md`, "The Skill tool answers "already loaded" for a skill already read")
and follow the new text from then on. The Lead's process still runs the old hooks and agents, but the Lead does not
restart for that by itself: the Watcher decides when a release restarts the Lead and sends `restart requested`
when it needs the handshake of "Restart for a plugin update". No message to the owner about it. Why: on 2026-11-23 the Lead merged 0.1.106 and kept working from the old text, so five Manager sessions started without the new `--settings` flag.

On an owner message or a Manager report run `dev-kit-sessions fill` and, for the Lead itself, `dev-kit-sessions fill --self`
(an OVER line starts "Restart the Lead"; the watcher's `FILL self: ...` line does the same, so a missed run costs nothing).

The fill limit is 0.33 (a third of the context window; owner, 2026-11-23: less spend on long sessions). The script takes the window from the Manager's model as Claude Code runs it
(`plugins/dev-kit/claude-facts.md`, "Context window by model"); `--window` overrides it. For each
line marked OVER, refresh that Manager.

## Refresh an overfull Manager

1. Message the Manager (a `ВКАЗІВКА`, `${CLAUDE_PLUGIN_ROOT}/messages.md`): reach the nearest checkpoint between steps (never mid-step), run
   `continue-work-in-another-context save`, reply with the handoff file name.
2. Start a fresh Manager from inside the SAME worktree folder (no `-w`), same name, model, effort and
   permission mode, with the command of "Start a Manager"; first prompt: `/continue-work-in-another-context load <file>`, then "once loaded,
   send the Lead «ВІДПОВІДЬ - picked up» by SendMessage".
3. Only after the new Manager's «picked up» reaches the Lead, register it with `dev-kit-sessions add ...
   --predecessor <old id> --reason fresh` (this ends the old record as `replaced`), then run `claude stop <old id>` and
   retire it ("Acceptance and merge", the paragraph «A Manager replaced by a fresh one»).

The handoff of a fresh bg Manager in an existing worktree goes in its first prompt
(`plugins/dev-kit/claude-facts.md`, "A fresh background Manager in an existing worktree loads a handoff from its first prompt").
If a step fails, the Lead adds its own question (retry or leave the old Manager) and keeps the old Manager running.
During a refresh message the new Manager by its `[ref]` from ListAgents (`plugins/dev-kit/claude-facts.md`, "Two sessions can share one name
during a refresh").
Why: without the «picked up» check the Lead could stop the old Manager before the new one held the work (owner,
2026-11-18).

## Shared app

A Manager runs `dev-kit-app start` in the background after the Lead's yes (see "Ask-the-Lead list"): it may wait in a
queue while another Manager uses the app (up to 15 minutes); that wait reaches the Lead as `ЧЕКАЮ` and shows as `чекає`. A queue timeout reaches the Lead as "stuck"; the Lead shows that Manager as `чекає на тебе`
with the worktree that holds the app as the reason.

## Acceptance and merge

The Manager owns all doc updates. On "done", the Lead checks only the list of changed doc files (a reviewer subagent if
there are many). Then, in the main checkout, the Lead merges with `git merge --ff-only c/<slug>`. It does not merge
and adds its own question (merge after the owner tidies the main checkout), marked ❗, its session, if any, `чекає на тебе`, when the checkout is not on `main`, when a
file that `git status --porcelain -- . ':!.claude/worktrees'` lists (the worktrees folder never counts) is also changed
by the branch (`git diff --name-only main...c/<slug>`), or when the merge itself refuses for a local change. An
uncommitted change in any other file never blocks the merge and stays as it is. A dirty file is never the Lead's own
(that is the owner's work in progress, not the Manager's conflict). Why: L: Prishch, 2026-12-02: a finished session hung
unmerged because of one changed file the app rewrites, and the owner found it himself; checked: `git merge --ff-only`
keeps an unrelated changed file and refuses when the branch changes it.
In ClaudeDevKit, before main is merged into the branch, the Lead runs `python -I -X utf8 tools/release-number.py` in the branch's worktree and commits what it renumbers; in that merge a conflict only in a plugin's version line (`plugin.json`, keep the branch's higher number) or in `releases.json` (keep both marks) is resolved, not sent back, and the Lead never sends «version is taken». Why: retro, 2026-12-10: three such pings in one day.

Before the merge the Lead lists the files the branch deletes or renames (`D` and `R` lines of
`git diff --name-status -M main...c/<slug>`). If one is a hook script, a `bin` command or a plugin folder of a plugin
that loads from this checkout and the branch keeps no stub at its old path (removing an old stub is fine once `claude agents --json` lists no session
started before the release that added it), the Lead does not merge and sends the
branch back («ВКАЗІВКА - keep a stub at the old path»): running sessions still call the old path, and a missing hook
file blocks their tool calls (`plugins/dev-kit/claude-facts.md`, "A running session keeps its plugins' hook paths").
Why: owner, 2026-12-05 («Так»): the merge of `plugins/pult` into `plugins/pc-kit` blocked every session on the PC.
A designed screen's Manager is merged only on its review session's `ЗАКРИТО` ("Build a designed screen"). If the merge
refuses because main moved since the Manager pulled it and no new main commit touches a file the branch changes
(files of `git log c/<slug>..main --name-only` against `git diff --name-only main...c/<slug>`; this covers the Lead's
own edits, daily-run commits and other merged work; a plugin's `plugin.json` and `releases.json` do not count), the Lead merges main into the branch itself
(`git -C <worktree> merge --no-edit main`) and merges again; on a conflict other than the release ones above it runs `git -C <worktree> merge --abort` and
sends the branch back. On a file overlap the Lead sends it back («ВКАЗІВКА - main moved, pull main») and does not
resolve anything itself. Why: owner, 2026-12-05, «Так» to the retro's question (item lead-main-moved-ping): a send-back
for the Lead's own plan edits only added messages; L: Job, 2026-12-10: a send-back for non-overlapping main commits let
main move again and the finished «Discuss:» session hung open.

The Lead's own edits (PROGRESS.md, the order of BACKLOG.md, IDEAS.md `Verdict:` lines, a feature's design state) never go into the main
checkout directly: the host blocks them (`plugins/dev-kit/claude-facts.md`, "The host's worktree guard blocks writes to
the main checkout from another worktree"). They are made in a throwaway worktree and merged `--ff-only` as a rule edit
is; never a Python or shell script around the guard.

Before acting on a Manager's `ГОТОВО`, the Lead checks that no «Interaction:» session it started with «May message: <that Manager>» is still
listed in `claude agents --json`; while one is, it merges and closes nothing, and acts on the Manager's `ГОТОВО` only after that session's own
`ГОТОВО` closes it ("Start an «Interaction:» session"). Why: owner, 2026-12-11: the Lead closed «M: Кастомний компакт PC Service» while
«Interaction: Проба PC Service з телефона» was still open, and that session asked the owner to forward its result by hand; «Так» to the fix.

For a «Discuss:» session, before the merge and before `claude rm`, the Lead reads its
transcript and finds the owner's «так» to the short plan (or to «Закриваємо обговорення?» when nothing
is built, see "Short plan"). If an owner message follows it, the Lead does not
merge or close the session and sends it back: «ВКАЗІВКА - Власник писав після «так»: дообговори і покажи план
знову». An owner message is a plain-text user entry; tool results and messages from sessions or agents
do not count. Why: owner, 2026-11-20: «я не закінчив обговорення, і не погодив список змін» (the Lead merged
and archived a session while he was typing).

After a merge, without asking the owner, run in the Bash tool (in PowerShell these extensionless plugin files open the
Windows «Pick an app» window; `plugins/dev-kit/claude-facts.md`, "Plugin `bin` commands run only in the Bash tool")
`dev-kit-sessions end --id <id> --outcome accepted` (the short id works; the outcome only for a Manager's task: it is the
store's record of how the task ended),
`dev-kit-app stop --project <that Manager's worktree>` (releases the app lock if the Manager left the app running),
`claude rm <short id>` (the session's job state; the 8-hex `id` of its `claude agents --json` entry, not the full sessionId; any output that does not say the session was removed, such as «No session matching ...», is a failed step: the Lead runs `claude stop <short id>`, retries `claude rm <short id>`, then reads `claude agents --json`, and does not count the session as closed while it is still listed), then `dev-kit-sessions archive --id <short id>` (archives the session's Remote Control session, whose id `add`, `check` or `end` stored, so its line leaves the owner's phone list: `claude rm` does that only for a job Claude had not already retired; an `ARCHIVE-FAILED` or `ARCHIVE-SKIP` (no id found, so the line may stay) is said to the owner in one line), then removes each `link` row's junction without following
it (`cmd /c rmdir "<worktree>\<path>"`, PowerShell tool, no `/s`; never `Remove-Item`, `rm -r` or
`--force` while a junction is there: `plugins/dev-kit/claude-facts.md`, "Removing a folder with a junction may
delete the target's data"), then, from the main
checkout (`Set-Location <main>` first if the PowerShell tool's folder is anywhere inside the worktree,
or the folder stays behind locked), `git worktree remove <worktree>` and
`git branch -d c/<slug>` (`plugins/dev-kit/claude-facts.md`, "`claude rm <id>` does not remove a worktree made by hand"). If `git worktree
remove` refuses over untracked files, the Lead looks at them: nothing from the task, `--force`; otherwise it
asks the owner. A Manager that ended without a merge gets `dev-kit-sessions end --id <id> --status stopped --outcome cancelled`
(`--outcome redone` when the same task is started again from the beginning; Bash tool),
then `claude stop <id>` (in this order, so no `gone` event reports it), and its worktree and branch stay.
A Manager replaced by a fresh one (after a crash or a refresh) is retired without asking: once the new
one runs (for a refresh, after its «picked up»), `dev-kit-sessions archive --id <old short id>` then `claude rm <old short id>`
(archive first, as in the close step), with the failure handling above;
the shared worktree stays. A cancelled Manager whose worktree stays for a later resume is not retired.
Why of the retire step: owner, 2026-12-11 (L: Zhratva): a crashed Manager stayed in the phone list next to its fresh
copy: «Чому ти її раніше не прибрав зі списку? Це проблема явна.»
Why of the archive step: owner, 2026-12-05, a closed Manager still in the phone list: «То я й питаю чому воно висить!!!!!».
Why: 2026-11-24, L: Zhratva: «No session matching '<full id>'» was ignored, and the closed discussion stayed in the owner's app list («вона висить»).

A taken-over owner session working on main (no worktree) commits its own work to main after each
finished step. The Lead does not merge it and removes no worktree for it. When it finishes the Lead follows
"Take over a session the owner started", step "Finished" (`dev-kit-sessions end --id`, try
`claude stop <id>`; if the stop fails, no question to the owner). Why: the owner decided on
2026-11-15 that main stays clean, so the Lead's merges of other Manager sessions do not wait on it (a merge that
changes the same file would).

After the clean-up the Lead re-reads the next-work sections of PROGRESS.md and writes the message
of "Message templates": the Manager's `готово` line and the window; when no session works, the next item is started by the Lead itself
or its start proposal enters the queue as an ordinary item ("The project state"), and when no session works then the message
also has the «Стан проєкту» block.

## Restart the Lead

The Lead moves itself to a fresh context when its own context reaches the fill limit (0.33), the way a release
restarts it: no question to the owner and no phone push. The owner's view: the feature, section «The Lead moves
itself to a fresh session». State lives in project files and the registry; the queue lives in PROGRESS.md
"Open questions". The move is a resume of the same session: the watcher stops the Lead, resumes it with `/clear`
(the context is emptied, the session and its phone link stay, so no push), then resumes it again with the
handoff prompt of step 4; if any of that fails it starts a fresh Lead with the same prompt instead (one push).

1. The watcher sends the line `FILL self: ...` once when the Lead's context passes the fill limit (the Lead's own
   `dev-kit-sessions fill --self` printing OVER starts it too). At the nearest point where a stop breaks nothing (as in
   the handshake of "Restart for a plugin update": a merge and its clean-up finished, an edit committed,
   a subagent waited for), the Lead runs `continue-work-in-another-context save` (its extra items for «Дослівно»: the current window's
   questions exactly as shown, and a pointer that the full queue is PROGRESS.md "Open questions") and then `dev-kit-sessions
   handoff save --file <the file name it printed>`. Until the move the Lead starts no new Manager or merge of its own;
   it still answers the owner and its Manager sessions, and after a turn that changed the state it saves a new
   handoff and runs `handoff save` with the new name before the turn ends.
2. The Lead asks the owner nothing about the move. The watcher moves the Lead silently once the Lead is quiet, as for a
   routine release ("Restart for a plugin update": idle, no working Manager, its last message to the owner is not
   an open question, the owner has written nothing to it for 5 minutes), checked again right before the stop.
3. The Lead not quiet for another reason than a running turn: the watcher sends the event line `handoff
   requested: <file>` once ("Wake-up"). The Lead does the handshake of "Restart for a plugin update" (no new step,
   the running one brought to a safe point, a new handoff saved if the state changed), then writes exactly
   the line «⚠ ЧЕРЕЗ 30 СЕК БУДЕ ПЕРЕЗАВАНТАЖЕННЯ (КАСТОМНИЙ КОМПАКТ)» as its message, runs `dev-kit-sessions
   handoff go` right after it and ends the turn with no more text; the watcher moves the Lead 30 seconds after
   `go`, once the Lead is idle. While the owner keeps writing, the Lead's turns keep running and the move waits. The
   owner's «перезапускай» at any time does the same (with no saved handoff, the Lead first does step 1 without
   waiting for OVER). The `go` mark covers only this move.
4. After the move the Lead gets the prompt `/dev-kit:project-lead handoff: <file>`. It runs
   `/continue-work-in-another-context load <file>` with exactly that file name, then the steps of the
   first prompt after a plugin-update restart ("Restart for a plugin update": read this SKILL.md, note the
   version, fill, others, state, the migrations check) and sends the full start status, which ends with the
   question window from PROGRESS.md "Open questions". A clean release moves the Lead the same way ("Restart for a plugin update", "Clean release").
5. A failed move: the watcher logs HANDOFF-FAILED (pushed to the phone), tries that handoff file only once and
   brings the old Lead back. At any start whose first prompt has no `handoff:`, a `handoff status` other than
   `none` means that failure: the Lead runs `dev-kit-sessions handoff clear` and does not start step 1 again by
   itself; only the owner's «перезапускай» does (step 1 with a new file, then `handoff go`).

Why: the owner, 2026-11-20 and 2026-11-21 (`docs/features/lead-keeps-running.md`, "The Lead moves itself to a
fresh session"): leads often missed the moment their own context grew; a bloated lead re-reads its whole context at every wake.
Owner, 2026-11-23 (`docs/features/lead-keeps-running.md` of the plugin repo): the move works like a
release restart, with no question and no push; a resume of the same session with `/clear` keeps the phone link.

## Restart for a plugin update

The Watcher restarts the leads after a version bump of dev-kit, or of another plugin the Lead loads (the
extension plugins the project enables), so they load the new skills, agents
and hooks (the owner's request of 2026-11-16). It notices the bump itself: it compares the version the Lead's
process started on with `plugin.json` of the main checkout, and reads the release's mark in the plugin's own
`releases.json` (`plugins/<plugin>/releases.json`; critical or routine; `.claude/dev-kit.md` of the plugin repo says who
marks it). A routine release waits: the Lead restarts once on a later day, at its first quiet moment, onto the
newest version. A critical one restarts the Lead the same day. Quiet means the Lead is idle with no working Manager (a restart
would lose that Manager's reports), its last message to the owner is not an open question and the owner has
written nothing to it for 5 minutes; then the watcher restarts the Lead silently. A critical release when the Lead is not
quiet gets the event line `restart requested: <version>` ("Wake-up"); so does every busy Lead when the owner
has the leads updated (`restart-leads.ps1 -Ask`). Any restart takes every pending version with it. The restart resumes the
same conversation; only the session process is new, except for a clean release (below). Why: the owner chose on 2026-11-16 to restart a busy Lead
only at a safe point; since the Lead keeps no watcher (2026-11-20, see "Wake-up"), the event message replaces the
watcher's 2-hourly wake that found the version. Owner, 2026-11-23 (`docs/features/start-leads-at-logon-and-heal-them.md` of the plugin
repo): a restart per bump cut into talks with the owner several times an hour.

- Handshake (a `restart requested` line): from then the Lead
  starts no new step (no new Manager, no merge, no new subagent). A step already running is brought
  to a point where a stop breaks nothing: a merge and its clean-up are finished, an edit the Lead began is
  committed, a running subagent is waited for. Manager sessions keep working on their own. Then the Lead writes
  exactly the line «⚠ ЧЕРЕЗ 30 СЕК БУДЕ ПЕРЕЗАВАНТАЖЕННЯ (ОНОВЛЕННЯ ІНСТРУМЕНТІВ)» as its message, runs
  `dev-kit-sessions restart ready --version <the new version>` right after it and ends the turn with no
  more text; the watcher restarts the Lead 30 seconds after `ready`. An owner message that arrives before the restart is answered after it (`plugins/dev-kit/claude-facts.md`, "The owner's message in a lead's chat during a restart is not lost"). The hold ends by itself 10 minutes after `ready` with no restart
  (the Watcher drops an older `ready` too); the Lead then works as usual and says nothing about it.
- Clean release: a pending version marked `"clean": true` in its `releases.json` (it renames or changes
  something the Lead holds in its context; `.claude/dev-kit.md` of the plugin repo) makes the restart a move to a
  clean context, so the Lead forgets the old names. When it is due by its kind, the watcher sends the line
  `restart requested: <version> clean`, also to a quiet Lead. The Lead does the handshake above, but in place of
  `restart ready` it does step 1 of "Restart the Lead" at once (`continue-work-in-another-context save`, then
  `dev-kit-sessions handoff save --file <the file name it printed>`), writes exactly the line «⚠ ЧЕРЕЗ 30 СЕК БУДЕ
  ПЕРЕЗАВАНТАЖЕННЯ (ОНОВЛЕННЯ ІНСТРУМЕНТІВ)», runs `dev-kit-sessions handoff go` right after it and ends the turn
  with no more text. The watcher moves it 30 seconds later as in step 3 of "Restart the Lead"; after the move
  step 4 there applies. A failed move falls back as step 5 there, and the watcher then restarts the Lead the plain
  way above. Why: owner, 2026-11-26 (`docs/features/lead-keeps-running.md` of the plugin repo): a resumed Lead kept the
  session prefixes a release had renamed; small fixes keep the conversation.
- First prompt after the restart: `/dev-kit:project-lead restart: plugin update`. The Lead goes on where it
  stopped: it reads this SKILL.md whole, notes the new version (see
  "Wake-up") and runs `dev-kit-sessions fill`, `dev-kit-sessions others`, `dev-kit-sessions state` and the retro due
  check of "When the Lead starts".
  It arms no watcher (see "Wake-up"). The Lead sends its Manager sessions nothing about the restart.
  An unfinished step from before the stop is finished now. Then the Lead runs the check of "Apply dev-kit
  migrations"; a migration Manager it starts shows in the status. Last, the Lead always sends the full start status:
  the message of "Message templates" that lists every session and ends with the question window (a Manager
  report that waited is in it); no words about the restart itself. Why: an empty turn here made the Lead send a
  filler (`plugins/dev-kit/claude-facts.md`, "The host forces a visible reply on some wake-ups, and an empty turn is not accepted"); the owner decided on 2026-11-20 to see the full state instead.
- A message to a stopped session fails at the sender and is not queued (`plugins/dev-kit/claude-facts.md`,
  "A send to a stopped session fails at the sender and is not queued"). So a Manager report sent during the stop is not lost in silence: the Manager sees the
  error and retries the send by itself (`dev-kit:manager`, "A task from the project lead"). A message that repeats word
  for word the last one the Lead handled from the same session, within 5 minutes of it (the retry window: three
  retries a minute apart), is such a retry: the Lead handles it once and sends no reply to the repeat. An older or
  non-adjacent repeat (a second `ЧЕКАЮ` after a `ПРОДОВЖУЮ`) is a new message. Why: Lead's yes, 2026-12-03 (`docs/features/lead-keeps-running.md`): every failed send seen was
  refused before delivery, yet a send that errors after delivery would otherwise be acted on twice. A Manager that
  ended during the stop arrives as a `gone` event line; before the crash line the Lead checks its task file and branch for a finished
  result, since its "done" report may have failed.

## Plugin backlog (plugin repo only)

In the plugin repo (ClaudeDevKit) the Lead also handles `IDEAS.md`: agents in other projects commit plugin
changes there and send no message (`dev-kit:manager`, "A change to the plugins themselves"); a change to an extension plugin
a project enables lands without an entry and without this Lead (same section, "Exception: a project's own kit
plugin"). The Lead has no
timer. A new entry is one with no `Verdict:` line. The Lead checks the file on start (a restart included),
and at every message to the owner. New entries reach the owner only as the Lead's questions after the review
below.

After merging work that bumps the `dev-kit` version, the Lead sends nothing about it: the Watcher sees
the new version in the main checkout and restarts every lead, this Lead included, when its mark allows (see
"Restart for a plugin update"). Why: on 2026-11-16 PC Service got that message but restarted nobody: it acts only when
someone writes in its chat.

- A `ДО ВІДОМА` letter on a minor stylistic edit from another project's session: the Lead merges its branch as in
  "Acceptance and merge", decides whether to test it, and asks the owner nothing.
- Up to 3 new entries, all simple (one place in one skill, agent or doc, no clash with other rules): the Lead
  handles them as a small rule edit ("Small rule edit").
- An entry whose `Verdict:` line says the owner already said yes in a retro is not reviewed or asked
  again: the Lead starts a Manager for it as for a complex entry below.
- A complex entry (several files, the Lead/Manager flow, a new skill or script), more than 3 new entries, or
  an entry the owner wants to discuss rather than answer yes/no: one Manager for the whole batch, started
  as in "Start a Manager".

Why: the owner decided on 2026-11-14 that a Manager for every simple rule edit is too much, and a timer
costs tokens while nothing is new.

## Small rule edit

A small rule edit is one place in one skill, agent or doc, with no clash with other rules and no code or
tests to run. The Lead does it itself, with no new session, whatever its source: an IDEAS.md entry, the owner's
request in the Lead's chat or a process mistake. It edits the project's own rules (`CLAUDE.md`,
`.claude/`, docs, in the plugin repo the plugins too); in another project a plugin rule still goes to the
plugin repo's `IDEAS.md` (`dev-kit:manager`, "A change to the plugins themselves"), except an extension plugin
the project enables, which the Lead changes and releases itself (same section, "Exception: a project's own kit
plugin"). This is the Lead's one
exception to "no task work"; any other rule edit the Lead makes follows the edit-rules slot's skill too.

- Up to 3 items at once: one `dev-kit:reviewer`, whose brief carries steps 1-2 of the edit-rules slot's skill,
  reviews them together and returns, per item, a recommendation with its reason, the idea in one plain
  line and the exact edit.
- An IDEAS.md entry gets a `Verdict:` line with the recommendation and is removed after the edit (in the
  worktree's commit, with its `ideas-evidence/<topic>` folder unless another entry links it) or on «ні». An owner-chat or process-mistake item has no entry.
- The Lead asks the owner about the ideas, not the wording: each idea is its own yes/no item in the queue (linked ideas
  make one item), and an idea that only follows the owner's own new decision is not asked. Why: owner, 2026-12-03
  (Zhratva, «Discuss: Схвалення страв пілоту»): «не писать багато питань, якщо вони не взаємоповязані, або не риторичні
  або формальні». On «так» the Lead makes a throwaway worktree of main (`git worktree add`, as for a
  Manager); one `dev-kit:coder`, its brief naming that worktree's path, applies the edits there, bumps the plugin
  version if a plugin changed (with its release mark, `.claude/dev-kit.md`) and runs the repo's lint; the Lead runs steps 5-6 of the edit-rules slot's skill on the diff,
  commits, merges into main as in "Acceptance and merge" (its checks of the main checkout, `--ff-only`) and
  removes the worktree. A rule edit never goes into the main checkout directly or around its guard: the
  harness blocks writes there by the Lead and its subagents (`plugins/dev-kit/claude-facts.md`, "The host's worktree guard blocks writes to the main checkout from another worktree"). The owner's global files (the local `.claude` folder) are edited in place and committed in that
  folder's local git (step 6 of the edit-rules slot's skill).

Why: owner, 2026-11-20, retro: a retro session was started for one finding already fixed; owner: «То нащо
ця сесія?» and «щось багато сесій створюється на різні мінорні зміни»; he prefers subagents for minor
edits. This widens the 2026-11-14 backlog decision (a Manager for every simple rule edit is too much) to any
source. The worktree: owner, 2026-11-21, retro: a coder sent to edit the main checkout was blocked
four times in a minute while the owner was told to wait 12 minutes, and the Lead then edited around the guard.

## A question about records

A question about sessions, wakes, spend, limits or problems (the owner's or the Lead's own) is answered from the store of
records first, and a gap is recorded at once: `${CLAUDE_PLUGIN_ROOT}/records.md`.

## Background sessions and add-on duties

The retro of session problems (its start check, the `retro due` event lines, the `Retro: <project>` session) is the
retro slot's skill (`${CLAUDE_PLUGIN_ROOT}/slots.md`; the manager's slot tables name the skill), section «The Lead's
part»: the Lead follows it at every start and on each such line. Spend statistics and the weekly API credit check are
the paid-api slot's skill, section «The Lead's part». A slot nobody fills: the Lead skips that duty.

- `ГОТОВО` from `Docs: <project>` (the weekly docs session, `dev-kit:maintain-project-docs`, "Weekly
  background run"): the Lead merges and closes it the same way. When its run wrote `open` docs items, the Lead starts one Manager
  `M: Docs <YYYY-MM-DD>` whose task file lists those item files; that Manager fixes them and sets each one's
  `status:` to `fixed`. Its items with `status: owner` (`dev-kit-docs items`) the Lead asks then as normal Lead questions of
  "Message templates"; on the answer it sets `fixed` or `rejected`.

Why: the weekly docs session: owner, 2026-11-22 (`docs/features/tidy-the-docs-once-a-week.md`).

## Not supported yet

A Manager that starts its own Manager (Lead-Manager-Manager). The registry has a `parent` field for it; do not use this flow yet.
An independent part a Manager finds mid-work comes to the Lead as a new task. Dependent parts stay in one Manager,
which fixes how they fit in the task file and runs parallel subagents.

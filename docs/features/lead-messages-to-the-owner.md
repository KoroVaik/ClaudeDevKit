# The Lead's messages to the owner

Epic: [Work through a project lead](../epics/work-through-a-project-lead.md)

## Purpose
You read what the Lead (the project lead) writes in one fixed form: the states of the sessions and a window of the two
oldest open questions, so a bare «так» always answers what you see. Only what needs you reaches your chat, and the
critical items also reach your phone. The Lead's other rules: [Hand work to the project lead](hand-work-to-the-project-lead.md).

## Rules
### The Lead's messages: session states and the question window
Every message from the Lead has up to two short blocks (a third when nothing works, below): «Статуси сесій» (each
session's state and name) and, last, the question window: the 2 oldest open questions,
written out in full, each its own line «● **1. <Тема>:** <що сталося>. <питання>?» (urgent ones first, `!` after the number; one alone has no number;
`●` is the orange dot of [One look for service lines](one-look-for-service-lines.md)), each after a separate cheap check that it
reads in your own words with no agent terms. Every other open question is only counted in the last line. The
window changes only after you answer, or when the Lead finds a shown question settled or its reason changed: answered questions leave and the next oldest come in; a new question only raises
the counter, and an urgent one that arrives meanwhile takes the first place in the next window. A rule the Lead changed shows as one line above the blocks, with nothing to answer:
«**Правило змінено:** <що тепер інакше>. Не подобається - напиши «поверни».» ([What the shared rules plugin gives](global-rules-plugin.md)).
Only a rule part that still needs your word (money, a loosened guard, your hand work, a hard-to-undo step) is asked, as an ordinary question of the window; when it follows a mistake the Lead admits, it comes at once
under its own heading, then stands first in the window until you answer. Every Lead message
that has text repeats the same window (the no-change lines below and one-line steps aside), and it also opens the Lead's first message after any restart, so your bare
«так», sent at any moment, answers the same shown questions. When more wait, the window ends with «● **Чекаю на тебе (6!):** ще 4 питання в черзі»: the number is every question that waits, and the same number stands in
the session's title ([Session titles show open questions](session-titles-show-state.md)). A bare «так» or «ні» answers the shown questions; «1 так»
or «2 ні» answers only that one and says nothing about the other (the next oldest then takes its place). The Lead never
asks back which one you meant. A question the Lead finds already answered (in a session or in the code) is not dropped unseen:
it shows once as one line «**Вирішено:** <що> - <як>», with no reason and no advice, at the end of «Статуси сесій» and not
counted; the Lead then drops it. If you say it is not resolved, it comes back in full.
A question that waits from an earlier day is checked again before you see it: when its reason no longer holds, only one line
comes, here with why: «**Вирішено:** дешевша модель для помічника - не міняємо, перевірка показала, що вона дорожча»; when the reason changed, the question comes with the new one.
Why: owner, 2026-12-24, «Так.» after the Lead of Prishch showed a question with a reason a later test had refuted.
The Lead writes to the chat only when something waits on you or there is a result you see: a new question, a merge, a
finished session, a failure or a stuck session. A session's progress or a step done sends no message; it appears in
«Статуси сесій» of the next message, and you can ask «що працює?» at any time. Two kinds of progress come at once: a time
left that grew to 1.5 times or more, with its reason («- **Працює:** «M: Тести» - прогін тестів (~2 год: запустив усі тести
репозиторію)»), and a session whose progress report is overdue and which the Lead found hung or doing needless work
([Time left on each running task](task-time-left.md)). The other sessions still at work share
one last status line «- **Ще працюють:** «A» (~15 хв), «B» (~1 год)». When Claude Code demands a reply where the Lead has nothing new, the Lead
shows the current state in this form (or the no-change lines below), never a filler phrase; with nothing running and nothing waiting, it is one line
saying so.
On a turn you did not start (a session's message, a helper's result, a Watcher event) the Lead writes no line
before or between its steps, in any language; only its final message, a launch line or the restart line. The
Watcher's message reminds it, and a check nudges it after such a line (owner, 2026-12-13: «той текст мені не
цікавий, щоб він мене не відволікав»); the retro watches for lines still shown and for wrong nudges.
When no session works any more (for example after the last one is merged), the message adds a block
«**Стан проєкту:**» between the statuses and the question: 2-4 plain sentences on what was just finished, what the project
waits on and what is blocked. A next task the Lead may start alone
([Hand work to the project lead](hand-work-to-the-project-lead.md), «What the Lead decides alone») it starts itself, and you see it as `працює` in
the next message. For any other next task the Lead's proposal («**Кошик:** <чому він наступний>. Запустити
нову сесію «M: Кошик»?») is an ordinary open question that takes its turn in the window; you usually start a discussion
yourself. The Lead writes the block again only when the state changed. While a session works, the message has neither.
Why: owner, 2026-11-26: a later Lead message ended with a different
question and his «так» went to the wrong one («Я написав так на попереднє повідомлення. Тут вже хаос якийсь»); a question
the Lead showed only in chat was lost when the Lead restarted, so every question is written to the queue first. The
window of 2 is his own proposal; it also answers owner, 2026-11-23, L: Zhratva, to a list of 4: «Щось ти багато написав,
додай правило що коли більше 3 питань то ти задаєш по 2 питання за раз». A found answer is shown once: owner, 2026-12-03, «Так
прибирай після першого показу, бо який сенс його далі спамить»; it carries a mark: «ті питання які закрились автоматично повинні мати лейбу щоб я не вчитувався в те що
вже вирішено». Fewer messages: «так краще, бо статуси всерівно втрачаються в потоці спаму ліда». Urgent first: «так, критичні наверх». No question for a defect: owner, 2026-12-03 (the Lead asked «Запустити нову сесію «M: Збій переїзду Lead»?» for a
defect): «Потрібно подумати над тим щоб лід сам хендлив такі питання. Бо тут блокером могоо буть тіки обмеження
потоімітам», «Не все ж підряд без питань», «1. Але ще до уваги боать приблизний розмір задачі», «По новом функціоналу питає частіше аніж по дефектам».
The next-task proposal is an ordinary queue item, not a closing line of its own: owner, 2026-11-26, «зазвичай я сам
прощу почати обговорення».
A check at the end of each Lead turn keeps this form: when a session's message, an event or a finished
helper woke the Lead (not your own message, and not while the Lead still owes you a reply), the Lead's reply must be empty,
one of the named short steps (a discussion start, a push test, a restart notice, the no-change lines, the grey merge note «Злито: <що> в main» during your talk), only the blocks, or topics under their headings ("Several topics in one message").
The text allowed above the blocks: when the Lead finishes or fails something you asked for in its chat, the reply
opens with «**Готово:** <result>» or «**Не вийшло:** <why>», so the result is not lost among the status lines; when you
complain or ask the Lead something, it opens with «**Відповідь:** <the cause, what changes>», so a fix is never silent, and the answer to a short question first names what it is about («**Відповідь:** про знімок екрана: він не бреше.»); when work here stands until you act outside the
chat (a sign-in), it opens with «● **Зроби:** <what> - <where>», which you answer with «+» or «-», never through a window with buttons
(a long hand step gets only the «**Відкрий:**» line instead).
A launch line (a grey line with its time or «**Запущено:** ...»), which agent-kit's rules demand, is not counted as free text; nor is a line right over its picture, nor the one-line «**Висновок:** ...» under a set of pictures, nor the alarm line above any reply while a free limit reset is about to expire ([Claude updates news](claude-updates-news.md)). On free
text before, between or after the blocks, the Lead gets a note to write the next message in form; the
message you saw is not sent again.
Why: retro of 2026-11-25: Lead replies broke the form with free text beside the blocks; owner, 2026-11-25, after
events were answered in free English text: «Чому на англ? Чому не показуєш статистику а пишеш цей текст?». When Claude Code forces a
reply and nothing changed since the Lead's last message, the reply is only the grey «Без змін: з 14:05» (the time of the Lead's
last real message, from a command, never guessed; it is the time that message shows after its first
title, «**Статуси сесій:** на 14:05», so you can find it: owner, 2026-12-05, L: ClaudeDevKit: «Давай дописувати до
Статуси сесій ще й час в дужках, щоб я міг знайти референс до цього вказаного часу», «Час має дописуваться до
найвищого тайтла по ідеї»), or with a question open a count line with that window's time, «● **Чекаю на тебе (6!):** <що чекає>
(з 14:05)»: the number is every question that waits, as in the title;
your bare «так» answers the window shown last (owner, 2026-12-13, L: ClaudeDevKit: «Давай, коли ти пишеш без змін, а
зверху було питання, на яке я маю відповісти, ти також маєш вказати, що є якесь питання до мене»). Why: a turn Claude Code forces to answer with nothing got
fillers from the Lead, so the owner decided on 2026-11-20 that the Lead shows the current state then; owner,
2026-11-22, a screenshot of five identical «Статуси сесій» messages in a row: «чи можна зробить щоб писалось пусте
повідомлення замість спаму повторів?»; owner, 2026-11-26:
«чому лід спамить повтори?» (the same «Статуси сесій» block after every event); owner, 2026-12-02: «Давай якщо треба відповідь від мене на питання,
то ти повторюєш Без змін. Приймаєш мої поради до обох?»; the time: owner, 2026-12-04, «20 разів підряд написано без змін»
with no sign of the last real activity ([Messages between sessions through a mailbox](session-mailbox.md)). The «Стан проєкту» block: owner,
2026-11-23, L: Zhratva, after its Lead sent only a `готово` line after a merge: «Давай зробим так щоб керівник
пропонував якусь задачу коли нічого вже не виконується, бо я не розумію стану»; on length: «Повідомлення довшим не
страшне бо робота не виконується а отже нічого не сховає цей опис». A session that waits on
something other than the Lead or you shows as «чекає» with its reason and resume time, not «працює» (owner yes,
2026-11-23).

### Several topics in one message
When a message holds more than the states and the window (a report, samples, a rule question), each topic stands under its own heading `# <Тема>`
with its question at its end and a line between topics; the session states are the topic `# Сесії`, a rule question comes last under
`# Нове правило`. The check at the end of a turn accepts text under such headings and sends back text with no heading. Why: owner, 2026-12-30: «тут
як мінімум мали б бути заголовки розбито на блоки, бо тут декілька різних тем в одному повідомленні ти мені надаєш».

### How a question and a state are written
An urgent question is one where a session stands and cannot move without your answer; a session that asks and goes
on, or a closed session with a leftover question, is not urgent. The window shows questions from sessions and the
Lead's own the same way (the Lead's own: start a new task session, close a session, take one over, restart a crashed
one, move the project's docs to the standard, new plugin ideas, a new current goal, and under «Питання від ретро» the rare question
of the retro, such as a fix that failed twice: the retro itself asks nothing, fixes by itself and keeps a passive list you get from the Lead on ask
([Fix agent problems in the retro](fix-agent-problems-in-the-retro.md));
the Lead never asks «Яку задачу запустити?»). A
question stands alone, with no line that names the asking session: its topic says what it is about, and the story names the session
only when you need it. It is in your words (what you
see or do on your side, never the Lead's own mechanisms), worded so the advice is «так». A question about
how a screen looks carries its shots next to the mockup every time it is shown in the window. An answered
question just leaves the window, with no confirmation line.

Each line of «Статуси сесій» is the state first as a bold label in a list item («- **Працює:** «M: Тести» - прогін тестів (~15 хв)»,
«- **Чекає на тебе:** «M: Імпорт» - питання про видалення»), then the session name exactly as the app shows it, in «», written as its link (`[«M: Назва»](<link>)`, never the bare address beside it; the link comes only from a command's output, and a made-up one is sent back once):
`працює` (with the time left), `чекає на тебе` (with the reason after the name; only when its question is in the Lead's queue, or when a task session stands on Claude's own request to allow a command: «- **Чекає на тебе:** «M: Імпорт» - дозволити або відхилити команду», with no question added), `чекає` (a session waits more than a minute on
something other than you, such as low memory or a retry timer; with the reason and the resume time: «- **Чекає:** «M: Імпорт меню» - не вистачило
пам'яті для запуску (повтор о 14:30)»), `стоїть` («- **Стоїть:** «M: Кошик» - скінчився ліміт (до 14:00)» or «- **Стоїть:** «M: Кошик» -
сесія впала»), `готово` (the work is finished and merged, or had nothing to merge). The start status and your «що працює?» list every session; any other
message lists the sessions whose state changed, plus each `готово` one until you next write to the Lead.
Sessions that wait on you in their own chat share one line with no reason, after «Ще працюють», «- **Відкриті розмови:** «Discuss: Меню»»; a talk's own title shows that it waits. With no question to you, no words of the message say that something waits on you, save the «Чекає на тебе» line on a command to allow.
Why: owner, 2026-12-24, the app's yellow dot on «L: Job» with no question there: «давай тоді максимально мінімізуємо оцей
хибне спрацювання». Claude puts that dot by the words of the last message, so it can still be wrong at times.
Measured 2026-12-24 to 30 (five leads on this rule): 5 of 133 status messages with no question got the dot (4%), against 44 of 240
(18%) on 2026-12-18 to 24, counted the same way. All five were on 2026-12-25 in «L: Prishch»: three said «твоє слово про
нього - у розмові», two a wait for the limit with «на твоє «запускай» - раніше». The 85 after them got none.
A finished session whose merge the Lead could not do because it waits on you (for example you must tidy the main
checkout first) is not `готово`: it shows as `чекає на тебе` with the gist of that question, and the
Lead's question about the merge is urgent (`!`), so it comes first in the window. The question leaves the
queue and the window on your answer; the status stays `чекає на тебе` until then, and after your «так» the session
shows as `працює` until the merge, then `готово`. Phone push: "Critical items reach your phone" below. Accepted
product rule: owner «Так», 2026-12-02.
Why: L: Prishch, 2026-12-02: such a session showed as `готово` and its question stood last in the queue, so you did
not know it waited on you.

### A step you do by hand
The Lead asks you only where you really choose; it never asks a question whose only sensible answer is «так». A short step only you can
do is told, not asked:
- nothing here stands without it: one line at the end of «Статуси сесій», «- **Можна зробити:** 4 нові картки в «Перевірці» - до того 4
  правила діють не повністю». No advice, no «+», not counted in the title. It stays in later status messages until the step is
  done; the Lead sees that itself where it can;
- work here stands until it is done: «● **Зроби:** <what> - <where>», which you answer with «+» or «-», counted as one.

A long or hard step still goes to a «Do:» session, and a step with a set time still gets one reminder.
Why: owner, 2026-12-24, on «Відповіси на 4 нові картки в «Перевірці»?»: «Ну, і мені, звісно, що я хочу, але нащо це питати? Можна
просто сказати мені, дай відповідь там на якісь то питання.»

### The Lead never asks what you already answered in a session
Before the Lead asks you about a session or shows its status, it reads what you wrote in that session since
its last report. If you already answered there (for example «так» to closing a discussion), the Lead drops its
own question silently and acts on your answer. Sessions also tell the Lead such answers in a message that
starts with a fixed kind word: every message between sessions starts with one word from a short fixed
list (`plugins/dev-kit/messages.md`), such as «ГОТОВО», «ПИТАННЯ» or «ВЛАСНИК ВІДПОВІВ».

### Critical items reach your phone
A critical item (a session cannot go on without you, a session crashed, a risk to data or money; except a question for a blocked merge, and a command to allow, whose push [the watcher asks for](fewer-pushes.md)) also comes as a push to your phone (the phone side:
[Run all projects from the phone](../epics/run-all-projects-from-the-phone.md), step 7). Every critical item
pushes once, when it appears, even before you answered the earlier ones ([Push fewer times](fewer-pushes.md)). A status
line alone (`готово`, a usage-limit stop) never pushes, and nothing else does: no progress, merges or
event lines that need nothing. The exceptions: the reminder below, a big Claude update ([Claude updates news](claude-updates-news.md)),
a find worth building ([Find useful practice](find-useful-practice.md); its question is shown at once, before older ones that are not urgent, also when it is about how the agents work: a named exception to the question rules of this file), a push the watcher asks the Lead to send for it, and a project's own pushes: a project may name its own push kinds and its own status
sections in its profile; a section's lines come inside «Статуси сесій», after the session lines, each
opening with the section's name. A push is one line under 200 characters in agent-kit's line template without bold, `Впала: «M: Кошик» (2 хв тому)` or
`Чекає на тебе: «M: Каталог» - питання про видалення старих записів (10 хв)`; it is skipped while you look at the screen.

A reminder push is the one time-based push, for a session that waits on you. When it comes, also at night, who sends it and
for which sessions: [Push fewer times](fewer-pushes.md).

### A push test asks you twice at most
When a check needs a push on your phone, the Lead (or, for a longer test, a «Do:» session) writes one line: «**Тест пушу:** напиши + і одразу закрий застосунок.
Через 5 секунд прийде пуш «Тест N · HH:MM».». Your «+» there means "ready". Five seconds later one push comes,
its text starting with «Тест», and the Lead asks once: «**Тест пушу:** «Тест N» надіслано - прийшов? + або -». Nothing else stops
during a test. With no answer in 10 minutes nobody asks about that push again; if the check is still needed, it
starts over with a new push. Several pushes in one test come at least 3 seconds apart.
Why: owner «так», 2026-11-24 («Discuss:» on push tests): on 2026-11-23 a readiness «+ або -» read as a result,
steps came wrapped in status blocks and twice, he was asked at 19:47 about a push sent at 17:27, and a test push
came while he was writing; «ти спамиш якусь фігню постійно».

Known limits:
- The reader check covers the Lead's questions, its own and those it relays from sessions, and the new questions of a «Discuss:» session, each once when first written in full; other sessions that talk with you directly are not checked, and developer words (a branch name like «main») count as unclear, which fits a non-developer reader.
- A wait whose question is not yet in your queue when the watcher's message arrives gets no reminder.
- The Lead's status and question messages are a named exception to agent-kit's rules on reply length and on news from helpers and sessions; its other replies follow those rules.

Why the reader check: owner, 2026-11-22: the rule «every question in your words» alone did not stop «USD-еквівалент за цінами
API» in a question; a separate cheap reader checks them (agent `question-reader`, model haiku, sees only the
question text, the picture names next to it and your list of terms in learning; a question that would change a
screen comes back to be drawn first unless it has both pictures, as it is now and as proposed; one with an obvious or already given
answer is not asked, nor one about how the sessions work inside, with no difference for you; one about several cases at once is asked on one example; advice that rests on «не знайдено» comes back when it does not
say how much was looked at, since a short look then reads as a checked fact).

## Acceptance criteria
- A new question arrives: the Lead's message shows the 2 oldest open questions in full, numbered, in your own words with no agent terms (a separate checker rewrites them first), and the last line counts the rest; the new question only raises the counter, unless it is urgent (then it takes the first place after your next answer).
- You answer a Lead message with a bare «так»: the Lead takes it as the answer to the questions shown in the window, whatever it wrote since, and acts, never asking «1 чи 2?». «1 так» answers only the first.
- Several Lead messages come one after another (a merge, a finished session): each repeats the same shown questions, so your «так» is never taken for another line.
- Claude Code forces a reply and nothing changed: with no open question you get only the grey «Без змін: з 14:05», 14:05 being the time of the Lead's last real message; with a question open, «● **Чекаю на тебе (6!):** <що чекає> (з 14:05)», 6 being every question that waits and 14:05 the time of the last window. A later message that opens with «**Готово:**», «**Не вийшло:**», «**Відповідь:**» or «**Відкрий:**» and shows no question ends that wait. Once 4 or more messages (yours and the Lead's) stand after the window, the Lead shows the window again in full, so you never scroll up for it.
- The Lead restarts: its first message shows the two oldest open questions again, read from PROGRESS.md "Open questions"; none was kept only in the chat.
- The Lead finds a question already answered: it shows once as one line «**Вирішено:** <що> - <як>» and is gone from the next message with no «так»; a
message of only such lines has no last line that counts questions.
- A question four weeks old rests on a reason that a later decision refuted: you see «**Вирішено:** <що> - <як>, <чому причина відпала>», not the question.
- A session's progress changes, nothing else: the Lead sends no message; the change is in the next one, or on your «що працює?». Its time left grew to 1.5 times or more: you get the status line with the reason at once.
- A session finishes while you are away: the Lead writes at once, and its message lists the session as «готово» once its work is merged (or had nothing to merge).
- A session finishes but the Lead cannot merge it until you answer (for example the main checkout needs tidying): the session shows as «чекає на тебе» with the gist of the question after its name, never «готово»; its question is marked ❗ and comes first in the window; no critical-item push; the question leaves the window on your answer, and after your «так» the session shows as «працює» until the merge, then as «готово».
- The last working session finishes and the next task is not a defect that is not large or a small follow-up of an agreed feature: the Lead's message adds 2-4 sentences on the project's state and queues one proposal of the next task, which shows in the window in its turn; while a session still works, it has neither.
- The last working session finishes and the next task is a defect that is not large or a small follow-up of an agreed feature: the Lead starts it with no question; the message lists it as `працює` and has no state block.
- A «Discuss:» session waits on you in its own chat and the Lead has no question: the Lead's message names it only under «**Відкриті розмови:**».
- New cards wait for you in «Перевірка» and no session stands on them: you see «**Можна зробити:** ...» in the status list, no question and no number for it in the
  title; once you answered the cards, the line is gone.
- A task session crashes: you get it at once, also as a push to your phone.
- A task session stands on Claude's request to allow a command: the Lead shows it as «чекає на тебе» with no question and sends no push of its own; once you allowed or refused it, the next message shows its real state.
- A task session waits on your answer for 40 minutes: you get a reminder push from the Lead, another 5 hours later, then daily; a session waiting on the Lead pushes nothing. A «Discuss:», «Design:» or «Do:» session pushes itself, a quiet one first after 5 hours; the Lead pushes for it only if that push failed.
- A second urgent question arrives while one already waits on you: it gets its own push.
- A check needs a push on your phone: you get one ready line, one push starting «Тест» and one «**Тест пушу:** «Тест N» надіслано - прийшов? + або -»; with no answer in 10 minutes nobody asks about it again.
- You answer a session's question inside that session: the Lead never asks you the same thing in its own chat.
- A session's message wakes the Lead and the Lead writes a note beside the blocks: the Lead gets a reminder of the form and you do not get the message twice; the Lead's answer to your own question is not checked.
- The Lead is told to end a step with no text: it ends the turn without any call too; a command that does nothing (`:`, `true`, a bare `echo`) is refused at once.
- On a turn the owner did not start, no line before or between the Lead's steps reaches the chat.

## Built in
- `plugins/dev-kit/skills/project-lead/SKILL.md`, `plugins/dev-kit/skills/project-lead/pushes.md`,
  `plugins/dev-kit/skills/project-lead/push-test.md`
- `plugins/dev-kit/scripts/unchanged_line.py`
- `plugins/dev-kit/agents/question-reader.md`
- `plugins/dev-kit/messages.md`
- `plugins/dev-kit/scripts/sessions.py`
- `tools/tests/test_sessions.py`
- `plugins/pc-kit/scripts/watch-servers.ps1`
- `plugins/dev-kit/hooks/lead-reply-form.py`
- `tools/tests/test_lead_reply_form.py`
- `plugins/agent-kit/hooks/noop-commands.py`
- `tools/tests/test_noop_commands.py`

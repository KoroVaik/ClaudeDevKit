# One look for service lines

Epic: [Run a task](../epics/run-a-task.md)

## Purpose
Text in any session's chat has three kinds, seen at a glance: a quiet grey line may be skipped, normal text with a bold
type first may be of interest, an orange dot means the owner is needed.
Why: owner, 2026-12-17: «зараз каша із форматування тексту і цих системних повідомлень ... ми дійдемо до якогось
одного вигляду»; 2026-12-29: «Щоб було мінімум 3 види таких текстів у чаті.»

## Rules

### The three kinds
`●` below stands for `$\color{D9A05B}{\bullet}$`, `grey(...)` for `$\color{5F6875}{\small\textsf{...}}$`.

- **Grey, may be skipped:** running work has no label, only its time, `grey(Звірка питання (1 хв))`; the rest has one,
  `grey(Готово: звірка питання)`. A launch, a status, news of a helper or session with no
  trouble, no change, a push, a merge, a restart, a trifle off the topic. One line each, at most 36 characters, the
  last in the reply; a line written during work stays where it was written. Only what changes something for the owner or
  shows who works: a routine step (a commit, a push) has no line unless he waits for it.
- **Normal, may interest:** the result, an answer, a cause, a mistake, a problem. Every block opens in bold with its type or a
  short subject: «**Причина:**», «**Скільки чекати:**». A line with a link is always of this kind.
- **Dot, the owner is needed:** a question, a request to act, the count of open questions. The dot stands nowhere else.

Parts of a line that do not apply are left out. In an English reply the same lines use English labels («Decide», «Tell me»,
«Do», «Waiting on you»). No emoji and no ALL CAPS in any service line, except one 🚨 at the start of an alert the owner
must not miss, which a project names (a job-interview invitation in Job), and the pause line in the table below.
Why: owner on coloured squares, 2026-12-29: «Вони дуже сильно забирають на себе фокус», so colour stands only where he is
waited for; on the grey line in a whole reply, on both screens: «О, отак уже непогано.»; 2026-12-30, «Давай.» to short grey lines
with no label: a line wider than the phone does not wrap and gets a scroll bar.

In the grey text there is no Markdown, no link (a session goes by its name) and none of `~ · _ % # $ & { } \`, since they
break the line; the time is «(15 хв)», a grown estimate says why: «(2 год: <чому>)». A quote and a code block stay for
samples and real quotes only.

### The length of a reply
The result in one sentence, the cause or explanation in at most two, the question, one or two grey lines;
the rest only when the owner asks.
Why: owner, 2026-12-29, on two long samples: «Я цю хуйню читати не збираюсь.»

### Several topics
Unrelated topics in one reply stand each under its own `# <Тема>` with a line `---` between them, each with its question
at its own end, numbered through the reply. One topic, or related questions answered together, has no heading. A trifle off
the topic is one grey line. The numbering through topics is on trial.

### The language of a session's chat
A session made to talk with the owner (Lead, «Discuss:», «Design:», «Interaction:», one he started himself) follows his chat rules from its
first message, also when he has typed nothing yet. A session that works alone («M:», «Retro:», «Docs:») writes its chat in
English, fixed lines included, until he types there himself; then it follows his chat rules. Letters between sessions do not change.
Why: owner, 2026-12-25: «вони зобов'язані там всередині робити роботу англійською. Бо це системні, типу як сабагенти.»
Built in: `plugins/dev-kit/messages.md`, "The chat of a session that works alone", and the owner's global rules.

### Helper and session launch
The launch line is also the status line of that work, never a second one:
`grey(Звірка питання (1 хв))`. It names no helper type, model or reasoning; only the costliest model class is named:
`grey(Пошук причини збою (Fable, 9 хв))`. So the line does not tell a helper's work from the session's own. Every helper still
has its own line, as a trial.
Why: owner, 2026-12-29: «давай поки писати усіх сірим, подивимося, як воно піде далі.»; the model for Fable only is his idea, 2026-12-30.

A session launch is a normal line, since its name is a link: «**Запущено:** «Discuss: Меню» · opus - обговорення меню», with
reasoning as «· reasoning **high**».
Why: the label says what happened; the session name shows it is a session, not a helper.

### One line while a session works
Work of over about a minute opens with one line on the whole task and its time, `grey(Виправляю кнопку (10 хв))`, never
on its first step; then the chat is silent until the result. Shorter work has no line. A session that still writes step
notes («Знайшов кнопку, дивлюся її стиль.») gets one hidden reminder with your next message; a session with none gets nothing.
Why: owner, 2026-12-29: «перший степ, перша надпись цих нотаток цілком можливий, але він має бути правильний». A reminder with
every message would only fill the chat's context, and a note already shown cannot be taken back.

### Side lines shrink beside a long reply
A normal line about something beside the reply's own subject (a session's launch, news, what is on the screen) is at most 36
characters beside pictures, or more than 3 sentences or list items; a session is «**Запущено:** «M: Кошик»». A problem still
says what broke. The Lead's status list keeps its lines.
Why: owner, 2026-12-24: «кількість їхніх тексту має прямо залежати від того, скільки в твоїй відповіді вже тексту».

### A picture's caption
One line in square brackets and italic: subject, the value that differs and a few words of opinion in round brackets,
*[Щипок, деталізація 6,6 мм (складка широка й м'яка)]*. It has no number and no word such as «Рисунок»; only when you choose
between several pictures of one set does each open with its number, *[2. Варіант Б (легше читати)]*, and «2» answers by it. Nothing on why it is shown, no separate description. Under a set of pictures stands one
«**Висновок:**» of 2-3 short sentences. A «Design:» session keeps its own item captions.
Why: owner, 2026-12-24: «мені оцей текст він дуже-дуже мішає. [...] Це все дуже розмиває мій фокус.», «в дужках можна
писати, що ти про це думаєш коротенько». The brackets and no number: owner, 2026-12-27: a numbered caption above a lesson text
read as the number of a new task, and italic alone was hard to notice.

### Pictures and text
Each picture stands right under the text it belongs to: text, its picture, the next text, its picture, then one short last text with
the answer, the question and the count line. Only pictures you compare as one set go together and, unless the set is one of several items, need no line over them: their captions name the
subject, their conclusion stands below. A text over a picture is
the first thing of the turn or one line of at most 90 characters; the rest stands in the last text, which makes sense alone.
A single picture with no text over it is held back once, before it reaches you, until the session writes its line.
Why: owner, 2026-12-27, on a lesson in this order: «це в рази зручніше читати». No line over a set: of 12 sets sent on 2026-12-30 under a rule that
asked for one, 11 had none, and he never remarked on it, while he asks for less text around pictures. The limit: a longer text written after a tool call reaches no app
(tested 2026-12-30: up to 106 characters kept, from 125 lost; `plugins/dev-kit/claude-facts.md`).

### Questions

| Kind | Form |
|---|---|
| one question | `● **<Тема>:** <що сталося>. <питання>?` |
| several questions | each its own dot line, numbered through: `● **1. <Тема>:** <що сталося>. <питання>?`, `● **2. <Тема>:** ...` |
| a next step | the same, its story is where things stand: `● **<Тема>:** <де ми зараз>. <крок>?` |
| to answer in words | `● **Розкажи:** <питання>?` |
| request to act | `● **Зроби:** вхід у Console - вкладка Chrome`, next line `(напиши "+", коли готово)` |
| a reading check | `● **Уточнення:** ти мав на увазі <X>?` |
| an open question the reply does not show | `● **Чекаю на тебе (3):** <що чекає>`, the last line before the grey ones ([Session titles show open questions](session-titles-show-state.md)) |

- A question is a small story understood from its own message, also hours later: the topic in bold, what happened, the question.
  The story and the question have at most 15 words each. The same full text stands each time the question is shown again.
  For example: `● **Пошук у папці Claude:** Lead шукав файл по всій папці й завис на дві хвилини. Заборонити такий пошук усім сесіям?`
  Why: owner, 2026-12-30: «Зараз я не розумію, до чого це питання задане.», then «виглядає ок.» to this look.
- «Так» is always the session's advice, so a bare «так» accepts every question shown. There is no advice line, no example in
  brackets and no word on where a rule will be written; what a yes costs, or that there is no basis for advice, stands in the story.
- An urgent question has `!` after its number, `● **1!. <Тема>:** ...`, a lone one `● **! <Тема>:** ...`.
- While one thing is tried step by step in a talk, a reply asks only what the next step needs; the other open questions
  are neither shown nor counted until the topic is settled. Why: owner, 2026-12-29: «Не задавай мені оцих купу всяких
  питань, поки ми робимо discussion».
- A rule change is not asked ([Rules change without asking you](global-rules-plugin.md)); only its part that still needs you is: `**Як буде:** ...`, then `● **<Тема>:** <що сталося>. Записати правило, що <ідея>?`. That reply asks nothing about the work:
  the work question comes in full in the next one, after your answer. When the reply also answers something else, the proposal is the last topic, under
  `# Нове правило`. Why: owner, 2026-12-28: «я хочу бути сфокусованим на одному домені».
- A question in a timer-started session has the same form, then the line «так / ні».

### The other lines

| Kind | Line |
|---|---|
| work runs | `grey(Прогін тестів (12 хв))` |
| result | `**Готово:** <що змінилось>` |
| failed request | `**Не вийшло:** <чому>` |
| answer to a complaint | `**Відповідь:** <причина, що зміниться>` |
| mistake | `**Помилка:** <що сталося>` |
| rule edit runs, under a mistake | `grey(Правка правила (5 хв))` |
| rule changed | `**Правило змінено:** <що тепер інакше>. Не подобається - напиши «поверни».` |
| rule not changed after your remark | `**Правило не змінено:** <причина>` |
| rule change taken back | `**Повернуто:** <що>` |
| rule idea sent to the Lead, under a mistake in a session that asks you nothing | `**Передано:** <Lead> - <ідея правила кількома словами>` |
| news of a helper | `grey(Готово: перевірка плану)`; with trouble `**Проблема:** coder - правка хука, тест падає` |
| a step you may do | `**Можна зробити:** 4 нові картки в «Перевірці» - до того 4 правила діють не повністю`, in the Lead's list |
| nothing waits | `grey(Чекаю на тебе (0): нічого)`, after a postponed question, or while the thing asked about is being redone |
| nothing changed | `grey(Без змін: з 14:05)` (no time when there is none), `grey(Без змін: нічого не чекає на тебе)` |
| push sent | `grey(Пуш: надіслано (14:05))` |
| restart of a Lead for an update | `grey(Перезапуск: оновлення (30 с))` |
| a Lead's compact | `grey(Компакт: 345 тис. токенів (30 с))` |
| compact soon, the very last line | `**Кастомний компакт:** за хвилину, зайнято 345 тис. токенів`, while own work holds it `**Кастомний компакт:** після цієї роботи, зайнято 345 тис. токенів` |
| session paused | `**Пауза:** НАСТУПНЕ ТВОЄ ПОВІДОМЛЕННЯ ЗАПУСТИТЬ КОМПАКТ (~40 с)`, the one line in capitals; the dot lines stand above it while a question is open ([A paused session](catch-wasted-work.md)) |
| open a session | `**Відкрий:** «Discuss: Меню» - там обговориш усе по задачі` |
| session closed | `**Сесію закрито:** далі можна <крок>` |
| talk closed | `**Обговорення закрито:** решту вливає Lead` (`усе вже в main`, `без будови`); before its build `**План:** «<тема>»` with its points; a design talk: `**Дизайн закрито:** зупинила пісочницю` |
| hand test closed | `**Критерії не виконані:**`, `**Критерії виконані:**`, each with a list |
| task session done | `grey(Done: Lead merges, closes (by 14:30))`; in a Ukrainian chat `grey(Готово: Lead зіллє роботу (до 14:30))` |
| merge | `grey(Злито: меню в main)`, `**Не злито:** <причина>` |
| taken-over session done | `**Готово:** роботу завершено` |
| request from PC Service | `**Від PC Service:** <запит>` |
| under a set of pictures | `**Висновок:** <що видно з усіх картинок разом>` |
| cost | `**Вартість:** ~2% тижневого ліміту (оцінка); API: 0 USD` |
| push test | `**Тест пушу:** напиши + ...` |

The Lead's list: `**Статуси сесій:** на 14:05`, then `**Працює:** «M: Тести» - прогін тестів (~15 хв)`,
`**Чекає на тебе:** «M: Імпорт» - питання про видалення`, `**Чекає:** «M: Меню» - бракує пам'яті (повтор о 14:30)`, `**Відкриті розмови:** «Discuss: Меню»`, `**Можна зробити:** <що, де> - <що без цього не працює>`, `**Вирішено:** запис у main - дозволено`, and
`**Стан проєкту:**` ([The Lead's messages to the owner](lead-messages-to-the-owner.md)).

Three waiting labels stay on purpose: «Чекає на тебе:» in the Lead's list (a session's question is in the Lead's queue), «Чекає:» there (it
waits on something else) and «Чекаю на тебе» from the session itself. The waiting label has no number only in a push.

### Phone push
The normal line without bold (the phone does not render it):
«Чекає на тебе: «M: Каталог» - питання про видалення (10 хв)».

### Samples are shown rendered
A sample of formatted chat text is shown inside a blockquote, never a code block (agent-kit rules, "Answering"). A new look of
chat text is shown on a recent real reply, short, as a pair «Було» / «Стало».
Why: owner, 2026-12-29: «Я тоді чітко бачу, наскільки це покращило або погіршило.»

Known limits: messages between sessions (`ГОТОВО - ...`, `ПРОГРЕС - ...`) and watcher lines keep their own form, since the
owner does not read them; picture captions have their own form ("A picture's caption"). The grey differs a little between the
desktop app and the phone, and on the desktop its font has serifs. Sessions on older rules still write the older bold lines; the scripts read both.

## Acceptance criteria
- The owner sees a helper launch as one grey line «Виправляє варіанти (15 хв)»; no separate
  launch and status lines ("Helper and session launch").
- A helper finishes with no trouble: one grey line; it fails: a normal line «**Проблема:** ...» ("The three kinds").
- A reply with a result, a question and a running helper: «**Готово:**» first, then the dot line, the grey
  line last ("The three kinds", "Questions").
- Two questions of one topic are two dot lines, numbered 1 and 2, each with its topic and story; a bare «так» accepts both ("Questions").
- A question shown again three messages later has the same full text, so it is understood from that message alone ("Questions").
- A grey line fits the phone's width with no scroll bar ("The three kinds").
- Two unrelated questions of the owner: two topics with headings and a line between them, their questions numbered 1 and 2;
  one topic has no heading ("Several topics").
- A reply that does not repeat an open question ends, before the grey lines, with `● **Чекаю на тебе (1):** <що чекає>`; one that
  shows them all has no such line ("Questions").
- A look is tried step by step while two other questions are open: the reply asks only about the look ("Questions").
- Three pictures to compare and a helper launch in one reply: each caption is one line in square brackets and italic with its number, one «**Висновок:**» stands below, and the
  helper line has at most 36 characters ("Side lines shrink beside a long reply", "A picture's caption").
- One picture that asks for no choice: its caption has no number, and no asterisk is printed on it ("A picture's caption").
- Two separate defects fixed in one reply: a line, its picture, a line, its picture, then the last text with the question ("Pictures and text").
- Two variants of one page: the two pictures with their captions, then the conclusion and the question; a line over the pictures is not needed ("Pictures and text").
- A helper on Fable shows «(Fable, 9 хв)»; on any other model no model is named ("Helper and session launch").
- No service line uses an emoji or ALL CAPS, except the 🚨 of an alert and the pause line; a phone push has no bold, dot or grey ("The three kinds", "Phone push").
- Only an alert the owner must not miss starts with one 🚨 ("The three kinds").
- Long work shows one grey line on the whole task and no step notes; after a note the session is reminded with each later message until its context is compacted ("One line
  while a session works").

## Built in
- `plugins/agent-kit/rules.md` ("Answering", "Reply style", "Launch line", "Message forms", "Waits", "Questions to the user", "The count
  line", "Rule edits", "News from helpers and sessions"), `plugins/agent-kit/values.json` (the default wording; the
  owner's is in his `agent-kit.json`)
- `plugins/dev-kit/skills/project-lead/` (`SKILL.md`, `pushes.md`, `push-test.md`, `restarts.md`, `discuss.md`, `design.md`,
  `interaction.md`, `pc-service-request.md`), `plugins/dev-kit/skills/manager/SKILL.md`
- `plugins/dev-kit/scripts/unchanged_line.py`, `plugins/dev-kit/scripts/self_push.py`, `plugins/dev-kit/scripts/sessions.py`,
  `plugins/dev-kit/scripts/session_mailbox.py` (printed lines)
- `plugins/agent-kit/scripts/question_count.py`, `plugins/agent-kit/hooks/mistake-form.py`,
  `plugins/agent-kit/hooks/word-caps.py`, `plugins/agent-kit/hooks/question-line.py`, `plugins/agent-kit/hooks/step-notes.py`, `plugins/agent-kit/hooks/picture-text.py`,
  `plugins/dev-kit/hooks/lead-reply-form.py`, `plugins/rules-kit/scripts/talk.py` (they read these forms)

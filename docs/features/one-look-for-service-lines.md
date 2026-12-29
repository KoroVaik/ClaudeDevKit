# One look for service lines

Epic: [Run a task](../epics/run-a-task.md)

## Purpose
Every fixed line an agent writes into the chat (launch, status, result, wait, closing, questions, pushes) follows one
template, so the owner reads any of them at a glance, in any session.
Why: owner, 2026-12-17: «зараз каша із форматування тексту і цих системних повідомлень ... ми дійдемо до якогось
одного вигляду».

## Rules

### Template
`**<Мітка>:** <хто> - <що> (<час>)`: a bold Ukrainian label with the colon inside the bold, then who, a spaced
hyphen, what, and time in brackets when there is one. Parts that do not apply are left out. Small variations are
allowed as long as they keep this order and look. In an English reply the same lines use English labels.

No emoji and no ALL CAPS in any service line, except one 🚨 at the start of an alert the owner must not miss, which a
project names (a job-interview invitation in Job), and the pause line in the table below.
Why: the bold label already says what the line is; the alarm must not be missed.

Time left stands in brackets with no word «лишилось»: «(~15 хв)»; a grown estimate says why: «(~2 год: <чому>)».

### The language of a session's chat
A session made to talk with the owner (Lead, «Discuss:», «Design:», «Interaction:», one he started himself) follows his chat rules from its
first message, also when he has typed nothing yet. A session that works alone («M:», «Retro:», «Docs:») writes its chat in
English, fixed lines included, until he types there himself; then it follows his chat rules. Letters between sessions do not change.
Why: owner, 2026-12-25: «вони зобов'язані там всередині робити роботу англійською. Бо це системні, типу як сабагенти.»
Built in: `plugins/dev-kit/messages.md`, "The chat of a session that works alone", and the owner's global rules.

### Helper and session launch
The launch line is also the status line of that work, never a second one:
«**Помічник:** coder · opus - виправляє варіанти (~15 хв)». The helper type is short (no plugin prefix), the model short;
the skill is not shown. Reasoning appears only when above medium, as «reasoning **high**» (value bold, no colon), between
the model and the hyphen: «**Помічник:** reviewer · sonnet · reasoning **high** - перевіряє план (~5 хв)».

A session launch: «**Запущено:** «Discuss: Меню» · opus - обговорення меню», with reasoning shown the same way.
Why: the label says what happened; the session name shows it is a session, not a helper.

### One line while a session works
Work of over about a minute opens with one line on the whole task and its time, «**Працює:** виправляю кнопку (~10 хв)», never
on its first step; then the chat is silent until the result. Shorter work has no line. A session that still writes step
notes («Знайшов кнопку, дивлюся її стиль.») gets one hidden reminder with your next message; a session with none gets nothing.
Why: owner, 2026-12-29: «перший степ, перша надпись цих нотаток цілком можливий, але він має бути правильний». A reminder with
every message would only fill the chat's context, and a note already shown cannot be taken back.

### Side lines shrink beside a long reply
A line about something beside the reply's own subject (a launch, a status, news, what is on the screen) gets shorter the
more text the reply holds: with pictures, or more than 3 sentences or list items, it is the label, at most 5 words and the
time, «**Помічник:** готує гру (~7 хв)», with no type or model; a session is «**Запущено:** «M: Кошик»». A problem still
says what broke. The Lead's status list keeps its lines.
Why: owner, 2026-12-24: «кількість їхніх тексту має прямо залежати від того, скільки в твоїй відповіді вже тексту».

### A picture's caption
One line: number, subject, the value that differs and a few words of opinion in brackets, «1. Щипок, деталізація 6,6 мм
(складка широка й м'яка)». Nothing on why it is shown, no separate description. Under a set of pictures stands one
«**Висновок:**» of 2-3 short sentences. A «Design:» session keeps its own item captions.
Why: owner, 2026-12-24: «мені оцей текст він дуже-дуже мішає. [...] Це все дуже розмиває мій фокус.», «в дужках можна
писати, що ти про це думаєш коротенько».

### The lines

| Kind | Line |
|---|---|
| work runs | `**Працює:** <хто> - прогін тестів (~12 хв)` |
| result | `**Готово:** <що змінилось>` |
| failed request | `**Не вийшло:** <чому>` |
| answer to a complaint | `**Відповідь:** <причина, що зміниться>` |
| mistake | `**Помилка:** <що сталося>` |
| rule idea sent to the Lead, under a mistake in a session that asks you nothing | `**Передано:** <Lead> - <ідея правила кількома словами>` |
| news of a helper | `**Готово:** reviewer - перевірка плану`, `**Проблема:** coder - правка хука, тест падає` |
| request to act | `**Зроби:** вхід у Console - вкладка Chrome` |
| a step you may do | `**Можна зробити:** 4 нові картки в «Перевірці» - до того 4 правила діють не повністю`, in the Lead's list |
| questions wait | `**Чекаю на тебе (3):** <що чекає> - приймаєш мої 3 поради?`, the last line of the reply ([Session titles show open questions](session-titles-show-state.md)) |
| a question waits while the session works on | `**Працюю далі, коли зможеш (1):** <що чекає> - <той самий кінець>`, in place of the line above |
| nothing changed | `**Без змін:** з 14:05` (no time when there is none), `**Без змін:** нічого не працює і не чекає на тебе` |
| push sent | `**Пуш:** надіслано (14:05)` |
| restart | `**Перезапуск:** кастомний компакт - через 30 сек` |
| session paused | `**Пауза:** НАСТУПНЕ ТВОЄ ПОВІДОМЛЕННЯ ЗАПУСТИТЬ КОМПАКТ (~40 с)`, the one line in capitals; the count line stands above it while a question is open ([A paused session](catch-wasted-work.md)) |
| open a session | `**Відкрий:** «Discuss: Меню» - там обговориш усе по задачі` |
| session closed | `**Сесію закрито:** далі можна <крок>` |
| talk closed | `**Обговорення закрито:** решту вливає Lead` (`усе вже в main`, `без будови`); before its build `**План:** «<тема>»` with its points; a design talk: `**Дизайн закрито:** зупинила пісочницю` |
| hand test closed | `**Критерії не виконані:**`, `**Критерії виконані:**`, each with a list |
| task session done | `**Done:** Lead - merges the work and closes the session (by 14:30)`; in a Ukrainian chat `**Готово:** Lead - зіллє роботу і закриє сесію (до 14:30)` |
| merge | `**Злито:** «M: Кошик» - меню в main`, `**Не злито:** <причина>` |
| taken-over session done | `**Готово:** роботу завершено` |
| request from PC Service | `**Від PC Service:** <запит>` |
| under a set of pictures | `**Висновок:** <що видно з усіх картинок разом>` |
| cost | `**Вартість:** ~2% тижневого ліміту (оцінка)` |
| push test | `**Тест пушу:** напиши + ...` |
| part of a long reply | `**Де ми:**`, `**Що далі:**` |

The Lead's list: `**Статуси сесій:** на 14:05`, then `**Працює:** «M: Тести» - прогін тестів (~15 хв)`,
`**Чекає на тебе:** «M: Імпорт» - питання про видалення`, `**Чекає:** «M: Меню» - бракує пам'яті (повтор о 14:30)`, `**Відкриті розмови:** «Discuss: Меню»`, `**Можна зробити:** <що, де> - <що без цього не працює>`, `**Вирішено:** запис у main - дозволено`, and
`**Стан проєкту:**` ([The Lead's messages to the owner](lead-messages-to-the-owner.md)).

Three waiting labels stay on purpose: «Чекає на тебе:» in the Lead's list (a session's question is in the Lead's queue), «Чекає:» there (it
waits on something else) and «Чекаю на тебе» from the session itself. The waiting label has no number only in a push.

### Questions
- «**Раджу погодитись:**» when every item is a yes/no question whose advice is «так». Each item is the question in
  plain text; its reason goes in brackets on the next line, starting «бо»:

  > **Раджу погодитись:**
  >
  > 1. Прибрати значки і великі літери?
  >    (бо жирна мітка вже каже, що це за рядок)

- «**Питання:**» when something must be learned from the owner and there is no advice (the fixed questions «Закриваємо?»
  and «Ти мав на увазі <X>?» included). In a mixed list the label is «Питання:»; an item with advice has
  «(раджу так, бо ...)» on the next line, one without advice is the bare question.
- Advice «ні» is not written: the item is reworded so that «так» is the advice.
- The labels «**Чому:**» and «**Як буде:**» of a rule proposal are bold. A question in a timer-started session uses the
  same blocks, then the line «так / ні».

### Phone push
The same template without bold (the phone does not render it):
«Чекає на тебе: «M: Каталог» - питання про видалення (10 хв)».

### Samples are shown rendered
A sample of formatted chat text is shown inside a blockquote, never a code block (agent-kit rules, "Answering").

Known limits: messages between sessions (`ГОТОВО - ...`, `ПРОГРЕС - ...`) and watcher lines keep their own form, since the
owner does not read them; picture captions have their own form ("A picture's caption").

## Acceptance criteria
- The owner sees a helper launch as one line «**Помічник:** coder · opus - виправляє варіанти (~15 хв)»; no separate
  launch and status lines ("Helper and session launch").
- Three pictures to compare and a helper launch in one reply: each caption is one line, one «**Висновок:**» stands below, and the
  helper line has at most five words ("Side lines shrink beside a long reply", "A picture's caption").
- A helper with reasoning above medium shows «reasoning **high**»; at medium or below the word is absent ("Helper and
  session launch"); the short line of a long reply never shows it.
- The Lead's session list, results, waits, «no change», closing and merge lines all start with a bold label and
  follow «who - what (time)» ("The lines").
- A yes/no batch with advice comes under «**Раджу погодитись:**», each reason in brackets on the next line; an open
  question comes under «**Питання:**» ("Questions").
- No service line uses an emoji or ALL CAPS, except the 🚨 of an alert and the pause line; a phone push follows the template without bold ("Template", "Phone push").
- Only an alert the owner must not miss starts with one 🚨 ("Template").

- Long work shows one «**Працює:**» line on the whole task and no step notes; after a note the session is reminded once ("One line
  while a session works").

## Built in
- `plugins/agent-kit/rules.md` ("Answering", "Launch line", "Message forms", "Waits", "Questions to the user", "The count
  line", "Rule edits", "News from helpers and sessions"), `plugins/agent-kit/values.json` (the default wording; the
  owner's is in his `agent-kit.json`)
- `plugins/dev-kit/skills/project-lead/` (`SKILL.md`, `pushes.md`, `push-test.md`, `restarts.md`, `discuss.md`, `design.md`,
  `interaction.md`, `pc-service-request.md`), `plugins/dev-kit/skills/manager/SKILL.md`
- `plugins/dev-kit/scripts/unchanged_line.py`, `plugins/dev-kit/scripts/self_push.py`, `plugins/dev-kit/scripts/sessions.py`,
  `plugins/dev-kit/scripts/session_mailbox.py` (printed lines)
- `plugins/agent-kit/scripts/question_count.py`, `plugins/agent-kit/hooks/mistake-form.py`,
  `plugins/agent-kit/hooks/word-caps.py`, `plugins/agent-kit/hooks/question-line.py`, `plugins/agent-kit/hooks/step-notes.py`,
  `plugins/dev-kit/hooks/lead-reply-form.py`, `plugins/rules-kit/scripts/talk.py` (they read these forms)

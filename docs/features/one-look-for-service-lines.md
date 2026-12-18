# One look for service lines

Epic: [Run a task](../epics/run-a-task.md)

## Purpose
Every fixed line an agent writes into the chat (launch, status, result, wait, closing, questions, pushes) follows one
template, so the owner reads any of them at a glance, in any session.
Why: owner, 2026-12-17: «зараз каша із форматування тексту і цих системних повідомлень ... ми дійдемо до якогось
одного вигляду».

## Rules

### Samples are shown rendered
A sample of formatted chat text is shown inside a blockquote, never a code block (agent-kit rules, "Answering").
Built 2026-12-17.

The approved design below is built (2026-12-17), except Job's own files (Job's session); the owner's global English fixed lines followed the same day after his yes.

## Acceptance criteria
- The owner sees a helper launch as one line «**Помічник:** coder · opus - виправляє варіанти (~15 хв)»; no separate
  launch and status lines.
- A helper with reasoning above medium shows «reasoning **high**»; at medium or below the word is absent.
- The Lead's session list, results, waits, «no change», closing and merge lines all start with a bold label and
  follow «who - what (time)».
- A yes/no batch with advice comes under «**Раджу погодитись:**», each reason in brackets on the next line; an open
  question comes under «**Питання:**».
- No service line uses 👆, ✅, ⚠ or ALL CAPS; a phone push follows the template without bold.
- Only an alert the owner must not miss starts with one 🚨 (Job's interview invitation and its push).

## Approved design
Approved by the owner in the talk «Discuss: Один вигляд службових рядків», 2026-12-17, point by point («так» /
«okay» to each mockup shown in chat as rendered samples). Rows marked «derived» follow from the template and were
shown, not asked one by one.
User situation: the owner glances at a chat or a phone push and must tell at once what kind of line it is, who it is
about, what happens and how long it takes; today the same kind is written several ways.
State: built 2026-12-17

### Template
`**<Мітка>:** <хто> - <що> (<час>)`: a bold Ukrainian label with the colon inside the bold, then who, a spaced
hyphen, what, and time in brackets when there is one. Parts that do not apply are left out. Small variations are
allowed as long as they keep this order and look.

### Helper launch and status merge
The launch line and the «Працює:» status line become one line:
«**Помічник:** coder · opus - виправляє варіанти (~15 хв)». Helper type short (no plugin prefix), model short.
The skill is not shown (owner's «так»). Reasoning appears only when above medium, as «reasoning **high**» (value bold, no colon),
between the model and the hyphen: «**Помічник:** reviewer · sonnet · reasoning **high** - перевіряє план (~5 хв)».
A session launch: «**Запущено:** «Discuss: Меню» · opus - обговорення меню» (owner's «так»: the label says what happened; the session name shows it is a session, not a helper). Reasoning above medium is shown the same way:
«**Запущено:** «Discuss: Меню» · opus · reasoning **high** - обговорення меню».

### Lines mapped to the template
| Now | Becomes |
|---|---|
| `**Працює:** прогін тестів (~12 хв)` | `**Працює:** <хто> - прогін тестів (~12 хв)` |
| Lead list `- працює - «M: Тести» (лишилось ~15 хв)` | `**Працює:** «M: Тести» - прогін тестів (~15 хв)` |
| Lead list `- чекає на тебе - «M: Імпорт» (...)` | `**Чекає на тебе:** «M: Імпорт» - питання про видалення` |
| news `reviewer: перевірка плану - завершено` | `**Готово:** reviewer - перевірка плану` |
| news `coder: правка хука - знайдено проблему: тест падає` | `**Проблема:** coder - правка хука, тест падає` |
| `Злито: M: Кошик` | `**Злито:** «M: Кошик» - меню в main` |
| `✅ Вирішено: запис у main дозволено` | `**Вирішено:** запис у main - дозволено` |
| `👆 Увійди в Console у вкладці Chrome` | `**Зроби:** вхід у Console - вкладка Chrome` |
| `⚠ ЧЕРЕЗ 30 СЕК БУДЕ ПЕРЕЗАВАНТАЖЕННЯ (КАСТОМНИЙ КОМПАКТ)` | `**Перезапуск:** кастомний компакт - через 30 сек` |
| `Без змін.` / `Без змін з 14:05...` | `**Без змін:** з 14:05` (no time when none) |
| `Зараз нічого не працює і нічого не чекає на тебе.` | `**Без змін:** нічого не працює і не чекає на тебе` |
| `Надіслано пуш (14:05)` | `**Пуш:** надіслано (14:05)` |
| `**Сесію закрито.**` + `Далі можна: <крок>` | `**Сесію закрито:** далі можна <крок>` |
| `Обговорення закрите, будову запускає Lead.` | `**Обговорення закрито:** будову запускає Lead` |
| `**Готово:**`, `**Помилка:**` | keep their label, follow the template after it |
| `**Чекаю на тебе:**` | `**Чекаю на тебе (3):** приймаєш мої 3 поради?`, the last line of a reply with open questions ([Session titles show open questions](session-titles-show-state.md)); without the number only in a push |
| derived: Lead title `**Статуси сесій** (14:05)`, `**Стан проєкту**` | `**Статуси сесій:** на 14:05`, `**Стан проєкту:**` |
| derived: `Чекаю на твою відповідь на 2 питання (з 14:05).` | `**Чекаю на тебе (2):** приймаєш мої 2 поради? (з 14:05)` |
| derived: Manager `Готово, Lead зіллє роботу до 14:30 і закриє цю сесію.` | `**Готово:** Lead - зіллє роботу і закриє сесію (до 14:30)` |
| derived: `Ще не злито: <причина>` | `**Не злито:** <причина>` |
| derived: `Роботу завершено` | `**Готово:** роботу завершено` |
| derived: `Відкрий сесію «Discuss: Меню» - там обговориш усе по задачі.` | `**Відкрий:** «Discuss: Меню» - там обговориш усе по задачі` |
| derived: `Від PC Service: <запит>` | `**Від PC Service:** <запит>` |
| derived: cost `~2% тижневого ліміту, оцінка` | `**Вартість:** ~2% тижневого ліміту (оцінка)` |
| derived: Discuss `План «<тема>»:` | `**План:** «<тема>»` |
| derived: Interaction `### Критерії виконані` / `### Критерії приймання не виконані` | `**Критерії виконані:**` / `**Критерії не виконані:**` |
| derived: push test `Тест пушу: напиши + ...` | `**Тест пушу:** напиши + ...` |
| fixed questions without advice (`Це все, що хотів обговорити?`, `Закриваємо?`, `Ти мав на увазі <X>?`) | under `**Питання:**` |
| block labels `**Де ми:**`, `**Що далі:**` | unchanged (already a bold label) |

No emoji and no ALL CAPS in any service line, except one 🚨 at the start of an alert the owner must not miss (a
job-interview invitation in Job). Two waiting labels stay on purpose: «Чекає на тебе:» in the Lead's
list (a session waits) and «Чекаю на тебе:» from the session itself. Time left drops the word «лишилось»: «(~15 хв)»,
a grown estimate «(~2 год: <чому>)».

### Questions
Two labels replace the question block with its «Рекомендую:» line:
- «**Раджу погодитись:**» when every item is a yes/no question whose advice is «так». Each item is the question in
  plain text; its reason goes in brackets on the next line, starting «бо»:

  > **Раджу погодитись:**
  >
  > 1. Прибрати значки 👆, ✅, ⚠ і великі літери?
  >    (бо жирна мітка вже каже, що це за рядок)

- «**Питання:**» when something must be learned from the owner and there is no advice. In a mixed list the label is
  «Питання:»; an item with advice has «(раджу так, бо ...)» on the next line, one without advice is the bare question.
- Advice «ні» is not written: the item is reworded so that «так» is the advice (as the rules already ask).
- The labels «Чому:», «Як буде:» of a rule proposal are bold. A question in a timer-started session uses the same
  blocks, then the line «так / ні» (lowercase, no ALL CAPS); the ❓❓❓ frame goes.

### Phone push
The same template without bold (the phone does not render it):
«Чекає на тебе: «M: Каталог» - питання про видалення (10 хв)».

### Other projects: Job
Reviewed 2026-12-17 on the owner's ask (full survey kept by the talk). Job takes launch, status, wait and closing lines
from agent-kit, so those follow at once. Job's own session edits Job's files after the agent-kit change lands, from this
list (owner's «так», 2026-12-17):
1. Alert block (`job-search` skill): one 🚨 at the line start, no repeats, no ALL CAPS (owner's «так»: the alarm must
   not be missed; the one emoji exception): «🚨 **Запрошення на співбесіду:** SimCorp (73) - 19.12 о 14:00» with
   «(треба підтвердити час)» on the next line; same for test task and job offer (derived).
2. Alert push and status (`scripts/reviews.py`, `.claude/dev-kit.md`): push «🚨 SimCorp - новий лист (підтвердити
   час)», repeat «🚨 Повтор: SimCorp - досі не прочитано (з 14:05)» (derived); no 🔁.
3. Shortlist closing (derived): «**Раджу погодитись:**» with «Беремо SimCorp, Ciklum?» and the reason on the next line.
4. Lesson and other named exceptions name the new labels («Питання:», «Раджу погодитись:», «**Помічник:**»).
5. Lesson labels bold (derived): «**Терміни:**», «**Абревіатури:**», «**Припустимо:**», «**Неправильно:**»,
   «**Майже правильно:**», «**Правильно:**»; the verdict's reason in brackets on the next line. Lesson content itself
   (console blocks, column notes, schemes, the 3-line lesson plan) stays Job's own form.
6. Merge the newer `learning` skill of Job's worktree `google-tech-interview` into Job's main before editing it.

### Out of scope
Session-to-session messages (`ГОТОВО - ...`, `ПРОГРЕС - ...`) and watcher lines: the owner does not read them.
Picture captions keep their own form (agent-kit rules, "Answering").

## Built in
- `plugins/agent-kit/rules.md` ("Answering": samples in a blockquote).
- `plugins/agent-kit/rules.md` (Launch line, Message forms, Waits, Questions to the user, Rule edits, News,
  Scheduled runs), `plugins/agent-kit/values.json` and the owner's `agent-kit.json` templates, dev-kit Lead forms
  (`plugins/dev-kit/skills/project-lead/` SKILL.md, pushes.md, restarts.md, discuss.md, interaction.md),
  `plugins/dev-kit/scripts/unchanged_line.py`, `self_push.py`, `sessions.py` (printed lines), hooks that check
  these forms (`mistake-form.py`, `lead-reply-form.py`, word-caps; the builder greps every hook and script for the old
  labels), `plugins/rules-kit/scripts/talk.py` (reads «Рекомендую» / «немає рекомендації»), the owner's global
  `C:/Users/korov/.claude/CLAUDE.md` (English fixed lines; through `rules-kit:edit-rules` with his yes), and the
  features that fix the old forms: `docs/features/fewer-pushes.md` ("One format"), `task-time-left.md`,
  `lead-messages-to-the-owner.md`.

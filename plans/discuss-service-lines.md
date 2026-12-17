# Discuss: one look for the service lines in chat

Status: talk started 2026-12-17 by the Lead on the owner's ask, passed from «Discuss: Вигляд сповіщень» (Zhratva).

Owner words (2026-12-17, verbatim): «Так, і нехай вказує також reasoning, якщо він вище, чим medium. Нехай lead DevKit запустить discussion стосовно цього, бо зараз каша із форматування тексту і цих системних повідомлень. Нехай мені опише, які там є варіації, види, і ми дійдемо до якогось одного вигляду.»

Context from that session: today the status line «**Працює:** ...» and the launch line «помічник: ... · модель: ...» go separately; the owner said they can merge into one short line, a bold «Помічник:» and then the helper type with an explanation, for example «**Помічник:** coder · opus - виправляє варіанти (~15 хв)»; reasoning shown only when it is above medium. His «так» there was to record such a rule in agent-kit; it is not recorded yet - this talk settles it together with the other kinds.

The talk first shows the owner every kind of service line the plugins make today (agent-kit «Launch line», «Message forms», «Waits», news line; dev-kit Lead lines such as «Злито:», «Без змін з ...», the restart line), with a real example of each, then reaches one look.

Feature file: write `docs/features/one-look-for-service-lines.md` once the talk settles what the owner gets.

## Decisions in the talk

- 2026-12-17: one common look for all service lines in chat, not only the helper line (owner's «так» to the opening guess).
- 2026-12-17: samples of formatted chat text are shown rendered in a blockquote, never in a code block (owner's «так»; added to agent-kit rules, "Answering").
- 2026-12-17: one template for every service line: bold label with colon, who, « - », what, time in brackets. Example: «**Помічник:** coder · opus - виправляє варіанти (~15 хв)»; reasoning only above medium, as «reasoning high» with no colon (owner accepted the template; he asked whether the colon-less reasoning confuses: the word itself names the field, a second colon would clash with the label).
- 2026-12-17: the reasoning value is bold, since it deserves attention: «reasoning **high**» (owner's idea; Markdown has no extra-bold).
- 2026-12-17: the Lead's list of sessions follows the same template, e.g. «**Працює:** «M: Тести» - прогін тестів (~15 хв)». Everything follows one chosen standard; small variations allowed without leaving it (owner).
- Next per owner: the other fixed forms - questions, recommendations, the rest.
- 2026-12-17: by the template, the labels «Рекомендую:», «немає рекомендації:», «Чому:», «Як буде:» are bold too (follows from the accepted template).
- 2026-12-17: questions in a timer-started (scheduled) session use the usual «**Питання:**» block, then the line «ТАК / НІ»; the ❓❓❓ frame goes (nothing reads it, checked: only values.json:52 and rules.md:381).
- 2026-12-17: the question block gets two labels. «**Раджу погодитись:**» when every item is a yes/no with my advice «так»: the items are questions with the reason inside («...бо ...?»), no separate advice line. «**Питання:**» when something must be learned from the owner and there is no advice (open questions); in a mixed list the label is «Питання:» and the advice goes in brackets by its item (owner's «okay»; replaces the «Рекомендую:» line).
- 2026-12-17: in a question item the reason goes in brackets on the next line, plain text: «1. Прибрати значки?» / «   (бо жирна мітка вже каже, що це за рядок)». In a «Питання:» block an item with advice has «(раджу так, бо ...)», one without advice is a bare question (owner's «okay»).
- 2026-12-17: no emoji and no ALL CAPS in service lines: «👆», «✅ Вирішено:», «⚠ ЧЕРЕЗ 30 СЕК...» become template lines «**Зроби:** ...», «**Вирішено:** ...», «**Перезапуск:** кастомний компакт - через 30 сек» (owner's «okay»).
- Follows from the template (shown, not asked): «Без змін.» / «Без змін з 14:05...» / «Зараз нічого не працює...» become «**Без змін:** ...»; «Надіслано пуш (14:05)» becomes «**Пуш:** надіслано (14:05)»; closing «**Сесію закрито:** далі можна ...», «**Обговорення закрито:** будову запускає Lead»; news line «**Готово:** reviewer - перевірка плану» / «**Проблема:** coder - правка хука, тест падає»; «Злито: M: Кошик» becomes «**Злито:** «M: Кошик» - ...».
- 2026-12-17: owner asked to review the lesson format of project Job (Google interview prep) now, so that Job adapts to the new standard without breaking, and improves it. Review running.
- 2026-12-17: Job's own session makes Job's changes after the shared rules update, from the list in the feature (owner's «так»). Owner wants the 🚨 alarm kept for an interview-invitation letter so he never misses it; exact form being asked.
- 2026-12-17: one 🚨 at the line start of a must-not-miss alert, no repeats, no ALL CAPS (owner's «так»).
- 2026-12-17: the helper line does not show the starting skill (owner's «так»). Session launch label: owner unsure about «Сесія:» next to «Чекає на тебе:»; asking «Запущено:».
- 2026-12-17: a session launch is «**Запущено:** «Discuss: Меню» · opus - обговорення меню» (owner's «так»).
- 2026-12-17: after the plan's «так» the owner asked to tell L: Job to restart «Discuss: Технічна співбесіда Google» so it picks up the new rules, and to do everything in Job for the new formats; ДОРУЧЕННЯ sent to L: Job (after the plugin update lands).

## Build (Manager «service-lines-build», 2026-12-17)

- agent-kit rules.md and values.json, owner's agent-kit.json: new templates (line, agree, launch, launch_session, status, news, no_change, closing, request, scheduled_answer).
- Helpers: coder on hooks and scripts (with tests), coder on dev-kit skill and doc texts.
- Owner's global CLAUDE.md (English fixed lines): asked the Lead for the owner's «так».
- Spend: estimate at the end; API: 0 USD.
- Done: built on branch c/service-lines-build; full tests pass, rule review fixed. Open: owner's global CLAUDE.md English lines (waiting for his «так» via the Lead).
- Spend: ~4% of the weekly limit, estimate; API: 0 USD.

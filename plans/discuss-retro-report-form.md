# Discuss: the form of the weekly retro report

Talk «Discuss: Шаблон звіту ретро», 2026-12-18. Feature:
[Fix agent problems in the retro](../docs/features/fix-agent-problems-in-the-retro.md).

## The owner's words (chat of the Lead, 2026-12-18, after he read the weekly report)

- 22:31: «У формування ретро потрібно додати трошки стандартизації шаблону. Зараз більш-менш воно непогано, але ще
  додай, типу, спочатку причина, потім рішення. І, типу, жирним причина, жирним рішення, і по їхні тексти.»
- 22:33, after the Lead started a build of that: «Краще запусти Disqus на шаблон ретро, хочу його обговорити.» The build
  was stopped before it changed anything.

## What he already said

Each change of the report: the cause first, then the solution, each text after its bold label. The rest of the form is open.

## Where it lives now

- The report he read: `C:/Users/korov/.claude/jobs/e173b177/tmp/retro-report.md`; a fresh one: `rules-kit report --project
  C:/Users/korov/MyRepositories/ClaudeDevKit --days 7.2 --out <scratch file>`.
- The code: `plugins/rules-kit/scripts/retro_spend.py` (the function that writes one change), the docstring of
  `plugins/rules-kit/scripts/retro.py` ("report"), `tools/tests/test_retro.py`.
- Today one change is one line: `<change>. Навіщо: <why>. Ефект: ~X% ліміту на тиждень менше. Лагодить: <effect>.`; then one
  line for the small changes and one for the price of the retro.
- Where the cause and the change are worded when recorded: the retro skill, `plugins/rules-kit/skills/retro/SKILL.md`.

## To settle with him

What he wants to change in the report beyond the cause and the solution: let him say it first.

## Said in the talk

- The cause is told simply, so that he clearly sees what the problem was. His words on «правило про прості слова
  ігнорувалось»: «Більш так просто описуй причину, щоб я чітко розумів, що там за проблематика. ... Я не розумію, про що
  ти.» A cause names what happened to him, never a rule or an inner mechanism.
- The simple form (cause: «сесії ставили тобі питання складними словами, і ти відповідав «Не зрозумів»»; solution:
  «тепер кожне нове питання спершу читає помічник і переписує простіше, якщо воно незрозуміле») got «О, так чудово, щоб
  я легенько прочитав, без отих всяких деталей».
- The report has two parts: the brief list on top; below it the same changes in the same order, described in more
  detail, for when one interests him: «я можу прогорнути вниз і глянути».
- The details are a spoiler right under each change («помістити краще під питання спойлер»), not a second list below; this
  replaces the two-part report. He thought the report is HTML; today it is a `.md` file, so it must become an HTML file.
- Checked: an item records only the change and one line of why, so a detailed text must be a new recorded field, written
  when the fix is made; older changes have none.
- The HTML sample (3 real changes, spoiler «Детальніше» under each, title per change, small changes and the price at the
  end): «Взагалі шикарно». Kept in `plans/retro-report-form-sample.html`.
- A wider idea of his, not only for the retro: «краще запихати в HTML, і там можна із картинками різні звіти робити і,
  адекватно все форматувати ... дещо можна і в текстові файли, там, де немає сенсу від HTML, але краще в HTML».
- The common rule «a file sent to the user to read is an HTML page» approved («Так, давай стандартизуємо, щоб усе, якщо
  треба файл звіта, то тільки HTML»): written in `plugins/agent-kit/rules.md`, "Reply style".
- His idea of a bracket after a change's title, not bold, with what was fixed («агент поправили, скіл якийсь
  поправили, виклик команд ... не знаю, чи буде від цього толк»).
- The bracket after a title names where the change shows (Lead, сесії «Discuss:», усі сесії); the skill, agent or command
  stands in the spoiler: «Окей, нехай так.»
- The line «Економія: ~3% ліміту на тиждень» under the solution: «Про ліміти чудово придумано.»
- The sample opens as a page on his phone too («Так обом»); the same «так» approved the common rule that the count
  line names what waits (agent-kit 0.2.35, done).

## Owner's approval

Approved 2026-12-18 in this talk; the look is `plans/retro-report-form-sample.html` («Взагалі шикарно»), with the bracket
and the «Що поправили» line added after it; where the sample and this section differ, this section wins. The HTML file rule is done (agent-kit 0.2.34); the rest is to build.

1. `rules-kit report --out <file>.html` writes one self-contained HTML page in the look of the sample (light and dark,
   phone width), never Markdown. All recorded text is HTML-escaped.
2. Each interesting change, in the order of today, numbered:
   - title: `<n>. <короткий заголовок>` bold, then ` (<у кого змінилось>)` not bold: Lead, Manager, сесії «Discuss:»,
     помічники, усі сесії are examples, the field is free text;
   - `**Причина:** <one or two short sentences>`: what happened to the owner, in plain words, no rule or inner mechanism;
   - `**Рішення:** <one short sentence>`: what is different now;
   - with a saving, `**Економія:** ~X% ліміту на тиждень.` (the figure of today's «Ефект»);
   - a closed spoiler «Детальніше» with `**Випадок:**` (the real case: date, session, the owner's words), `**Що
     змінилось:**` (the change in more detail), `**Що поправили:**` (скіл, агент, команда, хук and whose), `**Чи
     допомогло:**` (`так, перевірено 15 грудня` when the item is `worked`, by its verdict date; `ще
     перевіряється` while it is `fixed`; no such line for a `needless` removal or a `worked`
     item with no verdict date; with copies of one change on several
     items, `так` only when every copy is `worked`, with the latest date).
   «Навіщо» and «Лагодить» are gone from the page.
3. The end as today: `Ще N дрібних змін, разом ~X% ліміту.` and `Ціна ретро: ~X% ліміту.`; a report with no changes says
   `Змін немає.` The window, the offer line and what counts as interesting do not change.
4. The item file records the new texts: title, where it shows, case, details, what was fixed. `rules-kit fixed`, `change` and
   `revert` take them as options, and a new command fills or rewrites the texts of a recorded change. Old item files stay
   readable. The cause is today's `--why`, the solution today's `--change`; `--effect` stays readable in old items and is shown
   nowhere. A missing text leaves its part out: with no title the number stands alone before `**Причина:**`, with no
   bracket; no spoiler when case, details and what was fixed are all missing. The new command names the change it
   fills (an item may hold several `change:` lines) and updates every copy of it in the other sets, since the report joins
   copies by text and moment; `same_change` merges the new texts too.
5. Who writes them: the session that records the change (`rules-kit:edit-rules` step 7; `rules-kit:retro` steps 3 and 4 and
   its `deep-cost --every` line); both skills ask for the cause and the solution in the wording of point 2. When the
   retro gives an interesting change (visible, or saving at least 3%) the verdict `worked`, it checks the texts against point 2 and fills or rewrites them by
   the new command, from the item, its commit and the session of the case; a case it cannot find is left out, never
   invented. Why: the plain-words rule alone was ignored before, and a session's own edit enters the report only at that
   verdict.
6. The Lead sends the page with `SendUserFile`, `display: render` (`rules-kit:retro`, "The Lead's part").
7. Docs: the docstring of `retro.py` ("Report"), "What you see" of the feature file, the tests of the report.

Builder: this session itself, through helpers (two briefs: the script with its tests; the two skills and the docs).

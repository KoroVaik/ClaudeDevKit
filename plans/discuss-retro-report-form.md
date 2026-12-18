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
- Open: his idea of a bracket after a change's title, not bold, with what was fixed («агент поправили, скіл якийсь
  поправили, виклик команд ... не знаю, чи буде від цього толк»).

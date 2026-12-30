# Questions the owner understands without scrolling

Talk: «Discuss: Зрозумілі питання», 2026-12-30.

Owner, 2026-12-30: «Оце блок вирішує. Зараз я не розумію, до чого це питання задане. Потрібно якось це покращити.» and «Запусти саб-сесію, там
обговоримо, який буде порядок.»

## What happened

The Lead showed one open question in three messages in a row. The event behind it (the Lead hung for two minutes on a search over the whole Claude
settings folder) stood only in the first one. The question as shown:

    **Виріши:** Записати: у папці налаштувань Claude шукати лише в названій підпапці? (плагін agent-kit, пряма правка)
    (раджу так, бо повний пошук там триває надто довго)

## Owner's approval

Talked over in «Discuss: Вигляд тексту в чаті», 2026-12-30, closed the same day on his «Закривай чат» before the build: a Manager builds it from this file.

- Rejected: a line «Про що: <the event>» above the question («Погано, подумай ще, як це покращити.», passed on by the Lead).
- «виглядає ок.» to this look of a real Lead's reply (`●` is the orange dot):

      ● **1. Пошук у папці Claude:** Lead шукав файл по всій папці й завис на дві хвилини. Заборонити такий пошук усім сесіям?
      ● **2. Зайвий чат:** Lead відкрив другий чат на ту саму тему. Далі давати посилання на вже відкритий?

  So a question is a small story: the topic in bold in place of «Виріши:», what happened, then the question. One question has no number; several are
  each its own dot line, numbered through, never a list under one dot. The same full text stands each time the question is shown again.
- Gone with it (he was told): the advice line and the place where a rule will be written. A question is still worded so that «так» is the advice.
- No question mark beside the dot: he raised it and saw himself that the dot is enough; a request to act keeps its word «Зроби:».

### Grey service lines

«Давай.», 2026-12-30, to: grey lines short, with no label, the model named for Fable only. A line wider than the phone does not wrap and gets a scroll bar
(his screenshot). He was told before it: the line no longer shows whether a helper or the session itself works; a larger phone font can bring the bar
back; up to 40 characters (36 came from the measuring after); both changes go live in one build.

- no «Помічник:» or «Працює:»: the grey and the time say it runs, `Звірка питання (1 хв)`; the end keeps its word, `Готово: звірка питання`;
- only the costly model class is named (his idea): `Пошук причини збою (Fable, 9 хв)`;
- short enough for the screen. Measured 2026-12-30 (text width scaled from his screenshots; it gave the share seen on two others): of 21 real
  lines 15 were too wide, every one of them fits once reworded. At most 36 characters: 40 wide letters do not fit. What cannot be that short (a session's
  name, a link) stands in normal text, which wraps. Readers (`question_count.py`, `launch-line-once.py`, dev-kit's) must know a running line by its time.

## Settled by the session, not shown to him

He sees them on real replies once built; a no from him changes them.

- «Розкажи:» stays for a question to answer in words, so a yes/no question is told apart from it; «Зроби:» and «Чекаю на тебе (N):» stay.
- A reading check: `● **Уточнення:** ти мав на увазі <X>?`. A next-step question: `● **<Тема>:** <де ми зараз>. <крок>?`, its state in place of an event.
- A rule question: `● **<Тема>:** <що сталося>. Записати правило, що <ідея>?`. `mistake-form.py` knows it by «записати» in the dot line's question.
- What he would lose by a yes stands in the story, as does "I have no advice" when there is no basis; no line under the question.
- A bare «так» accepts every question shown, each worded so that yes is the advice (`rules.md`, the bullet on "every advice shown"; `question_count.py` counts
  the dot questions themselves as advised, save «Розкажи:» and «Зроби:»).
- Urgent: `!` after the number, `● **1!. <Тема>:**`, a lone one `● **! <Тема>:**`. The Lead's window takes the same numbered dot lines.
- Length: the story at most 15 words and the question at most 15, the topic not counted (the approved sample 1 has 16 in all).
- Grey: «Готово:», «Без змін:», «Злито:», «Перезапуск:», «Пуш:», «Дрібниця:» keep their word; only «Помічник:» and «Працює:» go. «Готово:» drops the helper's type.
  A running line always has its time in brackets; reasoning is not shown. «Запущено:» for a session is normal text and stays as it is.
  One cap, 36 characters, replaces "about 60 characters" and "the label and 5 words".
- All old forms are still read, since running sessions write them.

## When it is built

He was told: with his first message after 16:00 on 2026-12-30, when the weekly limit resets (96% at 13:10), or on «запускай». His «Закривай чат» came after:
the Lead starts it after the reset, with no new «так».

At the first look at the result ask him the one idea of the closed talk he never answered: before showing him a style, look at his screenshots first (dev-kit,
`discuss.md`). Not decided either: a Lead's reply with two topics that each open with «Готово:» is sent back by `lead-reply-form.py`.

## Where things are

- The forms: `plugins/agent-kit/rules.md` ("Questions to the user", "The count line", "Message forms"), `plugins/agent-kit/values.json` and
  the owner's `~/.claude/agent-kit.json` (labels, templates); the Lead's window: `plugins/dev-kit/skills/project-lead/SKILL.md`, "Message templates".
- Hooks that check the forms: `plugins/agent-kit/hooks/question-line.py`, `mistake-form.py`, `plugins/dev-kit/hooks/lead-reply-form.py` (`OWED_RE`, `early_texts`).
- Other readers and writers: agent-kit `scripts/question_count.py`, `hooks/word-caps.py`; dev-kit `scripts/title_count.py`, `unchanged_line.py`, `self_push.py`,
  `hooks/autostart-gate.py` (writes «Працює:»); `plugins/rules-kit/scripts/talk.py`. A running line's time also comes as `(2 год: <чому>)`, `(Fable, 9 хв)`, `(40 с)`.
- The new look of chat text, live since 2026-12-29: [chat-text-look.md](chat-text-look.md). Its talk is closed.

## Success criterion

The owner understands what a question is about from the message that shows it alone, also when it is shown again hours later.

## Built, for the first look

Three real replies of 2026-12-30 in the new look, for the Lead to show him (shortened where the new form asks; the grey last lines are added to show their look):

Lead у Zhratva, 30.12, 16:13 (дві різні справи)

> **Статуси сесій:** на 16:13
>
> - **Працює:** «M: Алергени нових обідів» - дані для нових обідів уже злиті, тепер виправляє пропуски у старих продуктах
> - **Ще працюють:** «Discuss: Назви рецептів» (~13 хв)
>
> $\color{D9A05B}{\bullet}$ **1. Нові обіди на проді:** страви готові, але без оновлення прод їх не прийме; підуть і всі накопичені зміни. Оновити прод 1 січня?
>
> $\color{D9A05B}{\bullet}$ **2. Тижневий звіт:** за тиждень у роботі сесій 4 зміни, звіт на одну сторінку. Показати?
>
> $\color{5F6875}{\small\textsf{Звірка назв рецептів (13 хв)}}$

Lead у MyLife, 30.12, 14:58 (помилка і нове правило)

> **Помилка:** я змішав в одній відповіді ремонт телефона і дивний англійський текст.
>
> **Причина:** нинішні правила мене не втримали.
>
> $\color{D9A05B}{\bullet}$ **Дивний текст у чаті:** ти побачив мої робочі нотатки англійською між відповідями. Записати правило, що сесії таких нотаток не показують?

Розмова «Gemini і Claude», 30.12, 14:55 (вибір з мінусом)

> **Так, згоден:** навіть із записаною вказівкою Gemini не впорався з «додай у список покупок».
>
> $\color{D9A05B}{\bullet}$ **1. Бічна кнопка:** з Claude фраз пам'ятати не треба, але розмови йтимуть у твій ліміт. Спробувати Claude на ній?
>
> $\color{D9A05B}{\bullet}$ **2. Вказівка в Gemini:** через неї покупки не пишуться навіть у Google Keep. Прибрати її?
>
> $\color{5F6875}{\small\textsf{Готово: перевірка фраз у Gemini}}$

After the merge, in this order:

1. `python -I -X utf8 plans/question-context-live.py` in the main checkout: puts his templates into `~/.claude/agent-kit.json` and two lines of
   `~/.claude/CLAUDE.md`; then commit in `~/.claude`. Without it his sessions keep the old question line in the new rules.
2. Show him the three replies; ask the open idea of «When it is built».
3. The script goes with this plan when it is closed.

Decided while building: the rule proposal lost its «Чому:» line, since the story now says it; «Як буде:» stays. The Lead's window has no line with the
asking session above a question. Texts over 36 characters were shortened: «Злито: <що> в main», «Перезапуск: оновлення (30 с)», «Готово: Lead зіллє роботу
(до 14:30)». A Lead's step note in the form of a running line is no longer caught, since it reads like a launch line.

Checks: every test file passes (three Watcher ones only on a second run, the first ran out of time under load), except `test_no_addon`,
a known failure of main (BACKLOG.md). The rule reviewer's findings are fixed; «Почати зараз?» in `autostart-gate.py` was passed to M: Режими економії.
Not tried: the new look on his phone.

Spend: ~0.5% of the weekly limit, estimate; API: 0 USD

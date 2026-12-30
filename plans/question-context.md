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

Talked over in «Discuss: Вигляд тексту в чаті», 2026-12-30; built there.

- Rejected: a line «Про що: <the event>» above the question («Погано, подумай ще, як це покращити.»).
- «виглядає ок.» to this look of a real Lead's reply (`●` is the orange dot):

      ● **1. Пошук у папці Claude:** Lead шукав файл по всій папці й завис на дві хвилини. Заборонити такий пошук усім сесіям?
      ● **2. Зайвий чат:** Lead відкрив другий чат на ту саму тему. Далі давати посилання на вже відкритий?

  So a question is a small story: the topic in bold in place of «Виріши:», what happened, then the question. One question has no number; several are
  each its own dot line, numbered through, never a list under one dot. The same full text stands each time the question is shown again.
- Gone with it (he was told): the advice line and the place where a rule will be written. A question is still worded so that «так» is the advice.
- No question mark beside the dot: he raised it and saw himself that the dot is enough; a request to act keeps its word «Зроби:».

### Grey service lines

«Давай.», 2026-12-30, to: grey lines short, with no label, the model named for Fable only. A line wider than the phone does not wrap and gets a scroll bar
(his screenshot).

- no «Помічник:» or «Працює:»: the grey and the time say it runs, `Звірка питання (1 хв)`; the end keeps its word, `Готово: звірка питання`;
- only the costly model class is named (his idea): `Пошук причини збою (Fable, 9 хв)`;
- short enough for the screen. Measured 2026-12-30 (text width scaled from his screenshots; it gave the share seen on two others): of 21 real
  lines 15 were too wide, every one of them fits once reworded. At most 36 characters: 40 wide letters do not fit. What cannot be that short (a session's
  name, a link) stands in normal text, which wraps. Readers (`question_count.py`, `launch-line-once.py`, dev-kit's) must know a running line by its time.

## When it is built

The weekly limit was 96% on 2026-12-30 13:10, reset at 16:00: the build waits for it, unless he says «запускай».

## Where things are

- The forms: `plugins/agent-kit/rules.md` ("Questions to the user", "The count line", "Message forms"), `plugins/agent-kit/values.json` and
  the owner's `~/.claude/agent-kit.json` (labels, templates); the Lead's window: `plugins/dev-kit/skills/project-lead/SKILL.md`, "Message templates".
- Hooks that check the forms: `plugins/agent-kit/hooks/question-line.py`, `mistake-form.py`, `plugins/dev-kit/hooks/lead-reply-form.py`.
- The new look of chat text, live since 2026-12-29: [chat-text-look.md](chat-text-look.md). Its talk «Discuss: Вигляд тексту в чаті» is still open
  and edits the same files.

## Success criterion

The owner understands what a question is about from the message that shows it alone, also when it is shown again hours later.

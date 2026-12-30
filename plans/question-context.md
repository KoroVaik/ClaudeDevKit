# Questions the owner understands without scrolling

Talk: «Discuss: Зрозумілі питання», 2026-12-30.

Owner, 2026-12-30: «Оце блок вирішує. Зараз я не розумію, до чого це питання задане. Потрібно якось це покращити.» and «Запусти саб-сесію, там
обговоримо, який буде порядок.»

## What happened

The Lead showed one open question in three messages in a row. The event behind it (the Lead hung for two minutes on a search over the whole Claude
settings folder) stood only in the first one. The question as shown:

    **Виріши:** Записати: у папці налаштувань Claude шукати лише в названій підпапці? (плагін agent-kit, пряма правка)
    (раджу так, бо повний пошук там триває надто довго)

## Proposed, not agreed

- A line «Про що: <the event the question comes from>» above each question. The Lead showed it once in its chat; he did not answer it and asked for this talk.

## Where things are

- The forms: `plugins/agent-kit/rules.md` ("Questions to the user", "The count line", "Message forms"), `plugins/agent-kit/values.json` and
  the owner's `~/.claude/agent-kit.json` (labels, templates); the Lead's window: `plugins/dev-kit/skills/project-lead/SKILL.md`, "Message templates".
- Hooks that check the forms: `plugins/agent-kit/hooks/question-line.py`, `mistake-form.py`, `plugins/dev-kit/hooks/lead-reply-form.py`.
- The new look of chat text, live since 2026-12-29: [chat-text-look.md](chat-text-look.md). Its talk «Discuss: Вигляд тексту в чаті» is still open
  and edits the same files.

## Success criterion

The owner understands what a question is about from the message that shows it alone, also when it is shown again hours later.

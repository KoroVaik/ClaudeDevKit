# Which language each session writes its chat in

Status: started 2026-12-25 by the Lead; a talk with the owner («Discuss: Мова чатів сесій»).

The owner's words, 2026-12-25, in the Lead's chat:

- With a screenshot of «(1) M: Вікна гри не вилазять наперед» (a Manager of Prishch): «Чому ця сесія була українською, хоча вона системна,
  тобто я з нею не взаємодію. І чому вона задає мені питання якісь?»
- To the Lead's proposal to write into his global rules that task sessions write their chat in English until he writes there:
  «Чому це глобальні правила, не правила DevKit?»
- To the same proposal with its home in DevKit: «Запустити сказ про ці мови, бо щось я не розумію суті логіки.» (dictated; read as «запусти Discuss»)

The goal of the talk: he understands how the language of a chat is chosen today, and decides how it should be for each kind of session. Begin with
that explanation, short and on one concrete example, before any question.

## How it is now (read 2026-12-25)

- `C:/Users/korov/.claude/CLAUDE.md`, "Reply language", calls itself the only place that sets the language of chat replies: skills, agents and project
  rules never do. The reply follows the language of his last typed message, with cases that are always Ukrainian (a decision, a verdict,
  a paragraph of more than two sentences).
- In a task session («M:», also «Retro:» and «Docs:») he usually typed nothing, and no rule names that case.
- The fixed lines («**Працює:**», «**Готово:**») come from the Ukrainian labels of `C:/Users/korov/.claude/agent-kit.json`; that file holds no English forms, his
  global rules list some.
- He looks into such chats (he found this one himself). Letters between sessions have Ukrainian kind words (`plugins/dev-kit/messages.md`).

## Open, nothing agreed

- The language of the chats he does not talk in, and what changes when he writes there.
- Where the rule lives. The Lead's opinion: DevKit, since the session kinds exist only there, plus one line in the global rules that allows it; else the two clash.
- Whether English there saves anything: not measured.

Not in this talk: that a task session asks him questions; «M: Сесії задач не питають власника» fixes it (`plans/manager-no-questions.md`).

## Owner's approval

- 2026-12-25, to «Чи має «M: Вікна гри не вилазять наперед» писати англійською, поки ти там мовчиш? (напишеш українською - відповість українською)»:
  «Так, вони зобов'язані там всередині робити роботу англійською. Бо це системні, типу як сабагенти.» So a system session (he does not talk in it)
  writes its chat in English while he is silent there; when he writes there, it answers in his language.

Said by him, not yet a rule edit: «Відповідно, глобальні правила на них взагалі не повинні впливати, бо глобальні правила – це про моє спілкування
із сесіями.» Checked: true of "Reply language" and "The owner's words"; the file's other sections (no em dash, models, another project, the PC,
the clipboard) are about the work itself and system sessions need them too.

- 2026-12-25: «Окей. Але якщо сесія тільки створилася, я там ще нічого не писав, відповідно, там не будуть діятися правила.», then «Так.» to
  «Записати: у «Discuss: Мова чатів сесій» правила спілкування діють з першого повідомлення? (так само в кожній сесії для розмови)».
  So the split is by what the session was made for. A talk session (Lead, Discuss, Design, Interaction, one he started) follows his chat rules
  from the first message; one that works alone (M, Retro, Docs) writes English until he types there. The kinds live in DevKit, one
  exception in the global rules; the other global rules hold everywhere.

## Built 2026-12-25

`plugins/dev-kit/messages.md`, "The chat of a session that works alone", with hints in the skills; the exception in the global rules. Not yet seen
in a live task session.

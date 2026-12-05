# The time in the first title of every Lead message

Status: built in «M: Час у заголовку повідомлень Lead» (2026-12-05); awaiting merge by the Lead.

Owner, 2026-12-05, L: ClaudeDevKit, after a no-change line «Без змін з 13:55...»: «Ти пишеш без змін з цього часу. Давай
дописувати до Статуси сесій ще й час в дужках, щоб я міг знайти референс до цього вказаного часу. Зрозумів ідею? Час має
дописуваться до найвищого тайтла по ідеї». The Lead asked «Записати правило: перший заголовок кожного повідомлення Lead має
час у дужках? (наприклад «**Статуси сесій** (14:05)»)»; owner: «Так».

What to build:
- dev-kit:project-lead «Message templates»: the first bold title of every Lead message in the form of those templates
  (whichever block comes first: «Статуси сесій», «Стан проєкту» or «Відкриті питання») carries the message's time in
  brackets, `HH:MM` local, e.g. «**Статуси сесій** (14:05)». Update the examples. The no-change lines and the other
  exceptions of «Message templates» stay as they are.
- The time must be the same one `dev-kit-sessions unchanged` later prints in «Без змін з HH:MM...» for that message (find
  how `unchanged` picks «the time of the Lead's last real message» and make both agree; the Lead takes the time from a
  command, never guesses).
- The Stop hook that checks the Lead's message form (it already checks the no-change line's time) also checks that the
  first title carries a time and that it is the current one, with tests.
Bump dev-kit with its release mark. Rule edits through rules-kit:edit-rules (the owner's «Так» approves the idea).
Success: tests pass; a Lead message with a wrong or missing title time is flagged by the hook; «Без змін з HH:MM» names
the time shown in the last real message's title.

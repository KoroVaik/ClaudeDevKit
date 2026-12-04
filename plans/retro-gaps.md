# What the retro misses

Status: talk started 2026-12-04 in «Discuss: Що пропускає ретро».

Owner's words (2026-12-04, L: ClaudeDevKit): «Чи звертає увагу ретро на спілкування між сесіями? Це дуже важливо, бо часто сесії переписуються надто багато між собой, коли цього можна уникнути»; then «Обговорення. Схоже ретро багато чого ігнорує».

Checked by the Lead (2026-12-04): rules-kit's retro (plugins/rules-kit/scripts/retro.py, packets.py) counts only failed SendMessage sends between sessions, not their number or need. The Lead's open question «count first how many needless messages between sessions there were in a week» was folded into this talk.

## Talk notes

- Checked 2026-12-04: the retro's signs are fixed patterns; an owner correction needs a strong word, «?», «ще раз» or a repeat of his own message (packets.py:50-58), so a calm "ні, не так" is missed. Messages from other sessions count as "other" and get no check except a failed send. The process-mistake path (`~/.claude/docs/process-mistakes.md`) catches only what the session itself noticed.
- Checked 2026-12-04: a week had about 330 sends between named sessions; a sample put the avoidable share at about 20-30% (bare acks, repeated «редактор вільний?», «main moved, pull», ПРОДОВЖУЮ pings). Owner messages in a week: about 850, about 170k characters in all.
- Owner, 2026-12-04: «Потрібно якимось чином аналізувать всі повідомлення до сесії як від інших сесій так і від юзера. Від юзера звісно найважливіше, бо там часто я перепитую і пишу що щось не так»; «Повідомлення мої зазвичай короткі, тому можна аналізувать відразу пачками»; «заставить сесії спілкуваться використовуючи строго типізовані повідомлення, щоб потім аналізувати їх простіше і також сесії отримувачі легше сприйматимуть інфу».
- Checked 2026-12-04: `plugins/dev-kit/messages.md` already sets a kind word at the start of each message (ГОТОВО, ПИТАННЯ, ВКАЗІВКА...), but the body is free text and no hook checks the form.
- Owner, 2026-12-04: on «Частоту вкінці проговорим» - his messages are read by a model in batches; how often is open till the end. On strict typed fields «хз»; then «Ок» to: keep free text, but a send with no kind word, or a bare ack, is refused.
- Owner, 2026-12-04, new idea under talk: «щоб сесії спілкувались не напряму а типу шляхом лісенерів і івентів. Тобто сесія пише у файл іншой сесії повідомлення, а та інша сесія читає його коли їй зручно. А якщо повідомлення термінове то напряму. Це щоб зменшити кількість випадків коли посеред роботи сесія отримує сповіщення і вимушена відповісти замість того щоб доробити заплановане. Найбільший виграш для лідів, де чат засмічується постійно».
- Owner, 2026-12-04: on «щоб нічого не пропустить. Бо фолс позітіви гірші», then «Ок» to: a model reads all messages between sessions in batches too, as with his; a script only counts them.
- Checked 2026-12-04: the retro runs when the Pult watcher's `rules-kit due` says so (about every 3 days) and its scan reads only what was added to each transcript since the last scan (`retro.py` lines 31, 193).

Success criterion: the owner approves a short plan of which problems the retro must start to catch (messages between sessions first), written in this file's «Owner's approval» section in builder detail.

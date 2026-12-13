# Messages between sessions through a mailbox

Epic: [Work through a project lead](../epics/work-through-a-project-lead.md)

## Purpose
At busy times about three sessions write to the Lead at once, every message starts a Lead turn and a reply, and
the chat keeps changing while the owner types; on quiet nights the hourly keep-warm ping filled the chat with
«Без змін...». Now a message that can wait lies in the receiver's mailbox until the receiver is free, the Lead
writes the owner one message per batch with only what needs him, and a quiet Lead moves by a custom compact once instead of
woken every hour.

## Rules
Why: owner, 2026-12-04, «Discuss: Скринька для повідомлень між сесіями»: «Основна проблема виникає в моменти
найбільшого навантаження ... чат вічно міняється»; the commands and their details:
[Project lead tools](../tech/project-lead.md), «Mailbox».

### Every session has a mailbox
- Every session has its own mailbox, kept by dev-kit; a sender puts a letter into it through one send command,
  never by writing the file itself. PC Service stays the phone entry point; the watcher only runs the delivery step.
- Reports and progress («ГОТОВО», «ДО ВІДОМА», «ЧЕКАЮ», «ПРОДОВЖУЮ», «ПРОГРЕС») always go to the mailbox; a «ПРОГРЕС» whose time left grew comes at once ([Time left on each running task](task-time-left.md)). A question or a «stuck» letter
  says how many minutes the sender can wait, with a short reason.
- Letters that carry the owner's own words or yes, a letter that cannot wait at all, and a letter to a session
  the watcher cannot wake go straight, as now. Why: owner, 2026-12-04, «Так» to «Твої відповіді й листи до сесій,
  які ти запустив сам, ідуть напряму, без скриньки?».
- A letter whose text passes the owner's ask (it opens with «На прохання власника:» or says he asks to pass
  something) is refused by the send command and by the message hook, which point to the direct «ДОРУЧЕННЯ». Why:
  owner, 2026-12-12: a Lead sent his defect to another Lead as a «ДО ВІДОМА» letter and it waited unread.
- A scheduled task session of the desktop app Claude cannot reach a Lead straight, so its straight letters (the
  owner's ask included) go to the mailbox marked to come at once.
- PC Service's own signals to a session wait the same way while the owner talks; a signal that needs action now (a server
  down, a session gone) goes straight.

### When a letter is read
- With no talk going on, the watcher's next round brings all of a session's letters as one message. A busy session
  takes it into the work it is doing; an idle one answers it once.
- The watcher looks at the mailboxes every 5 seconds between its rounds, so a letter that is due reaches an idle
  session within about 10 seconds.
- While the owner talks with a session, its other letters wait. They come 20 seconds after the session's reply if
  the owner says nothing; a letter that can wait only a few minutes, or whose wait runs out, comes at once.
- A «ГОТОВО» is never held by the talk: the Lead merges it as soon as it is free and writes the owner one line,
  «Злито: <session name>»; the full report and the next task's start wait until the talk ends.
- The session may read its mailbox itself at any time. The Lead reads it in every turn that answers the owner, before
  the answer: a finished task is merged at once, a letter on the talk's topic goes into the answer, the rest for the owner
  waits in its open questions (owner, 2026-12-11: a finished task waited 46 minutes while the Watcher was down).

### What the Manager's chat shows
- The Manager's last line names a time: «Готово, Lead зіллє роботу до 12:13 і закриє цю сесію.» (the report time plus
  5 minutes).
- Not merged 5 minutes after the report: the Manager writes one line with the reason, from PC Service or from the
  Lead: «Ще не злито: Лід зайнятий іншою роботою з 12:08. Новий строк - 12:18.», «Ще не злито: Лід відповідає тобі з
  12:08. Новий строк - 12:18.», «Ще не злито: Лід не відповідає з 12:08, PC Service пробує ще.», «Ще не злито: Лід не
  зливає, бо в головній копії твої незбережені зміни. Чекає на тебе.», «Ще не злито: лист у Ліда з 12:08, причина
  невідома.» A new line comes only when the reason changes.
- Why: owner, 2026-12-13, «Discuss: Чому сесії чекають у скриньці»: he saw a finished Manager while the Lead said
  nothing and could not tell what it waited for.

### What the owner sees
- After a batch the Lead writes the owner one message with only what needs him; the rest it handles silently.
- A reply the host forces with nothing new shows the time of the last real change: «Без змін з 14:05...», or
  «Чекаю на твою відповідь на N питання (з 14:05).» when a question is open ([Lead messages](lead-messages-to-the-owner.md)).
- A Lead silent 50 minutes gets one кастомний компакт (its memory cleared, it goes on from its notes; the chat stays
  the same), also while one of its Manager sessions works, and only when its conversation grew since the last one; no
  hourly ping.

### The retro
- The retro reads letters sent through the send command the same way as direct messages, and checks that a
  letter's stated wait was true.

## Acceptance criteria
- Three sessions report to a busy Lead while you write to it: the Lead reads them itself before its reply to you (or they come after it, as one message), not one by one.
- A session asks the Lead a question it can wait 10 minutes for: it reaches the Lead within those 10 minutes even if your talk goes on.
- A session sends a report while nobody talks with the Lead: it arrives within about 10 seconds.
- A Manager finishes while you talk with the Lead: the Lead merges it within about a minute and writes only «Злито: <name>».
- The Manager's last line says «до HH:MM»; still not merged 5 minutes later, its chat shows one line with the reason.
- A message that carries your words or yes reaches the Lead at once, as before.
- Claude Code forces a Lead reply and nothing changed: the reply names the time of the Lead's last real message, «Без змін з 14:05...».
- A Lead stays silent overnight while a task session works: no hourly «Без змін...»; at most one кастомний компакт.

## Measured live (2026-12-10)
Lead transcripts and the watcher log of 2026-12-08 to 12-10, all leads:
- 126 letters, none lost or held forever; 21 (17%) were held because the owner was talking.
- A held letter waited 90 s at least, about 2.5 min typically, 11.5 min at most.
- A letter sent while nobody talked waited about one watcher round (55 s typically).
- No case found where a held letter made the owner ask about what it said; the 16:55 «Interaction» ГОТОВО was not held, it waited one round.
- Failed wakes of L: ClaudeDevKit (BACKLOG) delayed some letters by 14-44 min; cause: the send tool now and then does not find that live lead (only when it is idle), cause
  inside Claude Code unknown. Stopgap since pc-kit 0.1.63: one resend after 30 s in the same round.

## Built in
- `plugins/dev-kit/scripts/session_mailbox.py`, `plugins/dev-kit/scripts/message_kinds.py`, `plugins/dev-kit/scripts/sessions.py` (`mail`, `unchanged`, `answers`)
- `plugins/dev-kit/hooks/message-form.py`, `plugins/dev-kit/hooks/lead-reply-form.py`, `plugins/dev-kit/hooks/lead-mail-inject.py` (shows the Lead its waiting letters, unread, at each owner message)
- `plugins/dev-kit/messages.md`, `plugins/dev-kit/skills/project-lead/SKILL.md`, `plugins/dev-kit/skills/manager/SKILL.md`
- `plugins/dev-kit/scripts/unchanged_line.py`
- `plugins/pc-kit/scripts/watch-servers.ps1`
- `plugins/rules-kit/scripts/retro.py`, `plugins/rules-kit/agents/message-reader.md`, `plugins/dev-kit/scripts/records/transcripts.py`
- Tests: `tools/tests/test_mailbox.py`, `test_message_form.py`, `test_lead_reply_form.py`, `test_lead_mail_inject.py`, `test_watch_servers_wake.py`, `test_retro_messages.py`, `test_records_transcripts.py`, `test_sessions.py`
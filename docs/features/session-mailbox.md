# Messages between sessions through a mailbox

Epic: [Work through a project lead](../epics/work-through-a-project-lead.md)

## Purpose
At busy times about three sessions write to the Lead at once, every message starts a Lead turn and a reply, and
the chat keeps changing while the owner types; on quiet nights the hourly keep-warm ping filled the chat with
«Без змін...». Now a message that can wait lies in the receiver's mailbox until the receiver is free, the Lead
writes the owner one message per batch with only what needs him, and a quiet Lead saves its notes once and pauses instead of being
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
- «ПРОГРЕС» letters alone wake nobody: they wait and come with the next other letter, or when the Lead reads its mailbox;
  one whose time left grew comes at once. Why: retro of 2026-12-24: each such letter woke the Lead with nothing to do.
- A quiet letter of the script that shares the PC's memory (what it closed or started) wakes nobody either: it comes with the receiver's next turn.
- With no talk going on, the watcher's next round brings all of a session's letters as one message. A busy session
  takes it into the work it is doing; an idle one answers it once.
- The watcher looks at the mailboxes every 5 seconds between its rounds, so a letter that is due reaches an idle
  session within about 10 seconds.
- While the owner talks with a session, its other letters wait. They come 20 seconds after the session's reply if
  the owner says nothing; a letter that can wait only a few minutes, or whose wait runs out, comes at once.
- A «ГОТОВО» is never held by the talk: the Lead merges it as soon as it is free and writes the owner one line,
  «Злито: <що> в main»; the full report and the next task's start wait until the talk ends.
- A «ГОТОВО» a script can accept waits aside until the script has merged the work, then comes with the result ([A script merges the plain
  cases](hand-work-to-the-project-lead.md)). When the script cannot start within 5 minutes or dies, the letter comes as it is, with the Watcher down too: at the Lead's next look.
- The session may read its mailbox itself at any time. The Lead reads it in every turn that answers the owner, before
  the answer: a finished task is merged at once, a letter on the talk's topic goes into the answer, the rest for the owner
  waits in its open questions (owner, 2026-12-11: a finished task waited 46 minutes while the Watcher was down).

### What the Manager's chat shows
- The Manager's last line names a time: «Готово: Lead зіллє роботу (до 12:13)» (in English while the owner has not
  typed there, as the lines below: [the language of a session's chat](one-look-for-service-lines.md); the time is the report time plus
  5 minutes).
- Not merged 5 minutes after the report: the Manager writes one line with the reason, from PC Service or from the
  Lead: «**Не злито:** Лід - зайнятий іншою роботою з 12:08 (новий строк 12:18)», «**Не злито:** Лід - відповідає тобі з
  12:08 (новий строк 12:18)», «**Не злито:** Лід - не відповідає, PC Service пробує ще (з 12:08)», «**Не злито:** Лід не
  зливає, бо в головній копії твої незбережені зміни. Чекає на тебе.», «**Не злито:** Лід - лист у нього, причина
  невідома (з 12:08)». A new line comes only when the reason changes.
- A merged part of a task that goes on is not called late, though its session stays open.
- Why: owner, 2026-12-13, «Discuss: Чому сесії чекають у скриньці»: he saw a finished Manager while the Lead said
  nothing and could not tell what it waited for.

### What the owner sees
- After a batch the Lead writes the owner one message with only what needs him; the rest it handles silently.
- A reply the host forces with nothing new shows the time of the last real change: a grey «Без змін: з 14:05», or
  the waiting line with its time when a question is open ([Lead messages](lead-messages-to-the-owner.md)).
- A quiet Lead gets no hourly ping; when it saves its notes and pauses instead: [The Lead keeps running](lead-keeps-running.md),
  «The Lead wakes only when needed».

Known limits: a wake of an idle Lead now and then fails because the send tool does not find that live session (cause
inside Claude Code unknown); the Watcher sends it once more after 30 seconds, and a letter may then come up to 45
minutes late.

### The retro
- The retro reads letters sent through the send command the same way as direct messages, and checks that a
  letter's stated wait was true.

## Acceptance criteria
- Three sessions report to a busy Lead while you write to it: the Lead reads them itself before its reply to you (or they come after it, as one message), not one by one.
- A session asks the Lead a question it can wait 10 minutes for: it reaches the Lead within those 10 minutes even if your talk goes on.
- A session sends a report while nobody talks with the Lead: it arrives within about 10 seconds.
- A session sends only «ПРОГРЕС» letters with no growth: the Lead sleeps on; its «ГОТОВО» brings them all in one message.
- A Manager finishes while you talk with the Lead: the Lead merges it within about a minute and writes only the «Злито: ...» line.
- The Manager's last line says «by HH:MM» («до HH:MM» once you wrote there); still not merged 5 minutes later, its chat shows one line with the reason.
- A session sends a report from any folder, its temp folder included: it reaches the receiver, or the send fails with an error, never «sent» for a lost letter.
- A message that carries your words or yes reaches the Lead at once, as before.
- Claude Code forces a Lead reply and nothing changed: the reply names the time of the Lead's last real message, a grey «Без змін: з 14:05».
- A Lead stays silent overnight while a task session works: no hourly «Без змін:»; at most one кастомний компакт.

## Built in
- `plugins/dev-kit/scripts/session_mailbox.py`, `plugins/dev-kit/scripts/message_kinds.py`, `plugins/dev-kit/scripts/sessions.py` (`mail`, `unchanged`, `answers`)
- `plugins/dev-kit/hooks/message-form.py`, `plugins/dev-kit/hooks/lead-reply-form.py`, `plugins/dev-kit/hooks/lead-mail-inject.py` (shows the Lead its waiting letters, unread, at each owner message)
- `plugins/dev-kit/messages.md`, `plugins/dev-kit/skills/project-lead/SKILL.md`, `plugins/dev-kit/skills/manager/SKILL.md`
- `plugins/dev-kit/scripts/unchanged_line.py`
- `plugins/pc-kit/scripts/watch-servers.ps1`
- `plugins/rules-kit/scripts/retro.py`, `plugins/rules-kit/agents/message-reader.md`, `plugins/dev-kit/scripts/records/transcripts.py`
- Tests: `tools/tests/test_mailbox.py`, `test_message_form.py`, `test_lead_reply_form.py`, `test_lead_mail_inject.py`, `test_watch_servers_mail.py`, `test_watch_servers_events.py`, `test_retro_messages.py`, `test_records_transcripts.py`, `test_sessions.py`

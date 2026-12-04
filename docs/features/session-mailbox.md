# Messages between sessions through a mailbox

Epic: [Work through a project lead](../epics/work-through-a-project-lead.md)

## Purpose
At busy times about three sessions write to the Lead at once, every message starts a Lead turn and a reply, and
the chat keeps changing while the owner types; on quiet nights the hourly keep-warm ping filled the chat with
«Без змін...». Now a message that can wait lies in the receiver's mailbox until the receiver is free, the Lead
writes the owner one message per batch with only what needs him, and a quiet Lead is compacted once instead of
woken every hour.

## Rules
Why: owner, 2026-12-04, «Discuss: Скринька для повідомлень між сесіями»: «Основна проблема виникає в моменти
найбільшого навантаження ... чат вічно міняється»; the agreed points and their details:
[plans/mailbox.md](../../plans/mailbox.md), «Owner's approval».

### Every session has a mailbox
- Every session has its own mailbox, kept by dev-kit; a sender puts a letter into it through one send command,
  never by writing the file itself. Pult stays the phone entry point; the watcher only runs the delivery step.
- Reports and progress («ГОТОВО», «ЧЕКАЮ», «ПРОДОВЖУЮ») always go to the mailbox. A question or a «stuck» letter
  says how many minutes the sender can wait, with a short reason.
- Letters that carry the owner's own words or yes, a letter that cannot wait at all, and a letter to a session
  the watcher cannot wake go straight, as now.
- Pult's own signals to a session wait the same way while the owner talks; a signal that needs action now (a server
  down, a session gone) goes straight.

### When a letter is read
- With no talk going on, the watcher's next round brings all of a session's letters as one message. A busy session
  takes it into the work it is doing; an idle one answers it once.
- While the owner talks with a session, its other letters wait. They come 2 minutes after the session's reply if
  the owner says nothing; a letter that can wait only a few minutes, or whose wait runs out, comes at once.
- The session may read its mailbox itself at any time: when it sees the talk is over or a letter belongs to the talk.

### What the owner sees
- After a batch the Lead writes the owner one message with only what needs him; the rest it handles silently.
- A reply the host forces with nothing new shows the time of the last real change: «Без змін з 14:05...», or
  «Без змін з 14:05.» with the open question line under it, as before.
- A Lead silent 50 minutes gets one кастомний компакт (its memory cleared, it goes on from its notes; the chat stays
  the same), also while one of its Manager sessions works, and only when its conversation grew since the last one; no
  hourly ping.

### The retro
- The retro reads letters sent through the send command the same way as direct messages, and checks that a
  letter's stated wait was true.

## Acceptance criteria
- Claude Code forces a Lead reply and nothing changed: the reply names the time of the Lead's last real message, «Без змін з 14:05...».
- A Lead stays silent overnight while a task session works: no hourly «Без змін...»; at most one кастомний компакт.

## Built in
- `plugins/dev-kit/scripts/unchanged_line.py`, `plugins/dev-kit/scripts/sessions.py` (`unchanged`)
- `plugins/dev-kit/hooks/lead-reply-form.py`, `tools/tests/test_lead_reply_form.py`
- `plugins/dev-kit/skills/project-lead/SKILL.md`
- `plugins/pult/scripts/watch-servers.ps1`, `tools/tests/test_watch_servers_wake.py`

## Open
- The mailbox itself (plans/mailbox.md, «Owner's approval» points 1-6 and 9) is not built yet.

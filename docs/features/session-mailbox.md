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
- Every session (a Lead, a Manager, a «Discuss:» session) has its own mailbox; a sender puts a letter into the
  receiver's mailbox through one send command, never by writing the file itself.
- Each letter says how long the sender can wait for it to be read, with a short reason.
- Only a letter that cannot wait at all goes straight to the receiver as a message, as now.

### When a letter is read
- A busy receiver sees, at the end of each turn, a short list of its letters: from whom, a few words of topic,
  how long each can wait. It reads at once the letters of its current talk, or all of them when the talk is over.
- While the owner talks with the Lead, other letters wait. They are read for sure 2 minutes after the Lead's
  reply if the owner says nothing, or earlier when the Lead sees the talk is over.
- Pult's watcher reads the letters' waits; when a letter's time is nearly up, it tells the receiver at once that an
  urgent letter waits.
- An idle receiver with no talk going on gets its letters at once, in one batch.

### What the owner sees
- After a batch the Lead writes the owner one message with only what needs him; the rest it handles silently.
- A reply the host forces with nothing new shows the time of the last real change: «Без змін з 14:05...», or
  «Без змін з 14:05.» with the open question line under it, as before.
- A Lead silent 50 minutes gets one кастомний компакт (its memory cleared, it goes on from its notes; the chat stays
  the same), also while one of its Manager sessions works; no hourly ping.

### The retro
- The retro reads letters sent through the send command the same way as direct messages, and checks that a
  letter's stated wait was true.

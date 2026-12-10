# Live check of the session mailbox

Status: started 2026-12-10 by the Lead (top BACKLOG.md item).

## Item

«Check live: a real batch delivered to a Lead by the watcher, and how often the owner's typing is caught as a talk.»
[Session mailbox](../docs/features/session-mailbox.md)

## Known from 2026-12-09/10 (L: ClaudeDevKit)

Real batches reached L: ClaudeDevKit as «[EVT-...] Watcher: Mailbox: N letter(s)» messages many times (L: ClaudeDevKit
transcript, session d5dd1f2e-d576-4737-bc8a-1e700ce6c409). One case: «Interaction: Перевірка кастомного компакту» wrote
ГОТОВО at 16:55 on 2026-12-10 and the owner asked why the session was not closed at about 16:56, before the letter came.

## Success criterion

From the watcher log (C:/Users/korov/.claude/pc-kit/logs/servers.log), the mailbox store and the Lead transcripts of the
last days (all leads), measure: how many letters were held because the owner was talking, how long they waited, and
whether any held letter made the owner ask about something the Lead already knew of. Record the numbers in the feature
file; tick the BACKLOG item. A defect found goes to BACKLOG.md as its own item (fix it here only if small). Read-only
except docs; no owner involvement.

## Spend line

Spend: ~1% of the weekly limit, estimate; API: 0 USD

## Result
Done 2026-12-10: numbers in the feature file; wake failure filed in BACKLOG.md.

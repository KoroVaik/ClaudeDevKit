# Live checks the records can already answer

Task «M: Перевірки за записами», 2026-12-18. Items of [the backlog](../BACKLOG.md) that wait for a live look and may
already have one in the logs, the transcripts or the store of records. Read only, no owner, no test sessions.

## Items

1. A real «Design:» session gives two messages per item, each with its picture, and the hook sends back no good reply
   (Zhratva, transcript `235505e5`).
2. The stated wait is within about 2 times of the real one on a few new waits in Zhratva ([plan](wait-estimates.md), point 5).
3. The mailbox: a `ГОТОВО` sent while the owner talks with a Lead is merged within about a minute, with one line in that
   chat; the three open doubts of that item.
4. `(M)` on a session the owner opened himself, and `(!?)` after a dead process: `~/.claude/pc-kit/logs/servers.log`,
   lines `TITLE`.
5. A session that changed its kind (Discuss to Design or back), if one happened.
6. A button question answered from the phone: its count in the title, set and cleared.
7. PC Service's first built-in auto compact (`compact_boundary`, `"trigger":"auto"`) and that its phone entry stayed.

## Wanted

- Per item: seen and works, seen and broken, or not happened yet; with the source (file, time).
- Works: the item leaves BACKLOG.md and the feature file keeps no «not tested live» note about it. Broken: the item
  becomes a defect with what was seen; a fix of a few lines is made here, a larger one is left for the Lead. Not happened
  yet: the item stays as it is.
- Other projects' files are only read.

## Success criterion

Each of the seven has one of the three verdicts with its source.

## Limit

The reading of long transcripts goes to cheap helpers (sonnet or haiku), one per item at most.

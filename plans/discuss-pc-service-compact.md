# Discuss: PC Service stopped with «Autocompact is thrashing»

Talk «Discuss: PC Service впав на компакті», 2026-12-18. Features: [Catch wasted work](../docs/features/catch-wasted-work.md)
(PC Service is never moved), [Start leads at logon and heal them](../docs/features/start-leads-at-logon-and-heal-them.md).

## The owner's words (chat of the Lead, 2026-12-18 23:15, with a phone screenshot of the error)

«Критична помилка. Розбирайся, запускай Discussion, будемо думати, як це хендлить.»

## What the Lead found (checked, read-only)

Transcript `C:/Users/korov/.claude/projects/C--Users-korov/7966c247-5da3-505e-9f88-279448e31671.jsonl`, lines 1243-1397.

- The cause is our own setting: the server of PC Service starts with `CLAUDE_CODE_AUTO_COMPACT_WINDOW=100000`
  (`plugins/pc-kit/scripts/start-servers.ps1:354`, `$HubCompactWindow`), so it compacts near 90-100 thousand tokens. Right
  after a compact the session already holds 87-99 thousand (lines 1292, 1341, 1391): the system prompt, tools, the lists of
  skills and agents, the owner's rules and agent-kit's rules. One small tool call fills it again.
- It is no big file: the two outputs before the stop were 12 and 17 KB. Claude Code compacted three times in a row
  (23:14:02, 23:14:26, 23:14:52) and gave up with the error.
- The first work after a long idle time did it, so it will happen at every next message until the setting changes. The backlog
  item "Watch PC Service's first built-in auto compact" was this very check: it failed.
- The work lost: the watcher's `HANDOFF-FAILED L: Zhratva` at 23:13, which PC Service had to push to the owner's phone. The
  watcher itself brought L: Zhratva back at 23:13:44 (up at 23:14:51), as a fresh session.
- PC Service is the emergency entry from the phone when a Lead is down, so this error at a bad moment leaves him without it.

Not checked: whether PC Service answers a new message now; how the starting size splits between its parts; what starting size
it had when 100000 was chosen (2026-12-13).

## To settle with him

- The fix of the setting: a larger limit (what it costs per wake), a smaller start (fewer rules, skills and connected
  services for this one session), or both. The limit should follow the measured starting size, not a fixed number.
- What happens when a session stops with this error or another one of Claude's: who notices (the watcher), what it does by
  itself (a clean start), and what he sees. Any session, not only PC Service.
- What becomes of the message that was being handled: a lost push must reach him another way.
- Whether a quick stopgap goes in before the full fix (a larger limit and a restart of PC Service's server only).

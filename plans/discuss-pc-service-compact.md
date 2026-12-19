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

## Checked in the talk (read-only, 2026-12-18)

- A fresh or just compacted PC Service holds about 87 thousand tokens: about 52 thousand are Claude Code's own system prompt and
  tool definitions (read from cache), about 35 thousand are the lists of skills, agents and connected services, agent-kit's rules,
  the owner's rules and the compact's summary. On 2026-11-16 its first call already held 86 thousand, so 100000 never fitted.
- The third compact started at 89.8 thousand tokens, so the limit of 100000 acts near there: 2-3 thousand of free room.
- Trimming only our part cannot fix it: the 52 thousand stay.
- Cost of a larger limit: PC Service wakes rarely (13 active days from 2026-11-16 to 2026-12-18). With 200000 a wake after a long
  idle time reads at most about twice as much as now; before 2026-12-13 it ran up to 410 thousand with no such error.
- Nothing arrived after the error (23:14:53), so whether it answers now is still not known. The process is up and idle.
- The watcher logged the lost message as taken (WAKE-TAKEN): it checks delivery only, not that the session acted on it. It knows
  the usage-limit stop, not this one (`apiError: autocompact_thrashing`); no other session's transcript holds this error.
- `stop-servers.ps1` run whole also stops every lead. Only PC Service: `stop-servers.ps1 -TargetPid <pid of its server>` (a
  graceful Ctrl-C), then `start-servers.ps1 -Only "PC Service"` from the main checkout, once the new number is in main.
- Errors other than the usage limit, recounted 2026-12-19 by the date of each entry: 1 in the last 30 days (this one). From
  2026-09-08 to 2026-12-18 there were 15: sign-in refused 6, a picture 5 (Claude Code went on by itself within 6 seconds, so no
  stop), connection lost 2 (one went on by itself), safeguards 1, this one 1. The first count, «about 16 a month», was wrong: it
  filtered by the date of the file, not of the entry. The watcher notices only the usage limit.

## Owner's approval

(The talk goes on; points are added as he agrees.)

1. Owner «Так.», 2026-12-18: PC Service's limit is 200000 tokens for good (not a stopgap), and only its server is restarted.
   Built on this branch: `$HubCompactWindow` in `start-servers.ps1`, a floor in its test, docs and Claude facts. The old number
   was chosen by mistake: 50 thousand is the growth after which other sessions move, while this limit counts the start too.
2. Owner «Так.», 2026-12-18: a session never writes a helper's report itself before it arrives (agent-kit `rules.md`, "News from
   helpers and sessions"). Built on this branch.

Live since 2026-12-18: merged into main, PC Service's server restarted alone, the same session came back.

3. Owner «Ок», 2026-12-19, and again «Так.» the same day with the corrected number (1 stop in the last month, about 9 in three): when any session stops on a Claude error, the watcher first sends it a message again by itself; when
   that does not help, it tells him on the phone. For the builders:
   - Any session: every live one in the session list (a pid and a session id), PC Service (`Find-ServiceAgent`) and the sessions
     he started himself included, the watcher's own one-shot senders left out. This is a separate set built from `$agents`:
     `$liveSessions` stays as it is, the size check uses it too. A session with no name, or whose name more than one live session
     has, gets no message, only the push.
   - A stop: the last entry of the transcript (side chains, meta notes and helper reports skipped, as `usage_limit` in
     `sessions.py` does) is an error notice (`isApiErrorMessage`) that is not the usage limit; the limit keeps its own path.
     The key of a stop is the notice's uuid or time, as there.
   - The message goes out 2 minutes after the stop, so one he is looking at and answers himself gets none. It says which error cut
     the turn and asks to finish what was cut, or to answer with the usual status when nothing was left. One message per stop.
   - Helped: the turn that the message (or the owner) started ended without an error notice. The watcher's own message, steps and
     tool results inside that turn prove nothing. Not helped: that turn ended with an error again, the message was not taken, or no
     reply started within the usual confirm time while the session list shows the session idle. Then one phone push, «<сесія>
     зупинилась з помилкою: <помилка кількома словами>», under 200 characters, through another session than the stopped one. An
     error that ends that turn is the same stop, so there is never a loop of messages: the count starts afresh only after a turn
     that ended without an error.
   - Every error gets the one message first; a refused sign-in or a safeguards stop, which a message cannot cure, ends in the
     push. When no session can push, it is kept and tried again as today, dropped when the session went on, and several waiting
     stops go out as one push.
   - The stops already handled are kept in the watcher's state file, so a restart of the watcher sends nothing twice. A stop older
     than an hour when first seen is only marked as handled, so the first run wakes nothing old.
   - Pattern to follow: `Invoke-LimitCheck` / `Invoke-LimitResume` in `watch-servers.ps1` and `sessions.py limited`.
4. Owner «Ок», 2026-12-19: when a session stopped and did not send a push it was asked for, another session sends it. For the
   builders:
   - Today a push request counts as done once its id is in the relay's transcript (`Test-WakeTaken`). It now counts as done
     only when a `PushNotification` call whose text is the request's text (`$Item.Text`) stands after that id and has a result.
     Any result counts, also a push the app held back because he sits at the screen.
   - No such call and the relay's turn ended (an error or a plain end): the request goes to another session by the existing choice
     (`RelayFailed` in `Get-PushRelay`). A relay that has the id and is still working is waited for, at most `$PhoneRetrySec`;
     the 120-second resend of `Send-PhoneItem` applies only while the id is not in its transcript.
   - When the stopped relay then gets the message of point 3, that message says not to send this push: another session does.
   - An event message to PC Service (the lost L: Zhratva one) is kept until its turn on it ends. Only a turn ended by an error
     counts as lost: the watcher waits for the outcome of point 3, then, if no `PushNotification` call was made after the event's
     id, sends the event lines to the phone through another session, as `WAKE-FALLBACK`. A plain end is no loss: PC Service may
     rightly decide not to push.

5. Owner «Так.», 2026-12-19: a count over a period goes by the date of the records, not of the file (agent-kit `rules.md`,
   "Verify before you claim"). Built on this branch.

Built on this branch, 2026-12-19: points 3 and 4 (pc-kit 0.1.98, dev-kit 0.1.307), point 5 (agent-kit 0.2.41).

Who builds: this session (two briefs: `sessions.py` with its tests, `watch-servers.ps1` with its tests; then docs).

# Logging into a database and lead wake-ups every 2 hours (discussion)

Status: wakes part approved (2026-11-30), to build; logging part deferred to its own discussion after the weekly limit resets.

## Owner's words (2026-11-30, via Pult)

«Скажи ліду дев кіт що потрі но буде зробить адекватне логування в якусь БД чи типу того, щоб збір інфи був легким з любими параметрами.

Також скажи що ттеба обговорить активацію дідів кожні 2 години»

Owner, 2026-11-30, to the Lead: «Давай в одній сесії все.» (both topics in one discussion)

## Links

- plans/limit-spend.md (MOVE idle asks, keep-warm, points 10-13)
- BACKLOG.md «MOVE idle never moves L: Zhratva» (asks every ~2 h with no move)
- plans/wake-check.md, plans/lead-idle-state.md, docs/findings/idle-wake-cost.md
- plans/limit-tracking.md, plans/limit-usage-stats.md (what spend data is logged now)

## Success criterion

The owner says «так» to a short plan that covers both topics: (1) what data goes into one queryable store and how he or an agent asks it questions; (2) whether and when Pult wakes idle leads, with the cost of each wake. Or, for a topic he drops, «Закриваємо обговорення?».

## Agreed so far (discussion, not yet the approval)

- Purpose kept (owner): the watchdog (`watch-servers.ps1`, not the Pult session; the owner calls it «вотчдог», never «спостерігач Pult») compresses an idle session while its cache is warm, so a later cold wake is cheap; after that it does not touch it until an event or an owner message.
- Checked: today the watchdog re-asks the already fresh session every ~2 h (L: Prishch moved 09:26, asked again 11:20, 13:12 on 2026-11-30, servers.log MOVE-ASKED), and a fresh Lead starts at about 120k tokens (servers.log SIZE).
- Owner, «Ну окей»: move only when the session grew by at least 50k tokens over its size right after its start (a flat 100k floor would never skip, since a fresh Lead is ~120k).
- Owner, «Так»: the same 50k-growth rule for Managers and «Discuss:» sessions (Pult stays out of moves).
- Owner, «Звичайно треба все виправить»: find and fix why a move does not happen after the ask (L: Zhratva since 03:44, M: «Чистка завершених планів» after its one move at 2026-11-29 21:57: MOVE-ASKED with no MOVE / HANDOFF-CLEAR; BACKLOG «MOVE idle never moves L: Zhratva»).
- Owner, «Додай в план»: Pult gets compressed by the same 50k-growth rule too, once the builder confirms on a throwaway Remote Control session (not the real Pult) that clearing its conversation keeps the phone link; if it does not, Pult stays out and the owner is told why. Today Pult is left out only because this was never checked (plans/limit-spend.md, Lead, 2026-11-27).

## Owner's approval

Owner, 2026-11-30, «Так» to the short plan «Будження і стиснення сесій» in «Discuss: Логування і будження лідів». Owner's words before it: «Дай ліду команду фіксити те що обговтрили і нехай стартує діскас логування коли ліміти поновляться. Цю закриваєм».

Scope: the idle move (`MOVE idle`) of the watchdog, `plugins/pult/scripts/watch-servers.ps1` (the owner calls it «вотчдог»; never «спостерігач Pult» in chat). Logging into a database is NOT built here (point 5).

1. One move per growth, not per idle hour. The purpose stays (owner): compress an idle session while its prompt cache is warm, so a later cold wake is cheap; after that, leave it alone until an event wake or an owner message. Today the ask repeats every ~2 h on the already fresh session (L: Prishch, 2026-11-30: moved 09:26, asked 11:20, 13:12, each with HANDOFF-CLEAR), because `MoveAsked` re-arms after `$MoveWorkAfterSec` = 600 s of the fresh session's own turns and 50 more idle minutes (`watch-servers.ps1:380-382`, `Test-MoveAskDue`). New rule: the watchdog sends the move ask only when the session's context (the SIZE value the watchdog already logs) is at least 50k tokens above its size right after its last start or move (its baseline). Keep the 50-minute idle trigger and the safe-point / refuse route as they are. A fresh Lead starts at about 120k tokens (servers.log SIZE, L: Prishch 120846, L: ClaudeDevKit 119062), so a flat floor (the owner's first idea of 100k) would never skip; the baseline must be per session. The builder decides where the baseline is stored (wake-state.json next to `MoveAsked` is the natural place) and records the first SIZE after a start/move as it.
2. Same rule for every moved kind: Leads (the HANDOFF-CLEAR route, around `watch-servers.ps1:1900-1930`) and Managers and «Discuss:» sessions (`Invoke-TaskMove`, around `watch-servers.ps1:2030-2085`, and `Invoke-TaskMoveAsks`).
3. Fix why a move does not happen after the ask: L: Zhratva (job 9d8a1c43) gets MOVE-ASKED every ~2 h since 2026-11-30 03:44 with no MOVE / HANDOFF-CLEAR (BACKLOG «MOVE idle never moves L: Zhratva»: `handoff status` prints `none` right after `handoff save --go`); M: «Чистка завершених планів» (92c722d7) moved once (2026-11-29 21:57, MOVE line) and since then gets MOVE-ASKED every ~2 h with no move (cause not checked; a guess to check first: the session id changed by the move and the rekey / handoff record no longer matches what the watchdog looks up). Find the cause in code, fix it, close the BACKLOG entry.
4. Pult (the hub, a Remote Control server session) is moved by the same rule only if the builder confirms on a throwaway Remote Control session (never the real Pult) that clearing its conversation and loading a handoff keeps the phone link. If the link is lost, Pult stays out of moves and the Lead tells the owner why in one line. Today it is left out only because this was never checked (plans/limit-spend.md, Lead, 2026-11-27).
5. Logging into one queryable store (the owner's first topic: «адекватне логування в якусь БД ... щоб збір інфи був легким з любими параметрами») was not discussed. The Lead starts a separate «Discuss:» session on it after the weekly limit resets (Wed 2026-12-02 16:00). Facts for it (helper sweep, 2026-11-30): no database exists; records are spread over servers.log (text, rotated at 1 MB, one old copy), spend-kit usage-log.jsonl, weekly.jsonl, api-calls.jsonl (also an old path in ~/.claude/dev-kit), experiments.jsonl, refusals.jsonl, rules-kit done.jsonl; the scripts are Python (sqlite3 in the standard library) and the watchdog is PowerShell calling Python helpers.

Owner-facing words: say «сесія лишається та сама, її розмова очищується» about a move, not «запускає сесію заново».

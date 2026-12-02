# Logging into a database and lead wake-ups every 2 hours (discussion)

Status: wakes part built (2026-11-30, points 1-4); logging part deferred to its own discussion after the weekly limit resets.

## Owner's words (2026-11-30, via Pult)

«Скажи ліду дев кіт що потрі но буде зробить адекватне логування в якусь БД чи типу того, щоб збір інфи був легким з любими параметрами.

Також скажи що ттеба обговорить активацію дідів кожні 2 години»

Owner, 2026-11-30, to the Lead: «Давай в одній сесії все.» (both topics in one discussion)

## Links

- docs/features/catch-wasted-work.md (MOVE idle asks)
- BACKLOG.md «MOVE idle never moves L: Zhratva» (asks every ~2 h with no move)
- docs/features/lead-keeps-running.md, docs/features/lead-messages-to-the-owner.md, docs/findings/idle-wake-cost.md
- docs/features/limit-usage-stats.md (what spend data is logged now)

## Success criterion

The owner says «так» to a short plan that covers both topics: (1) what data goes into one queryable store and how he or an agent asks it questions; (2) whether and when Pult wakes idle leads, with the cost of each wake. Or, for a topic he drops, «Закриваємо обговорення?».

## Agreed so far (discussion, not yet the approval)

- Purpose kept (owner): the watchdog (`watch-servers.ps1`, not the Pult session; the owner calls it «вотчдог», never «спостерігач Pult») compresses an idle session while its cache is warm, so a later cold wake is cheap; after that it does not touch it until an event or an owner message.
- Checked: today the watchdog re-asks the already fresh session every ~2 h (L: Prishch moved 09:26, asked again 11:20, 13:12 on 2026-11-30, servers.log MOVE-ASKED), and a fresh Lead starts at about 120k tokens (servers.log SIZE).
- Owner, «Ну окей»: move only when the session grew by at least 50k tokens over its size right after its start (a flat 100k floor would never skip, since a fresh Lead is ~120k).
- Owner, «Так»: the same 50k-growth rule for Managers and «Discuss:» sessions (Pult stays out of moves).
- Owner, «Звичайно треба все виправить»: find and fix why a move does not happen after the ask (L: Zhratva since 03:44, M: «Чистка завершених планів» after its one move at 2026-11-29 21:57: MOVE-ASKED with no MOVE / HANDOFF-CLEAR; BACKLOG «MOVE idle never moves L: Zhratva»).
- Owner, «Додай в план»: Pult gets compressed by the same 50k-growth rule too, once the builder confirms on a throwaway Remote Control session (not the real Pult) that clearing its conversation keeps the phone link; if it does not, Pult stays out and the owner is told why. Today Pult is left out only because this was never checked (docs/features/catch-wasted-work.md, Lead, 2026-11-27).

## Owner's approval

Owner, 2026-11-30, «Так» to the short plan «Будження і стиснення сесій» in «Discuss: Логування і будження лідів». Owner's words before it: «Дай ліду команду фіксити те що обговтрили і нехай стартує діскас логування коли ліміти поновляться. Цю закриваєм».

Scope: the idle move (`MOVE idle`) of the watchdog, `plugins/pult/scripts/watch-servers.ps1` (the owner calls it «вотчдог»; never «спостерігач Pult» in chat). Logging into a database is NOT built here (point 5).

1. One move per growth, not per idle hour. The purpose stays (owner): compress an idle session while its prompt cache is warm, so a later cold wake is cheap; after that, leave it alone until an event wake or an owner message. Today the ask repeats every ~2 h on the already fresh session (L: Prishch, 2026-11-30: moved 09:26, asked 11:20, 13:12, each with HANDOFF-CLEAR), because `MoveAsked` re-arms after `$MoveWorkAfterSec` = 600 s of the fresh session's own turns and 50 more idle minutes (`watch-servers.ps1:380-382`, `Test-MoveAskDue`). New rule: the watchdog sends the move ask only when the session's context (the SIZE value the watchdog already logs) is at least 50k tokens above its size right after its last start or move (its baseline). Keep the 50-minute idle trigger and the safe-point / refuse route as they are. A fresh Lead starts at about 120k tokens (servers.log SIZE, L: Prishch 120846, L: ClaudeDevKit 119062), so a flat floor (the owner's first idea of 100k) would never skip; the baseline must be per session. The builder decides where the baseline is stored (wake-state.json next to `MoveAsked` is the natural place) and records the first SIZE after a start/move as it.
2. Same rule for every moved kind: Leads (the HANDOFF-CLEAR route, around `watch-servers.ps1:1900-1930`) and Managers and «Discuss:» sessions (`Invoke-TaskMove`, around `watch-servers.ps1:2030-2085`, and `Invoke-TaskMoveAsks`).
3. Fix why a move does not happen after the ask: L: Zhratva (job 9d8a1c43) gets MOVE-ASKED every ~2 h since 2026-11-30 03:44 with no MOVE / HANDOFF-CLEAR (BACKLOG «MOVE idle never moves L: Zhratva»: `handoff status` prints `none` right after `handoff save --go`); M: «Чистка завершених планів» (92c722d7) moved once (2026-11-29 21:57, MOVE line) and since then gets MOVE-ASKED every ~2 h with no move (cause not checked; a guess to check first: the session id changed by the move and the rekey / handoff record no longer matches what the watchdog looks up). Find the cause in code, fix it, close the BACKLOG entry.
4. Pult (the hub, a Remote Control server session) is moved by the same rule only if the builder confirms on a throwaway Remote Control session (never the real Pult) that clearing its conversation and loading a handoff keeps the phone link. If the link is lost, Pult stays out of moves and the Lead tells the owner why in one line. Today it is left out only because this was never checked (docs/features/catch-wasted-work.md, Lead, 2026-11-27).
5. Logging into one queryable store (the owner's first topic: «адекватне логування в якусь БД ... щоб збір інфи був легким з любими параметрами») was not discussed. The Lead starts a separate «Discuss:» session on it after the weekly limit resets (Wed 2026-12-02 16:00). Facts for it (helper sweep, 2026-11-30): no database exists; records are spread over servers.log (text, rotated at 1 MB, one old copy), spend-kit usage-log.jsonl, weekly.jsonl, api-calls.jsonl (also an old path in ~/.claude/dev-kit), experiments.jsonl, refusals.jsonl, rules-kit done.jsonl; the scripts are Python (sqlite3 in the standard library) and the watchdog is PowerShell calling Python helpers.

Owner-facing words: say «сесія лишається та сама, її розмова очищується» about a move, not «запускає сесію заново».

## Built (2026-11-30)

- Points 1-2: the watchdog asks a Lead, Manager or «Discuss:» session to move only when its context is at least 50k
  tokens above its baseline (`$MoveGrowTokens`, `Test-MoveGrown`). Baseline: wake-state.json `MoveBase`, session id ->
  the first size the per-round size check sees while the session is idle (logged `MOVE-BASE <name> <id> <tokens>`).
  Not the first size at all: a fresh Lead's first SIZE can be mid-start-turn, below its ~120k end, which would re-arm
  the old loop. A /clear move gives a new session id, so a new baseline; ids no longer live are dropped. The size check
  now runs before the move asks in the round. `Test-MoveAskDue` stays (a refusal is not asked again without new work).
  Known limit: a session first seen idle after a long working start (or live when this lands) takes that size as its
  baseline, so its first move waits for 50k more.
- Point 3, cause checked: both sessions ran `dev-kit-sessions handoff save --go` from inside `~/.claude/handoffs/...`
  (they `cd` there to write the handoff file). `--project` defaults to the cwd, a git repo `~/.claude`, so the marker
  went to `~/.claude/dev-kit/.claude-64e052d4e6/` (handoff.json of L: Zhratva, 11:36; handoff-54cde1f3-....json of
  M: «Чистка завершених планів», 13:33), where the watchdog never looks. Fix: `sessions.py handoff save|go|request|refuse`
  refuse (exit 1, says to run from the project or pass `--project`) when the folder is the Claude folder or inside it;
  the watchdog's MOVE idle line now carries `--project "<lead folder | task worktree>"`. BACKLOG entry removed.
  Separate, not fixed here: some ask deliveries to «M: Чистка завершених планів» fail because the sender mistypes or
  mis-decodes the Cyrillic name (servers.log WAKE-FAILED 2026-11-30 05:33-11:35).
- Point 4: not possible today. Pult is a `claude remote-control` server session, not a `--bg` job: the CLI has no
  route to clear its conversation from outside (`claude remote-control --help`: only `--continue` / `--session-id`
  reattach the same conversation; a start without them makes a new session, a new phone link). The `/clear` resume
  that keeps the link (claude-facts.md) exists only for `--bg` jobs. So no throwaway test could pass; Pult stays out
  of moves.

Spend: ~0.5% of the weekly limit, estimate; API: 0 USD

# Logging into one queryable store (discussion)

Status: built (2026-12-02), see docs/tech/record-store.md.
Spend: ~3.8% of the weekly limit, estimate; API: 0 USD

## Owner's words

2026-11-30, via Pult: «Скажи ліду дев кіт що потрі но буде зробить адекватне логування в якусь БД чи типу того, щоб збір інфи був легким з любими параметрами.»
2026-11-30, «Discuss: Логування і будження лідів»: «нехай стартує діскас логування коли ліміти поновляться»

## Links

- plans/logging-and-wakes.md «Owner's approval», point 5 (facts from a helper sweep: which logs exist today and where)
- docs/features/limit-usage-stats.md, docs/features/log-and-reconcile-api-spend.md

## Success criterion

The owner says «так» to a short plan: what data goes into the store, who writes it, and how he or an agent asks it questions with any filters. Or «Закриваємо обговорення?» if he drops it.

## Agreed so far (discussion, not yet the approval)

- Owner, 2026-12-02, «Так. Поминен бути зручний механізм для отримання інфи, а не постійне збираня інфи по частинам», to the guess: one store on this PC with all records (sessions, limits, spend, watchdog events) of all projects; he asks in plain words, a Lead or Pult answers from it by any project, session, time or event; no new screen. His stress: one convenient way to get info, not collecting it in parts each time.
- Owner, 2026-12-02, «Так обом»: every session takes info from the store (the retro too), not only Lead and Pult; when the store has no answer, the session at once records the gap in the work list (e.g. «не видно, хто розбудив Lead»).
- Told on his question «Де житиме ця база?»: one local file under `~/.claude`, outside any repository, no server, not on the internet, no backup of its own.
- Owner, 2026-12-02, «Окей» to three questions written in full: no conversation texts, only facts and a pointer to the conversation; kept forever; a copy once a week on this PC.
- Owner, 2026-12-02, «Звичайно і запусти саба щоб дослідив що ми можливо пропускаємо», to the question whether all spend data except texts is recorded (reasoning tokens, work time, skill, helper, cache kind, size of tool results).
- Owner, 2026-12-02, «Так» to two questions: the store marks a rise of the limit that this PC's records do not explain; the Lead records a task's outcome when it closes it (accepted, redone, cancelled). In the same message, still open: «В ідеалі повинні бути стандартизовані точки з проблемами які потім розбиратиме модель і шукатиме патерни і причини цих проблем».
- Owner, 2026-12-02, «Так»: every problem goes into the store in one format (kind, session, place, cost, cause, fix) and the retro looks for patterns and causes there; no second analyzer.

## Checked facts (2026-12-02, helpers; scripts thrown away)

- Append-only sources importable with no writer change: servers.log(.old), spend-kit usage-log / experiments / api-calls (new and old path, dedupe by request_id), rules-kit done.jsonl, `~/.claude/jobs/*/timeline.jsonl`, transcripts. Whole-file upsert: `~/.claude/dev-kit/<project>/sessions.json`, spend-kit `sessions/*.json` (deleted after 60 days), weekly.jsonl, state `daily` (14 days).
- servers.log rotates at 1 MB with one old copy (next rotation erases 2026-11-16..27).
- Not kept anywhere today, so must be logged live: wake-state / size-state history, registry overwrites, `claude agents --json` snapshots (id flips), usage readings the status line skips, the reason of a watcher decision where no line prints it.
- WAKE, HANDOFF-ASKED, HANDOFF-WAIT lines carry a name and no session id (0% of 300 WAKE lines); MOVE-ASKED, HANDOFF, HANDOFF-CLEAR carry the id. 58 lines of 11-29/30 are UTF-8 read as cp437 (`s.encode('cp437').decode('utf-8')` restores 50 whole). Log time is local, transcripts UTC.
- Throwaway SQLite import (WAL, Python 3.13 sqlite3): 0.94 GB of 7-day transcripts (one row per message deduped by message id, one per tool call, no bodies) + servers.log in 1.7 s, 17.8 MB; all 6.8 GB about 100 MB (estimate); second run by offset 0.24 s; filter queries 1-3 ms; two writers + reader 20 s, 0 lock errors, worst 72 ms.

## Owner's approval

Agreed in this talk (owner, 2026-12-02: «Так...», «Так обом», «Окей», quoted above). Feature: docs/features/ask-one-store-of-records.md.
Owner, 2026-12-02: «Так» to the short plan «Одна база записів» and to closing the talk.

1. The store. One SQLite file (WAL, busy_timeout 5 s) under `~/.claude`, one for all projects, outside any repository. Python `sqlite3` from the standard library; no server, no new screen. The builder picks the plugin and the command name (dev-kit is the natural home: every project enables it).
2. Filling. An importer reads the existing files by stored offset, with no change to their writers: servers.log and .old, usage-log, weekly, experiments, api-calls (both paths, dedupe by request_id), spend-kit session files, sessions.json of every project, refusals, rules-kit done.jsonl, jobs timelines, transcripts including subagents (one row per assistant message deduped by message id, one per tool call). First run takes all history there is. It runs at the start of every query (about 0.24 s measured) and in the watchdog's rounds, so a rotation or a deletion loses nothing; on a rotated log it reads the rest of `.old` first. One importer at a time (the O_EXCL lock pattern of `spend_dir.py:56-85`). An import failure never breaks the watchdog round; it is shown in the query's answer.
3. Content. All spend data the records hold, except texts (owner, 2026-12-02): per message the model asked and the model used, effort, the four token counts, reasoning tokens, 5-minute and 1-hour cache writes, stop reason, skill, helper, plugin and MCP attribution, request id, version; turn and reasoning duration; per tool call the size of its result. The limit itself is known only as the account's total per cent, so a task's share stays an estimate. No text bodies. A tool call keeps the tool name, the file path or program name, not the full command or input (secrets). Each row points to its transcript file or source line. Times in UTC (servers.log is local time, mind DST); the 58 cp437 lines repaired where they can be; a name without an id is resolved through the latest SIZE line / sessions.json.
4. Live records no file keeps today: wake and size state changes, registry status changes, `claude agents` snapshots when an id or state changes (the id flips), every usage reading, the reason of each watcher decision, the session id in WAKE, HANDOFF-ASKED and HANDOFF-WAIT lines. Written as append-only lines or straight to the store, the builder's choice.
5. Asking. One command any session runs: read-only SQL over documented tables plus ready views for the common questions (sessions, wakes with their cost, spend by project / task / helper / tool, limits over time, corrections), and a command that prints the schema with one example per view. Any filter combination works with no new script. Opened read-only.
6. Readers move to it: the rules of the Lead, the Manager, Pult (`hub.md`) and the retro say «ask the store first», and the manual reading of logs is dropped from them. `spend-kit stats` and the retro's scans read the store where the numbers stay the same as today (compare before switching); a scan that needs conversation text keeps reading transcripts, found through the store's pointers.
7. Gaps. A session that cannot answer from the store adds one BACKLOG.md entry of ClaudeDevKit at once (asked what, missing what); from another project through the rule for plugin entries (`dev-kit:manager`, "A change to the plugins themselves").
8. Keeping. Rows are never deleted; a weekly copy on this PC (SQLite backup API), the last 4 copies kept. The files it reads keep their own limits.

9. Spend data beyond point 3 that a helper's sweep of 2,500 transcripts found (owner agreed to all spend data except texts; 2026-12-02):
   - Message row: also `perTurnEffort`, `promptCacheRequested`, `entrypoint`, `sessionKind`, `isSidechain`, `agentId`, `message.diagnostics.cache_miss_reason {type, cache_missed_input_tokens}`, `input_transformations` type.
   - What started a turn: user rows' `origin.kind` / `turnOrigin`, `wakeupSource`, `scheduledTaskId`, `clientPlatform` (no text).
   - `system` records: `compact_boundary.compactMetadata` (trigger, pre / post tokens, duration), `api_error`, `model_refusal_fallback`, `turn_duration`; assistant rows with `isApiErrorMessage` and `quotaLimits`; `stop_reason=refusal`.
   - Helper launches: `projects/**/subagents/*.meta.json` (agentType, toolUseId, model, effort, depth), so a helper's cost ties to the call that launched it. `derived-from` (parent session), `custom-title`, `agent-name`, `bridge-session`.
   - Size in characters, no text: tool results; context attachments by file or name (instructions, nested_memory, skill_listing, hook_additional_context, mcp_instructions_delta, agent_listing_delta): what the rules and skills cost to load, an estimate.
   - Tool result totals (`totalTokens`, `totalDurationMs`, `totalToolUseCount`, `resolvedModel`), `toolDenialKind`, `toolInputInvalid`.
   - `cost-state` (per process; a cross-check, not the total: it covers 773 of 889 sessions and differs from the row sums both ways, reason not found), `api-request.querySource`.
   - Jobs: `~/.claude/daemon.log` (spawned / settled / killed), `jobs/*/state.json` (createdAt, template, respawnFlags, cliVersion; overwritten in place).
   - Live, new lines: each one-shot Pult send (`plugins/pult/scripts/send-lib.ps1:26-28` runs with `--no-session-persistence` and deletes `out.json` on the next send): its usage and cost; the plan or BACKLOG id and a reason code of every started session in `sessions.json` (today free text only).
   - Key-paid API: compute the price (`cost_usd` is null in every row; `plugins/spend-kit/api-prices.json`), import `~/.claude/spend-kit/credits.md` (Console vs log: 144.22 vs 62.23 USD on 2026-11-29, so part of one key's spend is not in the log).
   - History before the transcripts: `~/.tokentracker/tracker/queue.jsonl` and `project.queue.jsonl` (half-hour totals per project since 2026-09-05, cumulative, the last row per key wins; another tool's file, read only), in its own table.
   - Not worth it: `api-request-blob` / `-shape` (texts), `iterations`, `fallback_credit`, `service_tier` / `speed` / `inference_geo` (constant), `~/.claude.json` last-cost fields (overwritten).
   - Known gap: the limit also moves with use outside this PC or headless runs with no transcript: 2026-11-27 02:40-03:45 UTC the week rose 8 points on local use that normally gives about 1.6; cause unknown.

10. Unexplained limit rise: each usage reading is stored with the local tokens since the previous reading; a rise far above the usual local amount per 1% is marked as such (about 20 USD list-price weight per weekly 1%, measured (measured again when built, 2026-12-02: about 11 by api-prices.json)).
11. Task outcome: the Lead writes one record when it closes a Manager's task: accepted, redone or cancelled, with the plan or BACKLOG id.

12. Problem points. One table, one format for every problem: kind from a fixed list, time, project, session, task, place (file, rule, skill, helper, tool), cost, source script, then cause, fix and status filled later by the retro. Today they are written differently by several scripts: spend-kit `signals.py` (reask, mismatch, redone, dup_*), the `rules-kit` scan and packets, `rules-kit signals` (weak code spot, spend sign), experiment alarms; plus the new ones: cold cache, compaction, api error or retry, refused model, denied tool, long wait, failed wake or move, unexplained limit rise, task redone or cancelled, a gap. The scripts keep their checks and write the point into the store; the retro's own item files stay as they are and point to it. First a query counts repeats by kind, place and cause and only repeats go to the retro's model, so one accident is not taken for a pattern. No second analyzer; the retro's schedule, approver, replay and spend cap (docs/features/fix-agent-problems-in-the-retro.md) do not change.

Order: 1-3 and 9 with 5, then 4, 10, 11 and 12, then 6-7, then 8. Size: large.
Measured, not yet built: see «Checked facts».

# Logging into one queryable store (discussion)

Status: discussion with the owner in «Discuss: Логування в базу».

## Owner's words

2026-11-30, via Pult: «Скажи ліду дев кіт що потрі но буде зробить адекватне логування в якусь БД чи типу того, щоб збір інфи був легким з любими параметрами.»
2026-11-30, «Discuss: Логування і будження лідів»: «нехай стартує діскас логування коли ліміти поновляться»

## Links

- plans/logging-and-wakes.md «Owner's approval», point 5 (facts from a helper sweep: which logs exist today and where)
- plans/limit-tracking.md, plans/limit-usage-stats.md, docs/features/limit-usage-stats.md, docs/features/log-and-reconcile-api-spend.md

## Success criterion

The owner says «так» to a short plan: what data goes into the store, who writes it, and how he or an agent asks it questions with any filters. Or «Закриваємо обговорення?» if he drops it.

## Agreed so far (discussion, not yet the approval)

- Owner, 2026-12-02, «Так. Поминен бути зручний механізм для отримання інфи, а не постійне збираня інфи по частинам», to the guess: one store on this PC with all records (sessions, limits, spend, watchdog events) of all projects; he asks in plain words, a Lead or Pult answers from it by any project, session, time or event; no new screen. His stress: one convenient way to get info, not collecting it in parts each time.
- Owner, 2026-12-02, «Так обом»: every session takes info from the store (the retro too), not only Lead and Pult; when the store has no answer, the session at once records the gap in the work list (e.g. «не видно, хто розбудив Lead»).
- Told on his question «Де житиме ця база?»: one local file under `~/.claude`, outside any repository, no server, not on the internet, no backup of its own.

## Checked facts (2026-12-02, helpers; scripts thrown away)

- Append-only sources importable with no writer change: servers.log(.old), spend-kit usage-log / experiments / api-calls (new and old path, dedupe by request_id), rules-kit done.jsonl, `~/.claude/jobs/*/timeline.jsonl`, transcripts. Whole-file upsert: `~/.claude/dev-kit/<project>/sessions.json`, spend-kit `sessions/*.json` (deleted after 60 days), weekly.jsonl, state `daily` (14 days).
- servers.log rotates at 1 MB with one old copy (next rotation erases 2026-11-16..27).
- Not kept anywhere today, so must be logged live: wake-state / size-state history, registry overwrites, `claude agents --json` snapshots (id flips), usage readings the status line skips, the reason of a watcher decision where no line prints it.
- WAKE, HANDOFF-ASKED, HANDOFF-WAIT lines carry a name and no session id (0% of 300 WAKE lines); MOVE-ASKED, HANDOFF, HANDOFF-CLEAR carry the id. 58 lines of 11-29/30 are UTF-8 read as cp437 (`s.encode('cp437').decode('utf-8')` restores 50 whole). Log time is local, transcripts UTC.
- Throwaway SQLite import (WAL, Python 3.13 sqlite3): 0.94 GB of 7-day transcripts (one row per message deduped by message id, one per tool call, no bodies) + servers.log in 1.7 s, 17.8 MB; all 6.8 GB about 100 MB (estimate); second run by offset 0.24 s; filter queries 1-3 ms; two writers + reader 20 s, 0 lock errors, worst 72 ms.

## Owner's approval

(written by the discussion session)

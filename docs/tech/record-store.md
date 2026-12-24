# Store of records

Code: `plugins/dev-kit/scripts/records` (command `dev-kit-records`, `plugins/dev-kit/bin/dev-kit-records`). The rules the
owner sees: [Ask one store of records](../features/ask-one-store-of-records.md). How a session asks:
`plugins/dev-kit/records.md`. Tables and views: `schema.sql` and `views.sql` in that folder (`dev-kit-records schema`
prints them; their comments are the documentation).

## Files

The records folder under the user's .claude folder (env `RECORDS_DIR`): `records.sqlite` (SQLite, WAL), `live.jsonl`
(append-only live records), `backups/` (a copy a week, the last 4), `import.lock`. The sources are read from the .claude
folder (env `RECORDS_CLAUDE_DIR` for tests) and are never changed.

## Import

- `records.py` `run_import`: one importer at a time (a lock file; a dead process's lock is taken over), then
  `transcripts.py`, `sources.py` (with `serverlog.py` and `usage.py`), `derive.py` and `quality.py`. It runs before every `sql` and in
  the watcher's round (every 5 minutes, every round when `servers.log` is near its rotation; at most 60 s). A
  failure is a line `import problem: ...` above the answer and never breaks a round.
- Every source has a row in `files` with the byte offset read so far; rows and offset are stored in one transaction. A
  rotated log's rest is read from the old file first. A rewritten transcript's old rows stay under a renamed `files` row.
- The first import of all history takes about a minute, a later one about a second. The store is about 760 MB (2026-12-24), with its 4 copies about 3 GB, and grows by about 100 MB a week.
- A store made by an older schema gains new columns by `add_columns` (`db.py`); it is never rebuilt.

## Numbers

- A message's usage is its FIRST row in a file, as spend-kit counts; `*_last` columns hold the last row (helper output
  grows between them in transcripts before 2026-10-23, so old helper output is undercounted in both). A message id that
  stands in several files (a resumed session copies rows) counts once: `dup = 0`.
- `files.repo` is spend-kit's project (from the transcript folder); `project` is the main repository of the working folder.
- `usage_readings.unexplained`: the rule and the measured 11 USD list price per weekly 1% are in `usage.py`.
- `quality_signals` holds the signs of how good the work was, one format for all: test runs (`quality.py`, read from the
  shell results of the transcripts, up to 20 s per import), owner message levels (`sources.py`, from the retro's
  `talk-scores.jsonl`) and bugs after acceptance (live lines of the retro's `rules-kit link`). `files.quality_pos` is how
  far a transcript was looked at.
- `spend_rollup` and `model_rates` are derived tables, kept by `derive.py` so the views answer at once.

## Live records

Written to `live.jsonl` by `plugins/dev-kit/scripts/records/events.py` (sessions.py: registry, handoff, restart, size and
outcome records), `plugins/pc-kit/scripts/records-lib.ps1` (the watcher's wake and size state, agent snapshots, decisions with
their reason; the cost of each one-shot send), and `record_events.py` of spend-kit and of rules-kit (usage readings, problem
points, rules-kit's bugs after acceptance; a plugin never imports another's code). A throwaway run (a state folder set by env, no `RECORDS_DIR`) writes nothing.

Record source `watcher`; older rows: `pult-watcher`.

## Readers

`spend-kit stats` and the limit fit read the store through `plugins/spend-kit/scripts/records_client.py` (the command, as a
process) and fall back to the transcripts when it is missing, slow, or has not read a file to its end. `spend-kit session`,
the weekly archive at a session's end, the parts that need the owner's words, and the retro's scans read transcripts.

Known limits: `sessions.json` holds only registered sessions, so a Retro or Docs session has no reason code; a rotation
between two rounds of a stopped watcher loses the older log.

-- The store of records (docs/features/ask-one-store-of-records.md). Times are UTC text 'YYYY-MM-DDTHH:MM:SS[.mmm]Z'.
-- No texts: no conversation text, no tool input, no full command. A row points to its source: file_id (files.id) + pos (byte
-- offset of the line start; NULL for a whole-file source). `project` is the main repository's folder name ('ClaudeDevKit'),
-- the same for every worktree.

CREATE TABLE IF NOT EXISTS files (            -- every source file read, with how far
  id INTEGER PRIMARY KEY, path TEXT NOT NULL UNIQUE, kind TEXT NOT NULL, project TEXT, session_id TEXT,
  pos INTEGER NOT NULL DEFAULT 0,             -- bytes imported (complete lines only)
  size INTEGER, mtime REAL, head TEXT,        -- head: hash of the first bytes, tells a rotated or rewritten file
  imported_at TEXT, error TEXT,               -- error: why the last import of this file failed
  repo TEXT, cwd TEXT, agent_id TEXT,         -- transcripts: the paid-api plugin's repo name of the folder, first cwd, helper's agent id
  bad_lines INTEGER NOT NULL DEFAULT 0,       -- transcripts: lines that were no JSON object, skipped
  quality_pos INTEGER NOT NULL DEFAULT 0);    -- transcripts: how far quality.py has looked for test runs

CREATE TABLE IF NOT EXISTS sessions (         -- one row per session seen in a transcript
  session_id TEXT PRIMARY KEY, project TEXT, cwd TEXT, name TEXT,   -- name: the last title
  kind TEXT, entrypoint TEXT, parent_session TEXT, first_ts TEXT, last_ts TEXT, bridge_session TEXT, file_id INTEGER);
CREATE TABLE IF NOT EXISTS session_names (    -- every title a session had
  session_id TEXT, ts TEXT, name TEXT, source TEXT, file_id INTEGER, pos INTEGER, UNIQUE(session_id, name, source));

CREATE TABLE IF NOT EXISTS registry (         -- dev-kit session registry (sessions.json), the last state
  session_id TEXT, project TEXT, project_dir TEXT, name TEXT, worktree TEXT, task TEXT, task_id TEXT, reason TEXT,
  owner INTEGER, parent TEXT, predecessor TEXT, status TEXT, started TEXT, ended TEXT, data TEXT, file_id INTEGER,
  PRIMARY KEY (session_id, project_dir));

-- messages, tool_calls, turns, system_records, context_loads: one row per (file_id, id). The same message id can stand in
-- several files (a resumed session copies rows): `dup` = 1 on every copy but the one in the first file by sorted path, the
-- order the paid-api plugin's readers use, so `WHERE dup = 0` counts a message once. Usage columns are the FIRST row's usage of the
-- message in that file (that plugin's rule); `*_last` is the last row's. session_id is the file's session (a subagent's
-- parent session), as that plugin labels it.
CREATE TABLE IF NOT EXISTS messages (         -- one row per assistant message
  file_id INTEGER NOT NULL, message_id TEXT NOT NULL,  -- message_id: message.id, else '#<byte offset>' (never shared)
  session_id TEXT NOT NULL, agent_id TEXT NOT NULL DEFAULT '', -- agent_id '' = the main session
  dup INTEGER NOT NULL DEFAULT 0, ts TEXT, last_ts TEXT, project TEXT, cwd TEXT, git_branch TEXT,
  model TEXT, model_asked TEXT, effort TEXT, effort_turn TEXT,   -- model '<synthetic>': a local notice, readers skip it
  input INTEGER, output INTEGER, cache_read INTEGER, cache_write INTEGER, cache_write_5m INTEGER, cache_write_1h INTEGER,
  cache_cc INTEGER,                           -- 1: usage.cache_creation was a non-empty dict (it wins for 5m/1h), else the
                                              -- creation total counts as 5m
  input_last INTEGER, output_last INTEGER, cache_read_last INTEGER, cache_write_last INTEGER,
  reasoning INTEGER, thinking_ms INTEGER, tool_input_ms INTEGER, stop_reason TEXT, request_id TEXT, version TEXT,
  entrypoint TEXT, session_kind TEXT, sidechain INTEGER,
  skill TEXT, plugin TEXT, mcp_server TEXT, mcp_tool TEXT, helper TEXT,      -- what the message is attributed to
  cache_requested TEXT, cache_miss_reason TEXT, cache_missed INTEGER, input_transformations TEXT,
  is_error INTEGER, error_status TEXT, quota_limits TEXT,                    -- error_status: '<error> <http status>'
  n_text INTEGER, n_thinking INTEGER, n_tools INTEGER,                       -- blocks by kind
  text_chars INTEGER,                         -- characters of the text blocks, each stripped (that plugin's turn text)
  pos INTEGER, last_pos INTEGER,              -- byte offsets of the first and the last line of the message
  PRIMARY KEY (file_id, message_id)) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS messages_ts ON messages(ts);
CREATE INDEX IF NOT EXISTS messages_session ON messages(session_id, ts);
CREATE INDEX IF NOT EXISTS messages_mid ON messages(message_id);

CREATE TABLE IF NOT EXISTS tool_calls (       -- one row per tool call
  file_id INTEGER NOT NULL, call_id TEXT NOT NULL, session_id TEXT NOT NULL, agent_id TEXT NOT NULL DEFAULT '',
  message_id TEXT, ts TEXT, project TEXT,     -- message_id + file_id: the message (and its dup flag) that made the call
  tool TEXT, target TEXT,                     -- target: file path, program name, skill name, helper type, pattern-free
  sub TEXT,                                   -- helper model/effort/background or the program's subcommand word
  input_chars INTEGER, input_hash TEXT,       -- hash: finds repeated equal calls without keeping the input
  background INTEGER,                         -- 1: input.run_in_background
  dup INTEGER NOT NULL DEFAULT 0,             -- 1: the call id is also in an earlier file (same rule as messages.dup)
  result_ts TEXT, result_chars INTEGER,       -- chars: the text blocks of the result joined by newline
  is_error INTEGER, denial TEXT, input_invalid INTEGER,
  total_tokens INTEGER, total_ms INTEGER, total_calls INTEGER, resolved_model TEXT, agent_child TEXT,
  pos INTEGER, result_pos INTEGER,
  label TEXT,                                 -- Agent and background shell calls: 2-3 lower-case words of the description,
                                              -- the one text kept (owner, 2026-12-04; waits.py); NULL before 2026-12-04
  stands INTEGER,                             -- background shell calls: 1 when the command only serves something or waits for
                                              -- the owner (standing_runs.py), else 0; NULL on every other call
  end_ts TEXT, end_status TEXT,               -- background calls: time and status (completed, failed, killed) of the
                                              -- finish notice; the run's time is end_ts - ts
  PRIMARY KEY (file_id, call_id)) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS tool_calls_ts ON tool_calls(ts);
CREATE INDEX IF NOT EXISTS tool_calls_session ON tool_calls(session_id, ts);
CREATE INDEX IF NOT EXISTS tool_calls_cid ON tool_calls(call_id);

CREATE TABLE IF NOT EXISTS turns (            -- every user row; a turn starts at one that is not a tool result
  file_id INTEGER NOT NULL, uuid TEXT NOT NULL, session_id TEXT NOT NULL, agent_id TEXT NOT NULL DEFAULT '', ts TEXT,
  project TEXT, origin TEXT, turn_origin TEXT, wakeup_source TEXT, scheduled_task TEXT, client_platform TEXT,
  is_meta INTEGER, is_result INTEGER,        -- is_result: the row only carries tool results
  has_agent_summary INTEGER, is_task_notification INTEGER, is_local_command INTEGER, -- found in the text, which is not kept
  command TEXT,                               -- the slash command name, when the text has <command-name>
  from_name TEXT, from_kind TEXT,             -- a cross-session message: the sender and its kind word
  text_chars INTEGER, pos INTEGER,
  dup INTEGER NOT NULL DEFAULT 0,             -- 1: the uuid is also in an earlier file (same rule as messages.dup)
  PRIMARY KEY (file_id, uuid)) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS turns_session ON turns(session_id, ts);
CREATE INDEX IF NOT EXISTS turns_uuid ON turns(uuid);

CREATE TABLE IF NOT EXISTS system_records (   -- transcript system rows: compact_boundary, api_error, turn_duration, ...
  file_id INTEGER NOT NULL, uuid TEXT NOT NULL, session_id TEXT NOT NULL, agent_id TEXT NOT NULL DEFAULT '', ts TEXT,
  project TEXT, kind TEXT, pre_tokens INTEGER, post_tokens INTEGER, duration_ms INTEGER, trigger TEXT,
  data TEXT,                                  -- JSON of the number and name fields (no message text)
  pos INTEGER,
  dup INTEGER NOT NULL DEFAULT 0,             -- 1: the uuid is also in an earlier file (same rule as messages.dup)
  PRIMARY KEY (file_id, uuid)) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS context_loads (    -- size of what was loaded into the context (an estimate of what rules and skills cost)
  file_id INTEGER NOT NULL, uuid TEXT NOT NULL, session_id TEXT NOT NULL, agent_id TEXT NOT NULL DEFAULT '', ts TEXT,
  project TEXT, kind TEXT, name TEXT, chars INTEGER, items INTEGER, pos INTEGER,
  dup INTEGER NOT NULL DEFAULT 0,             -- 1: the uuid is also in an earlier file (same rule as messages.dup)
  PRIMARY KEY (file_id, uuid, name)) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS helpers (          -- one row per subagent run (subagents/*.meta.json and its transcript)
  agent_id TEXT, session_id TEXT, type TEXT, call_id TEXT, model TEXT, effort TEXT, depth INTEGER, description_chars INTEGER,
  first_ts TEXT, last_ts TEXT, file_id INTEGER,
  description_hash TEXT, finished INTEGER, built_in INTEGER, request_shape TEXT, picked_effort_model TEXT,
  non_interactive INTEGER, meta_file_id INTEGER,  -- effort: not in the meta; picked_effort_model is what it holds
  PRIMARY KEY (agent_id, session_id));

CREATE TABLE IF NOT EXISTS cost_states (      -- Claude Code's own per-process figure: a cross-check, not the total
  session_id TEXT, ts TEXT, data TEXT, file_id INTEGER, pos INTEGER, UNIQUE(file_id, pos));
CREATE TABLE IF NOT EXISTS api_requests (     -- transcript api-request rows
  session_id TEXT, ts TEXT, query_source TEXT, data TEXT, file_id INTEGER, pos INTEGER, UNIQUE(file_id, pos));

CREATE TABLE IF NOT EXISTS log_events (       -- the watchdog's log (servers.log)
  id INTEGER PRIMARY KEY, ts TEXT, kind TEXT, name TEXT, session_id TEXT, session_guess INTEGER, -- 1: the id was resolved by name
  project TEXT, try INTEGER, tokens INTEGER, owner INTEGER, peer INTEGER, notify INTEGER, units INTEGER,
  detail TEXT, line_hash TEXT NOT NULL UNIQUE, file_id INTEGER, pos INTEGER);
CREATE INDEX IF NOT EXISTS log_events_ts ON log_events(ts);
CREATE INDEX IF NOT EXISTS log_events_name ON log_events(name, kind, ts);

CREATE TABLE IF NOT EXISTS live_events (      -- records written live to the store's live.jsonl (see `events.py`)
  id INTEGER PRIMARY KEY, ts TEXT, kind TEXT, source TEXT, project TEXT, session_id TEXT, name TEXT, reason TEXT,
  data TEXT, file_id INTEGER, pos INTEGER, UNIQUE(file_id, pos));
CREATE INDEX IF NOT EXISTS live_events_ts ON live_events(ts);

CREATE TABLE IF NOT EXISTS usage_readings (   -- the account's limit in per cent (usage-log.jsonl and live readings)
  ts TEXT, source TEXT, week_pct REAL, week_resets INTEGER, five_hour_pct REAL, five_hour_resets INTEGER,
  local_tokens INTEGER, local_usd REAL,       -- local use since the previous reading (list-price weight)
  unexplained INTEGER,                        -- 1: the week rose far above what the local use explains (usage.py, fill_usage)
  five_only INTEGER,                          -- 1: logged for the 5-hour per cent; the weekly one did not rise
  file_id INTEGER, pos INTEGER, UNIQUE(ts, source, week_pct, five_hour_pct));
CREATE TABLE IF NOT EXISTS model_weights (    -- cost of a message = (input*input + ... + cache_write_1h*cache_write_1h) * weight
  model_match TEXT, input REAL, output REAL, cache_read REAL, cache_write_5m REAL, cache_write_1h REAL, weight REAL,
  kind TEXT,                                  -- units: the longest model_match contained in the model id ('' = any other);
                                              -- usd: the longest model_match the model id starts with; usd_long: instead of
                                              -- usd when input + cache tokens exceed above_prompt_tokens
  above_prompt_tokens INTEGER, PRIMARY KEY (model_match, kind));
CREATE TABLE IF NOT EXISTS weekly (           -- paid-api plugin's weekly.jsonl
  start TEXT PRIMARY KEY, end TEXT, pct REAL, units INTEGER, limit_units INTEGER, data TEXT, file_id INTEGER);
CREATE TABLE IF NOT EXISTS experiments (
  ts TEXT, session_id TEXT, type TEXT, variant TEXT, model TEXT, effort TEXT, task TEXT, data TEXT, file_id INTEGER, pos INTEGER,
  UNIQUE(file_id, pos));
CREATE TABLE IF NOT EXISTS api_calls (        -- key-paid Claude API calls
  key TEXT PRIMARY KEY,                       -- request_id; of a batch call (its id may repeat) with its time and tokens
  ts TEXT, project TEXT, api_key_name TEXT, model TEXT, batch INTEGER, input INTEGER, output INTEGER, cache_write_5m INTEGER,
  cache_write_1h INTEGER, cache_read INTEGER, cost_usd REAL, source TEXT, request_id TEXT, file_id INTEGER, pos INTEGER);
CREATE TABLE IF NOT EXISTS credits (          -- credits.md, the weekly Console check
  date TEXT, data TEXT PRIMARY KEY, file_id INTEGER);
CREATE TABLE IF NOT EXISTS spend_sessions (   -- paid-api plugin's sessions/<id>.json
  session_id TEXT PRIMARY KEY, project TEXT, units INTEGER, data TEXT, file_id INTEGER);
CREATE TABLE IF NOT EXISTS daily_units (      -- paid-api plugin's state.json `daily`
  day TEXT, key TEXT, data TEXT, PRIMARY KEY (day, key));
CREATE TABLE IF NOT EXISTS usage_history (    -- another tool's half-hour totals since 2026-09-05 (~/.tokentracker)
  key TEXT PRIMARY KEY, ts TEXT, project TEXT, model TEXT, data TEXT, file_id INTEGER);

CREATE TABLE IF NOT EXISTS job_states (       -- jobs/*/state.json, a row per change
  job_id TEXT, ts TEXT, session_id TEXT, state TEXT, created TEXT, template TEXT, cli_version TEXT, respawn_flags TEXT,
  data_hash TEXT, file_id INTEGER, UNIQUE(job_id, data_hash));
CREATE TABLE IF NOT EXISTS job_timeline (
  job_id TEXT, ts TEXT, state TEXT, session_id TEXT, file_id INTEGER, pos INTEGER, UNIQUE(file_id, pos));
CREATE TABLE IF NOT EXISTS daemon_events (    -- daemon.log: spawned, settled, killed
  ts TEXT, area TEXT, event TEXT, job_id TEXT, detail TEXT, line_hash TEXT UNIQUE, file_id INTEGER, pos INTEGER);

CREATE TABLE IF NOT EXISTS retro_done (       -- retro plugin's done.jsonl (no text)
  date TEXT, rule_set TEXT, key TEXT, action TEXT, file_id INTEGER, pos INTEGER, UNIQUE(file_id, pos));
CREATE TABLE IF NOT EXISTS refusals (         -- a refused move to a fresh context
  ts TEXT, session_id TEXT, name TEXT, project TEXT, data TEXT, file_id INTEGER, pos INTEGER, UNIQUE(file_id, pos, data));

CREATE TABLE IF NOT EXISTS task_outcomes (    -- the Lead's record when it closes a Manager's task
  id INTEGER PRIMARY KEY, ts TEXT, project TEXT, session_id TEXT, name TEXT, task_id TEXT,
  outcome TEXT CHECK (outcome IN ('accepted', 'redone', 'cancelled')), reason TEXT, live_id INTEGER UNIQUE);
CREATE TABLE IF NOT EXISTS task_estimates (   -- each estimate of a task's time: the Lead's first one, each Manager ПРОГРЕС
  id INTEGER PRIMARY KEY, ts TEXT, project TEXT, session_id TEXT, name TEXT,
  source TEXT CHECK (source IN ('lead', 'manager')), minutes REAL CHECK (minutes > 0), -- lead: the whole task; manager: the time left
  reason TEXT, live_id INTEGER UNIQUE);       -- reason: why a Manager's estimate grew (its words after «виросло:»)
CREATE INDEX IF NOT EXISTS task_estimates_session ON task_estimates(session_id, ts);

CREATE TABLE IF NOT EXISTS problems (         -- one format for every sign of a problem
  id INTEGER PRIMARY KEY, key TEXT NOT NULL UNIQUE, -- key: the same sign found twice is one row
  ts TEXT, kind TEXT NOT NULL, project TEXT, session_id TEXT, agent_id TEXT, task TEXT,
  place_kind TEXT, place TEXT,                -- place: a file, rule, skill, helper, tool
  cost_units INTEGER, cost_usd REAL, source TEXT, detail TEXT, -- detail: names and numbers only
  reason TEXT,
  cause TEXT, fix TEXT, status TEXT NOT NULL DEFAULT 'new', item TEXT, updated TEXT);
CREATE INDEX IF NOT EXISTS problems_kind ON problems(kind, place);

CREATE TABLE IF NOT EXISTS quality_signals (  -- signs of how good the work was, one format (kinds and rules: quality.py)
  key TEXT PRIMARY KEY, ts TEXT,              -- key: the same sign found twice is one row
  kind TEXT NOT NULL CHECK (kind IN ('test_run', 'owner_level', 'bug_after_accept')),
  project TEXT, session_id TEXT, agent_id TEXT, -- the session whose work it judges
  bad INTEGER NOT NULL, total INTEGER NOT NULL, -- test_run: failed (0 or 1) of 1; owner_level: high + medium messages of all;
                                              -- bug_after_accept: 1 of 1
  place TEXT,                                 -- the test runner, the kind of talk, the file with most of the fixed lines
  detail TEXT,                                -- numbers, names and commit hashes only
  file_id INTEGER, pos INTEGER);
CREATE INDEX IF NOT EXISTS quality_session ON quality_signals(session_id, kind);
CREATE INDEX IF NOT EXISTS quality_ts ON quality_signals(ts);

CREATE TABLE IF NOT EXISTS import_runs (      -- the last import and its failures
  id INTEGER PRIMARY KEY, started TEXT, seconds REAL, rows INTEGER, errors TEXT);

-- Derived after each import by derive.py; the views read them.
CREATE TABLE IF NOT EXISTS model_rates (      -- per model id seen in messages: what one token costs, from model_weights
  model TEXT PRIMARY KEY,
  u_in REAL, u_out REAL, u_cr REAL, u_c5 REAL, u_c1 REAL,       -- units per token (input, output, cache read, 5m / 1h write)
  priced INTEGER NOT NULL DEFAULT 0,                            -- 1: api-prices.json lists the model (else no USD figure)
  p_in REAL, p_out REAL, p_cr REAL, p_c5 REAL, p_c1 REAL,       -- list-price USD per token
  l_in REAL, l_out REAL, l_cr REAL, l_c5 REAL, l_c1 REAL,       -- the same above `above` prompt tokens (long-prompt prices)
  above INTEGER);                                               -- NULL: no long-prompt tier
CREATE TABLE IF NOT EXISTS spend_rollup (     -- messages added up per day: what the spend_* views read, so they stay fast
  day TEXT NOT NULL, project TEXT, session_id TEXT NOT NULL, file_id INTEGER NOT NULL,
  helper_run INTEGER NOT NULL,                -- 1: messages of helpers (agent_id <> ''), 0: of the main session
  helper TEXT, model TEXT, skill TEXT, runs INTEGER, messages INTEGER, tokens INTEGER, units REAL, usd REAL,
  units_last REAL, usd_last REAL, priced INTEGER);
CREATE INDEX IF NOT EXISTS spend_rollup_day ON spend_rollup(day);
CREATE INDEX IF NOT EXISTS spend_rollup_session ON spend_rollup(session_id);
CREATE TABLE IF NOT EXISTS derive_state (     -- how far derive.py has looked (incremental problems and rollup)
  name TEXT PRIMARY KEY, value TEXT);

-- Indexes for the views (filters by project, tool, kind, day).
CREATE INDEX IF NOT EXISTS messages_model ON messages(model);
CREATE INDEX IF NOT EXISTS messages_project ON messages(project, ts);
CREATE INDEX IF NOT EXISTS messages_day ON messages(substr(ts, 1, 10), dup, model);  -- the `day` of the views; covers derive's day counts
CREATE INDEX IF NOT EXISTS tool_calls_day ON tool_calls(substr(ts, 1, 10));
CREATE INDEX IF NOT EXISTS turns_ts ON turns(ts);
CREATE INDEX IF NOT EXISTS tool_calls_tool ON tool_calls(tool, ts);
CREATE INDEX IF NOT EXISTS system_records_kind ON system_records(kind, ts);
CREATE INDEX IF NOT EXISTS system_records_session ON system_records(session_id, kind);
CREATE INDEX IF NOT EXISTS log_events_session ON log_events(session_id, kind);
CREATE INDEX IF NOT EXISTS usage_readings_ts ON usage_readings(ts);
CREATE INDEX IF NOT EXISTS api_calls_ts ON api_calls(ts);
CREATE INDEX IF NOT EXISTS problems_ts ON problems(ts);
CREATE INDEX IF NOT EXISTS problems_session ON problems(session_id);
CREATE INDEX IF NOT EXISTS context_loads_kind ON context_loads(kind, name);
CREATE INDEX IF NOT EXISTS context_loads_uuid ON context_loads(uuid);
CREATE INDEX IF NOT EXISTS system_records_uuid ON system_records(uuid);

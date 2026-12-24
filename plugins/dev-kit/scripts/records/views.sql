-- Ready views for the common questions (docs/features/ask-one-store-of-records.md). Read-only; ask them with
-- `dev-kit-records sql "<SELECT ...>"`. Every view has a line `-- VIEW <name>: <what it answers>` and one ready query
-- `-- example: ...`; `dev-kit-records schema` prints them, and a test runs every example.
--
-- Filters: project, session_id, name (the session's title) and ts (or day) are columns of every view that holds rows of
-- one session or event. A view that adds rows up (problem_repeats, context_cost, spend_by_project) says so. The per-day
-- views (spend_daily, spend_by_*) have a row per day, project, session and key, so any filter combination is a WHERE and a
-- total is a SUM ... GROUP BY.
--
-- Units are the paid-api slot plugin's weighted tokens (input 1, output 5, cache read 0.1, 5-minute write 1.25, 1-hour write 2, times
-- 1.5 for Opus, 1/3 for Haiku). usd is the LIST price by that plugin's api-prices.json: NULL for a model the file does
-- not list, so a SUM of usd leaves such a model out (`priced` tells). A subscription is not billed that way: usd shows the
-- weight of use, not an invoice.
--
-- Two columns name a project. `project` is the main repository of the message's working folder (the same name the log and
-- the registry use). `repo` is the paid-api plugin's name of the transcript folder (files.repo): the one its `stats` command and
-- `spend.collect` group by; a worktree counts to its repository in both, a folder outside ~/MyRepositories keeps the
-- folder-like name. Compare to that plugin by `repo`.
--
-- A helper's messages carry the parent session's id (session_id) and agent_id <> ''; a Lead's wake or a turn cost includes them.
--
-- speed: message_units / message_cost read every message row (about 3 s per million rows when added up over all time;
-- a filter on ts, day, project or session_id uses an index). spend_daily, spend_by_project, spend_by_task, spend_by_helper,
-- spend_by_skill and session_overview read `spend_rollup` (the same numbers added up per day by derive.py at every
-- import), so they stay fast at any size.

-- VIEW message_units: message_cost without the names (no repo, name, task): the same units and usd, cheaper to add up over a long time
-- example: SELECT day, model, COUNT(*) AS messages, SUM(units) AS units, ROUND(SUM(usd), 2) AS usd FROM message_units WHERE ts >= strftime('%Y-%m-%dT00:00:00Z', 'now', '-7 day') GROUP BY day, model ORDER BY day DESC, units DESC LIMIT 20
-- The usage columns are the FIRST row's usage of the message (the paid-api plugin's rule). A message streamed in several rows (a
-- helper's output grows with each row) is undercounted that way; `output_last`, `units_last`, `usd_last` use the LAST
-- row's input, output and cache numbers (the cache split between 5 minutes and 1 hour taken from the first row): use them
-- beside `units` to see the gap, not instead (only `units` equals the paid-api plugin).
CREATE VIEW message_units AS
SELECT x.file_id, x.message_id, x.ts, substr(x.ts, 1, 10) AS day, x.project, x.session_id, x.agent_id,
       x.helper, x.skill, x.model, x.model_asked, x.effort, x.priced,
       x.input, x.output, x.cache_read, x.cache_write, x.cache_write_5m, x.cache_write_1h,
       x.input + x.output + x.cache_read + x.cache_write AS tokens, x.output_last,
       x.input * x.u_in + x.output * x.u_out + x.cache_read * x.u_cr + x.cache_write_5m * x.u_c5 + x.cache_write_1h * x.u_c1 AS units,
       x.input_last * x.u_in + x.output_last * x.u_out + x.cache_read_last * x.u_cr + x.cache_write_last * x.u_cw AS units_last,
       x.input * x.p_in + x.output * x.p_out + x.cache_read * x.p_cr + x.cache_write_5m * x.p_c5 + x.cache_write_1h * x.p_c1 AS usd,
       x.input_last * x.p_in + x.output_last * x.p_out + x.cache_read_last * x.p_cr + x.cache_write_last * x.p_cw AS usd_last
FROM (SELECT m.file_id, m.message_id, m.ts, m.project, m.session_id, m.agent_id,
             m.helper, m.skill, m.model, m.model_asked, m.effort, COALESCE(r.priced, 0) AS priced,
             COALESCE(m.input, 0) AS input, COALESCE(m.output, 0) AS output, COALESCE(m.cache_read, 0) AS cache_read,
             COALESCE(m.cache_write, 0) AS cache_write, COALESCE(m.cache_write_5m, 0) AS cache_write_5m,
             COALESCE(m.cache_write_1h, 0) AS cache_write_1h, COALESCE(m.input_last, 0) AS input_last,
             COALESCE(m.output_last, 0) AS output_last, COALESCE(m.cache_read_last, 0) AS cache_read_last,
             COALESCE(m.cache_write_last, 0) AS cache_write_last,
             r.u_in, r.u_out, r.u_cr, r.u_c5, r.u_c1,
             CASE WHEN m.cache_write > 0 THEN (m.cache_write_5m * r.u_c5 + m.cache_write_1h * r.u_c1) / m.cache_write ELSE r.u_c5 END AS u_cw,
             CASE WHEN r.above IS NOT NULL AND COALESCE(m.input, 0) + COALESCE(m.cache_read, 0) + COALESCE(m.cache_write, 0) > r.above
                  THEN r.l_in ELSE r.p_in END AS p_in,
             CASE WHEN r.above IS NOT NULL AND COALESCE(m.input, 0) + COALESCE(m.cache_read, 0) + COALESCE(m.cache_write, 0) > r.above
                  THEN r.l_out ELSE r.p_out END AS p_out,
             CASE WHEN r.above IS NOT NULL AND COALESCE(m.input, 0) + COALESCE(m.cache_read, 0) + COALESCE(m.cache_write, 0) > r.above
                  THEN r.l_cr ELSE r.p_cr END AS p_cr,
             CASE WHEN r.above IS NOT NULL AND COALESCE(m.input, 0) + COALESCE(m.cache_read, 0) + COALESCE(m.cache_write, 0) > r.above
                  THEN r.l_c5 ELSE r.p_c5 END AS p_c5,
             CASE WHEN r.above IS NOT NULL AND COALESCE(m.input, 0) + COALESCE(m.cache_read, 0) + COALESCE(m.cache_write, 0) > r.above
                  THEN r.l_c1 ELSE r.p_c1 END AS p_c1,
             CASE WHEN r.above IS NOT NULL AND COALESCE(m.input, 0) + COALESCE(m.cache_read, 0) + COALESCE(m.cache_write, 0) > r.above
                  THEN (CASE WHEN m.cache_write > 0 THEN (m.cache_write_5m * r.l_c5 + m.cache_write_1h * r.l_c1) / m.cache_write ELSE r.l_c5 END)
                  ELSE (CASE WHEN m.cache_write > 0 THEN (m.cache_write_5m * r.p_c5 + m.cache_write_1h * r.p_c1) / m.cache_write ELSE r.p_c5 END)
             END AS p_cw
      FROM messages m
      LEFT JOIN model_rates r ON r.model = m.model
      WHERE m.dup = 0 AND m.model <> '<synthetic>') x;

-- VIEW message_cost: one row per message (a message id once, no '<synthetic>') with its tokens, units, list-price usd, and the session's repo, name and task
-- example: SELECT day, project, model, COUNT(*) AS messages, SUM(units) AS units, ROUND(SUM(usd), 2) AS usd FROM message_cost WHERE ts >= strftime('%Y-%m-%dT00:00:00Z', 'now', '-7 day') GROUP BY day, project, model ORDER BY day DESC, units DESC LIMIT 20
-- message_units plus: repo (the paid-api plugin's project name), name (the session's last title, else its registry name), task
-- (the registry's plan path, else its task id, else the session's registry name). Over the whole history prefer message_units or the spend_* views.
CREATE VIEW message_cost AS
SELECT u.file_id, u.message_id, u.ts, u.day, u.project, f.repo, u.session_id, COALESCE(s.name, g.name) AS name, g.task, u.agent_id,
       u.helper, u.skill, u.model, u.model_asked, u.effort, u.priced, u.input, u.output, u.cache_read, u.cache_write,
       u.cache_write_5m, u.cache_write_1h, u.tokens, u.output_last, u.units, u.units_last, u.usd, u.usd_last
FROM message_units u
LEFT JOIN files f ON f.id = u.file_id
LEFT JOIN sessions s ON s.session_id = u.session_id
LEFT JOIN (SELECT session_id, MAX(name) AS name, MAX(COALESCE(NULLIF(task, ''), NULLIF(task_id, ''), name)) AS task
           FROM registry GROUP BY session_id) g ON g.session_id = u.session_id;

-- VIEW spend_daily: spend per day (UTC), project, session, helper type, model: tokens, units, usd
-- example: SELECT day, project, helper, model, SUM(tokens) AS tokens, SUM(units) AS units, ROUND(SUM(usd), 2) AS usd FROM spend_daily WHERE project = 'ClaudeDevKit' AND day >= date('now', '-7 day') AND helper = 'dev-kit:coder' GROUP BY day, project, helper, model ORDER BY day
-- helper is NULL for the main session's own messages. task is the registry's plan path of the session, else its task id, else its registry name.
CREATE VIEW spend_daily AS
SELECT a.day, a.project, f.repo, a.session_id, COALESCE(s.name, g.name) AS name, g.task, a.helper, a.model, SUM(a.messages) AS messages,
       SUM(a.tokens) AS tokens, SUM(a.units) AS units, SUM(a.usd) AS usd, SUM(a.units_last) AS units_last, SUM(a.usd_last) AS usd_last,
       MIN(a.priced) AS priced
FROM spend_rollup a
LEFT JOIN files f ON f.id = a.file_id
LEFT JOIN sessions s ON s.session_id = a.session_id
LEFT JOIN (SELECT session_id, MAX(name) AS name, MAX(COALESCE(NULLIF(task, ''), NULLIF(task_id, ''), name)) AS task
           FROM registry GROUP BY session_id) g ON g.session_id = a.session_id
GROUP BY a.day, a.project, f.repo, a.session_id, COALESCE(s.name, g.name), g.task, a.helper, a.model;

-- VIEW spend_by_project: spend per day, project and repo (the paid-api plugin's project name)
-- example: SELECT repo, SUM(tokens) AS tokens, SUM(units) AS units, ROUND(SUM(usd), 2) AS usd FROM spend_by_project WHERE day >= date('now', '-7 day') GROUP BY repo ORDER BY units DESC
-- Use `repo` to compare with the paid-api plugin's `stats`. Adds the sessions up: no session, name or task filter.
CREATE VIEW spend_by_project AS
SELECT a.day, a.project, f.repo, SUM(a.messages) AS messages, SUM(a.tokens) AS tokens, SUM(a.units) AS units, SUM(a.usd) AS usd
FROM spend_rollup a
LEFT JOIN files f ON f.id = a.file_id GROUP BY a.day, a.project, f.repo;

-- VIEW spend_by_task: spend of each task (the plan path in the registry, else its task id, else the session's registry name) per day, project and session
-- example: SELECT task, COUNT(DISTINCT session_id) AS sessions, SUM(units) AS units, ROUND(SUM(usd), 2) AS usd, MIN(first_day) AS first_day, MAX(last_day) AS last_day FROM spend_by_task WHERE task IS NOT NULL GROUP BY task ORDER BY units DESC LIMIT 20
-- A task's helpers count to it (they carry the parent's session id). A session with no registry row has task NULL.
CREATE VIEW spend_by_task AS
SELECT a.day, a.project, f.repo, a.session_id, COALESCE(s.name, g.name) AS name, g.task, SUM(a.messages) AS messages,
       SUM(a.tokens) AS tokens, SUM(a.units) AS units, SUM(a.usd) AS usd, MIN(a.day) AS first_day, MAX(a.day) AS last_day
FROM spend_rollup a
LEFT JOIN files f ON f.id = a.file_id
LEFT JOIN sessions s ON s.session_id = a.session_id
LEFT JOIN (SELECT session_id, MAX(name) AS name, MAX(COALESCE(NULLIF(task, ''), NULLIF(task_id, ''), name)) AS task
           FROM registry GROUP BY session_id) g ON g.session_id = a.session_id
GROUP BY a.day, a.project, f.repo, a.session_id, COALESCE(s.name, g.name), g.task;

-- VIEW spend_by_helper: spend of each helper type per day, project and session (helpers only)
-- example: SELECT helper, SUM(runs) AS runs, SUM(units) AS units, ROUND(SUM(usd), 2) AS usd FROM spend_by_helper WHERE day >= date('now', '-7 day') GROUP BY helper ORDER BY units DESC
-- `runs` counts helper runs of the row; a total over rows adds runs of different days (a run is one row's unless it crosses midnight).
CREATE VIEW spend_by_helper AS
SELECT a.day, a.project, f.repo, a.session_id, COALESCE(s.name, g.name) AS name, g.task, a.helper, a.model, SUM(a.runs) AS runs,
       SUM(a.messages) AS messages, SUM(a.tokens) AS tokens, SUM(a.units) AS units, SUM(a.usd) AS usd
FROM spend_rollup a
LEFT JOIN files f ON f.id = a.file_id
LEFT JOIN sessions s ON s.session_id = a.session_id
LEFT JOIN (SELECT session_id, MAX(name) AS name, MAX(COALESCE(NULLIF(task, ''), NULLIF(task_id, ''), name)) AS task
           FROM registry GROUP BY session_id) g ON g.session_id = a.session_id
WHERE a.helper_run = 1
GROUP BY a.day, a.project, f.repo, a.session_id, COALESCE(s.name, g.name), g.task, a.helper, a.model;

-- VIEW spend_by_skill: spend of the messages a skill is blamed for (attributionSkill) per day, project and session
-- example: SELECT skill, SUM(messages) AS messages, SUM(units) AS units, ROUND(SUM(usd), 2) AS usd FROM spend_by_skill WHERE day >= date('now', '-7 day') GROUP BY skill ORDER BY units DESC LIMIT 20
CREATE VIEW spend_by_skill AS
SELECT a.day, a.project, f.repo, a.session_id, COALESCE(s.name, g.name) AS name, g.task, a.skill, SUM(a.messages) AS messages,
       SUM(a.tokens) AS tokens, SUM(a.units) AS units, SUM(a.usd) AS usd
FROM spend_rollup a
LEFT JOIN files f ON f.id = a.file_id
LEFT JOIN sessions s ON s.session_id = a.session_id
LEFT JOIN (SELECT session_id, MAX(name) AS name, MAX(COALESCE(NULLIF(task, ''), NULLIF(task_id, ''), name)) AS task
           FROM registry GROUP BY session_id) g ON g.session_id = a.session_id
WHERE a.skill IS NOT NULL
GROUP BY a.day, a.project, f.repo, a.session_id, COALESCE(s.name, g.name), g.task, a.skill;

-- VIEW spend_by_tool: tool calls per day, project, session and tool: calls, errors, denials, result size, waiting time
-- example: SELECT tool, SUM(calls) AS calls, SUM(errors) AS errors, SUM(result_chars) AS result_chars, SUM(est_result_tokens) AS est_result_tokens FROM spend_by_tool WHERE day >= date('now', '-7 day') GROUP BY tool ORDER BY result_chars DESC LIMIT 20
-- There is no cost share per tool: a tool's result stays in the context and is read again by every later message, so any
-- split of the messages' cost between tools would be a guess. est_result_tokens = result_chars / 4 (ESTIMATE of the
-- context the results added); wait_s is the time between the call and its result.
CREATE VIEW spend_by_tool AS
SELECT substr(t.ts, 1, 10) AS day, t.project, t.session_id, s.name, t.tool, COUNT(*) AS calls, SUM(COALESCE(t.is_error, 0)) AS errors,
       SUM(t.denial IS NOT NULL) AS denials, SUM(COALESCE(t.result_chars, 0)) AS result_chars,
       SUM(COALESCE(t.result_chars, 0)) / 4 AS est_result_tokens,
       ROUND(SUM((julianday(t.result_ts) - julianday(t.ts)) * 86400), 1) AS wait_s
FROM tool_calls t LEFT JOIN sessions s ON s.session_id = t.session_id
WHERE t.dup = 0 GROUP BY substr(t.ts, 1, 10), t.project, t.session_id, s.name, t.tool;

-- VIEW session_overview: one row per session: names, project, registry status and task, parent, first and last time, cost, turns, wakes, compactions
-- example: SELECT name, project, status, task, first_ts, last_ts, messages, ROUND(units / 1e6, 1) AS m_units, ROUND(usd, 2) AS usd, turns, wakes, compactions FROM session_overview WHERE project = 'ClaudeDevKit' ORDER BY last_ts DESC LIMIT 10
-- names: every title the session had; name: the last one. turns: user turns that are not tool results (main session only;
-- a wake's message is one); owner_turns: those typed by a human. units and usd include the session's helpers.
CREATE VIEW session_overview AS
SELECT s.session_id, s.name, (SELECT group_concat(n.name, ' | ') FROM (SELECT DISTINCT name FROM session_names WHERE session_id = s.session_id) n) AS names,
       s.project, s.kind, s.entrypoint, g.status, g.task, g.reason, COALESCE(g.parent, s.parent_session) AS parent,
       s.first_ts, s.last_ts, g.started, g.ended, c.messages, c.tokens, c.units, c.usd, t.turns, t.owner_turns,
       COALESCE(w.wakes, 0) AS wakes, COALESCE(k.compactions, 0) AS compactions
FROM sessions s
LEFT JOIN (SELECT session_id, MAX(status) AS status, MAX(COALESCE(NULLIF(task, ''), NULLIF(task_id, ''), name)) AS task, MAX(reason) AS reason,
                  MAX(parent) AS parent, MIN(started) AS started, MAX(ended) AS ended FROM registry GROUP BY session_id) g
       ON g.session_id = s.session_id
LEFT JOIN (SELECT session_id, COUNT(*) AS messages, SUM(tokens) AS tokens, SUM(units) AS units, SUM(usd) AS usd
           FROM spend_rollup GROUP BY session_id) c ON c.session_id = s.session_id
LEFT JOIN (SELECT session_id, COUNT(*) AS turns, SUM(origin = 'human') AS owner_turns FROM turns
           WHERE is_result = 0 AND dup = 0 AND agent_id = '' GROUP BY session_id) t ON t.session_id = s.session_id
LEFT JOIN (SELECT session_id, COUNT(*) AS wakes FROM log_events WHERE kind = 'WAKE' GROUP BY session_id) w ON w.session_id = s.session_id
LEFT JOIN (SELECT session_id, COUNT(*) AS compactions FROM system_records WHERE kind = 'compact_boundary' AND dup = 0 GROUP BY session_id) k
       ON k.session_id = s.session_id;

-- VIEW wakes: every wake of a session (a WAKE log line, or a turn the session's own scheduled wake-up started): who woke it, whether it was taken, and what the turn it started cost
-- example: SELECT ts, name, cause, kinds, via, taken, from_name, from_kind, turn_units, ROUND(turn_usd, 2) AS turn_usd FROM wakes WHERE name = 'L: ClaudeDevKit' AND ts >= strftime('%Y-%m-%dT00:00:00Z', 'now', '-1 day') AND ts < strftime('%Y-%m-%dT00:00:00Z', 'now') ORDER BY ts
-- source: 'log' (a WAKE line of the watchdog) or 'schedule' (a turn with a wakeup_source: ScheduleWakeup or a loop). cause and
-- kinds are the watchdog's (event: stale, handoff, restart, limitnote, ...; move; ping; limit; note); via is the sender
-- of the send ('PC Service' when PC Service sent it; 'Pult' in rows before 2026-12-05). from_name / from_kind: the cross-session sender and its kind word in the turn
-- the wake started (the first message-like turn of the session within 2 hours of the line; NULL when none is found).
-- turn_units / turn_usd / turn_messages: messages of the session (its helpers' too) from that turn's start to the start of the
-- next turn. The session of a log line is a guess when session_guess = 1 (resolved by name).
CREATE VIEW wakes AS
SELECT e.ts, e.source, e.wake_id, e.name, e.session_id, e.session_guess, e.project, e.cause, e.kinds,
       (SELECT substr(l.detail, instr(l.detail, 'via ') + 4, instr(substr(l.detail, instr(l.detail, 'via ') + 4) || ' (', ' (') - 1)
        FROM log_events l WHERE e.source = 'log' AND l.kind = 'WAKE-SENT' AND l.name = e.name AND substr(l.detail, 1, length(e.wake_id)) = e.wake_id
          AND instr(l.detail, 'via ') > 0 LIMIT 1) AS via,
       (SELECT COUNT(*) FROM log_events l WHERE e.source = 'log' AND l.kind = 'WAKE-SENT' AND l.name = e.name
          AND substr(l.detail, 1, length(e.wake_id)) = e.wake_id) AS sends,
       CASE WHEN e.source = 'schedule' THEN 1 ELSE EXISTS (SELECT 1 FROM log_events l WHERE l.kind = 'WAKE-TAKEN' AND l.name = e.name
          AND substr(l.detail, 1, length(e.wake_id)) = e.wake_id) END AS taken,
       (SELECT COUNT(*) FROM log_events l WHERE e.source = 'log' AND l.kind = 'WAKE-FAILED' AND l.name = e.name
          AND substr(l.detail, 1, length(e.wake_id)) = e.wake_id) AS failures,
       e.turn_ts,
       (SELECT t.from_name FROM turns t WHERE t.session_id = e.session_id AND t.ts = e.turn_ts AND t.agent_id = '' AND t.is_result = 0 AND t.dup = 0 LIMIT 1) AS from_name,
       (SELECT t.from_kind FROM turns t WHERE t.session_id = e.session_id AND t.ts = e.turn_ts AND t.agent_id = '' AND t.is_result = 0 AND t.dup = 0 LIMIT 1) AS from_kind,
       (SELECT SUM(c.units) FROM message_units c WHERE c.session_id = e.session_id AND c.ts >= e.turn_ts
          AND (e.next_ts IS NULL OR c.ts < e.next_ts)) AS turn_units,
       (SELECT SUM(c.usd) FROM message_units c WHERE c.session_id = e.session_id AND c.ts >= e.turn_ts
          AND (e.next_ts IS NULL OR c.ts < e.next_ts)) AS turn_usd,
       (SELECT COUNT(*) FROM message_units c WHERE c.session_id = e.session_id AND c.ts >= e.turn_ts
          AND (e.next_ts IS NULL OR c.ts < e.next_ts)) AS turn_messages
FROM (SELECT d.*, (SELECT MIN(t.ts) FROM turns t WHERE t.session_id = d.session_id AND t.agent_id = '' AND t.is_result = 0
                     AND t.dup = 0 AND t.ts > d.turn_ts) AS next_ts
      FROM (SELECT w.ts, 'log' AS source, substr(w.detail, 1, instr(w.detail || ' ', ' ') - 1) AS wake_id, w.name, w.session_id,
                   w.session_guess, w.project,
                   CASE WHEN instr(w.detail, 'cause=') > 0 THEN substr(substr(w.detail, instr(w.detail, 'cause=') + 6) || ' ', 1,
                        instr(substr(w.detail, instr(w.detail, 'cause=') + 6) || ' ', ' ') - 1) END AS cause,
                   CASE WHEN instr(w.detail, 'kinds=') > 0 THEN substr(substr(w.detail, instr(w.detail, 'kinds=') + 6) || ' ', 1,
                        instr(substr(w.detail, instr(w.detail, 'kinds=') + 6) || ' ', ' ') - 1) END AS kinds,
                   (SELECT MIN(t.ts) FROM turns t WHERE t.session_id = w.session_id AND t.agent_id = '' AND t.is_result = 0 AND t.dup = 0
                      AND t.ts >= w.ts AND t.ts <= strftime('%Y-%m-%dT%H:%M:%SZ', w.ts, '+2 hours')
                      AND (t.from_name IS NOT NULL OR t.origin = 'peer' OR t.turn_origin = 'peer')) AS turn_ts
            FROM log_events w WHERE w.kind = 'WAKE'
            UNION ALL
            SELECT t.ts, 'schedule', NULL, s.name, t.session_id, NULL, t.project, t.wakeup_source, NULL, t.ts
            FROM turns t LEFT JOIN sessions s ON s.session_id = t.session_id
            WHERE t.wakeup_source IS NOT NULL AND t.dup = 0) d) e;

-- VIEW moves: handoffs, moves to a fresh context and restarts of sessions, from the watchdog's log and the live records
-- example: SELECT ts, source, kind, name, project, detail FROM moves WHERE ts >= strftime('%Y-%m-%dT00:00:00Z', 'now', '-7 day') ORDER BY ts DESC LIMIT 30
-- source 'log': a HANDOFF*, MOVE* or RESTART* line (detail: its rest, no free text); source 'live': a `handoff` or `restart`
-- record of sessions.py (kind = '<record kind>:<action>').
CREATE VIEW moves AS
SELECT ts, 'log' AS source, kind, name, session_id, project, try, detail FROM log_events
WHERE kind LIKE 'HANDOFF%' OR kind LIKE 'MOVE%' OR kind LIKE 'RESTART%'
UNION ALL
SELECT ts, 'live', kind || ':' || COALESCE(json_extract(data, '$.action'), ''), name, session_id, project, NULL, json_extract(data, '$.file')
FROM live_events WHERE kind IN ('handoff', 'restart');

-- VIEW limits: the account's limit readings with the local use between two readings and what it explains
-- example: SELECT ts, week_pct, rise, ROUND(local_usd, 2) AS local_usd, ROUND(explained_pct, 2) AS explained_pct, unexplained FROM limits WHERE ts >= strftime('%Y-%m-%dT00:00:00Z', 'now', '-2 day') ORDER BY ts
-- rise: points the week's per cent gained since the previous reading of the same week. local_usd: list-price weight of the
-- messages on this PC between the two readings. explained_pct = local_usd / 11 (ESTIMATE: about 11 USD of list price per
-- weekly 1%, measured). unexplained = 1: the rise is far above what the local use explains (see usage.py); then a part came
-- from use outside this PC or a run with no transcript.
CREATE VIEW limits AS
SELECT ts, source, week_pct, week_pct - prev_pct AS rise, five_hour_pct, strftime('%Y-%m-%dT%H:%M:%SZ', week_resets, 'unixepoch') AS week_resets_at,
       prev_ts, local_tokens, local_usd, local_usd / 11.0 AS explained_pct, unexplained, five_only
FROM (SELECT r.*, LAG(week_pct) OVER (PARTITION BY week_resets ORDER BY ts) AS prev_pct,
             LAG(ts) OVER (PARTITION BY week_resets ORDER BY ts) AS prev_ts FROM usage_readings r WHERE week_pct IS NOT NULL);

-- VIEW limit_rises: the readings where the weekly per cent rose, with the project that used the most in between
-- example: SELECT ts, prev_ts, rise, ROUND(local_usd, 2) AS local_usd, unexplained, top_project FROM limit_rises WHERE ts >= strftime('%Y-%m-%dT00:00:00Z', 'now', '-7 day') ORDER BY ts DESC
-- top_project: the project with the most units of messages between prev_ts and ts (empty when no message in between).
CREATE VIEW limit_rises AS
SELECT ts, prev_ts, week_pct, rise, local_tokens, local_usd, explained_pct, unexplained,
       (SELECT m.project FROM messages m CROSS JOIN model_rates r ON r.model = m.model WHERE m.dup = 0 AND m.ts > l.prev_ts AND m.ts <= l.ts
        GROUP BY m.project ORDER BY SUM(COALESCE(m.input, 0) * r.u_in + COALESCE(m.output, 0) * r.u_out + COALESCE(m.cache_read, 0) * r.u_cr
                                        + COALESCE(m.cache_write_5m, 0) * r.u_c5 + COALESCE(m.cache_write_1h, 0) * r.u_c1) DESC LIMIT 1) AS top_project
FROM limits l WHERE rise > 0;

-- VIEW corrections: the owner's corrections and re-asks, and redone work (problems of kind reask, mismatch, redone, task_redone)
-- example: SELECT ts, project, kind, place_kind, place, cost_units, status FROM corrections WHERE ts >= strftime('%Y-%m-%dT00:00:00Z', 'now', '-7 day') ORDER BY ts DESC LIMIT 30
CREATE VIEW corrections AS
SELECT p.ts, p.project, p.session_id, s.name, p.task, p.kind, p.place_kind, p.place, p.cost_units, p.cost_usd, p.detail, p.cause, p.fix, p.status
FROM problems p LEFT JOIN sessions s ON s.session_id = p.session_id
WHERE p.kind IN ('reask', 'mismatch', 'redone', 'task_redone');

-- VIEW api_spend: key-paid Claude API calls per day, project, key and model
-- example: SELECT project, api_key_name, model, SUM(calls) AS calls, ROUND(SUM(cost_usd), 2) AS usd FROM api_spend WHERE day >= date('now', '-30 day') GROUP BY project, api_key_name, model ORDER BY usd DESC
-- cost_usd: the logged cost, else the price file's. unpriced counts calls of a model with no price (their cost is missing from usd).
CREATE VIEW api_spend AS
SELECT substr(ts, 1, 10) AS day, project, api_key_name, model, COUNT(*) AS calls, SUM(batch) AS batch_calls, SUM(input) AS input,
       SUM(output) AS output, SUM(cache_read) AS cache_read, SUM(cache_write_5m + cache_write_1h) AS cache_write,
       SUM(cost_usd) AS cost_usd, SUM(cost_usd IS NULL) AS unpriced
FROM api_calls GROUP BY substr(ts, 1, 10), project, api_key_name, model;

-- VIEW problems_open: problems that wait for a cause or a fix (status new or known)
-- example: SELECT kind, place_kind, place, COUNT(*) AS n, SUM(cost_units) AS cost_units FROM problems_open GROUP BY kind, place_kind, place ORDER BY n DESC LIMIT 20
CREATE VIEW problems_open AS
SELECT p.id, p.key, p.ts, p.kind, p.project, p.session_id, s.name, p.agent_id, p.task, p.place_kind, p.place, p.cost_units, p.cost_usd,
       p.source, p.detail, p.reason, p.cause, p.fix, p.status, p.item
FROM problems p LEFT JOIN sessions s ON s.session_id = p.session_id WHERE p.status IN ('new', 'known');

-- VIEW problem_repeats: the same problem seen more than once: count by kind, place and cause (adds rows up: no project or ts filter; use `problems` for those)
-- example: SELECT kind, place_kind, place, cause, n, sessions, days, cost_units FROM problem_repeats ORDER BY n DESC LIMIT 20
-- n: rows; sessions and days: how many separate sessions and days they came from (a Lead and its helpers are one session);
-- open: rows still new or known. Only groups with n > 1.
CREATE VIEW problem_repeats AS
SELECT kind, place_kind, place, COALESCE(cause, '') AS cause, COUNT(*) AS n, COUNT(DISTINCT session_id) AS sessions,
       COUNT(DISTINCT substr(ts, 1, 10)) AS days, COUNT(DISTINCT project) AS projects, SUM(cost_units) AS cost_units,
       SUM(cost_usd) AS cost_usd, MIN(ts) AS first_ts, MAX(ts) AS last_ts, SUM(status IN ('new', 'known')) AS open
FROM problems GROUP BY kind, place_kind, place, COALESCE(cause, '') HAVING COUNT(*) > 1;

-- VIEW session_quality: the signs of how good each session's work was, one row per session and kind of sign
-- example: SELECT project, kind, COUNT(*) AS sessions, SUM(bad) AS bad, SUM(total) AS total FROM session_quality WHERE last_ts >= strftime('%Y-%m-%dT00:00:00Z', 'now', '-14 day') GROUP BY project, kind
-- kinds: test_run (failed runs of all runs with a known result), owner_level (the owner's messages that corrected the
-- session, of all his scored ones), bug_after_accept (bugs fixed later in the lines of this accepted task; total equals bad).
CREATE VIEW session_quality AS
SELECT q.session_id, s.name, q.project, q.kind, SUM(q.bad) AS bad, SUM(q.total) AS total, MIN(q.ts) AS first_ts, MAX(q.ts) AS last_ts
FROM quality_signals q LEFT JOIN sessions s ON s.session_id = q.session_id GROUP BY q.session_id, q.kind;

-- VIEW task_results: how each closed task ended (accepted, redone, cancelled) with the cost of its session
-- example: SELECT ts, project, name, task_id, outcome, attempts, ROUND(units / 1e6, 1) AS m_units, ROUND(usd, 2) AS usd FROM task_results ORDER BY ts DESC LIMIT 20
-- attempts: how many outcomes the same task id has (a redone task has more than one). units / usd: the session's own spend.
CREATE VIEW task_results AS
SELECT o.ts, o.project, o.session_id, o.name, o.task_id, o.outcome, o.reason,
       (SELECT COUNT(*) FROM task_outcomes q WHERE q.task_id = o.task_id) AS attempts,
       (SELECT SUM(c.units) FROM message_units c WHERE c.session_id = o.session_id) AS units,
       (SELECT SUM(c.usd) FROM message_units c WHERE c.session_id = o.session_id) AS usd
FROM task_outcomes o;

-- VIEW active_spans: when each session worked: its own turns, helper runs and background shell runs joined into spans that never overlap
-- example: SELECT name, COUNT(*) AS spans, ROUND(SUM(minutes), 1) AS active_min FROM active_spans WHERE project = 'ClaudeDevKit' AND ts >= strftime('%Y-%m-%dT00:00:00Z', 'now', '-7 day') GROUP BY session_id ORDER BY active_min DESC LIMIT 20
-- Time covered twice (a helper inside a turn, a `turn_duration` that covers the one before it) counts once, so SUM(minutes)
-- is the active time. A background run counts while it goes; a command that only serves something or waits for the owner
-- (tool_calls.stands, the live clock's rule) and a plain sleep timer (every call whose program is a sleep) do not. A run
-- with no known end is left out. A helper counts from its launch to its first finish notice (or for the result's
-- duration), and one whose meta says finished also by its own stretches: a message that continues it opens a new one, so
-- the idle time before it is left out. A notice of its own background run opens a new one only after a pause of over an
-- hour: a shorter one is the wait for that run, a longer one was a helper woken much later (seen up to 54 hours). The
-- store does not know a wait on the owner, so a run that goes on during one counts. start_day, end_day: julian days.
CREATE VIEW active_spans AS
SELECT strftime('%Y-%m-%dT%H:%M:%fZ', m.start_day) AS ts, strftime('%Y-%m-%dT%H:%M:%fZ', m.end_day) AS end_ts, s.project,
       m.session_id, s.name, (m.end_day - m.start_day) * 1440 AS minutes, m.start_day, m.end_day
FROM (SELECT session_id, MIN(start_day) AS start_day, MAX(end_day) AS end_day
      FROM (SELECT *, SUM(opens) OVER (PARTITION BY session_id ORDER BY start_day, end_day ROWS UNBOUNDED PRECEDING) AS span
            FROM (SELECT *, start_day > COALESCE(MAX(end_day) OVER (PARTITION BY session_id ORDER BY start_day, end_day
                                                 ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING), 0) AS opens
                  FROM (SELECT session_id, julianday(ts) - duration_ms / 86400000.0 AS start_day, julianday(ts) AS end_day
                        FROM system_records WHERE kind = 'turn_duration' AND dup = 0 AND agent_id = ''
                        UNION  -- not UNION ALL: equal rows would make the window order unsure
                        SELECT session_id, julianday(ts), COALESCE(julianday(end_ts), julianday(ts) + total_ms / 86400000.0)
                        FROM tool_calls WHERE dup = 0 AND agent_id = '' AND (tool IN ('Agent', 'Task') OR (background = 1
                             AND tool IN ('Bash', 'PowerShell') AND COALESCE(stands, 0) = 0 AND lower(COALESCE(target, '')) NOT IN ('sleep', 'start-sleep', 'timeout')))
                        UNION
                        SELECT session_id, day, COALESCE(LEAD(before) OVER (PARTITION BY session_id, agent_id ORDER BY day), last_day)
                        FROM (SELECT h.session_id, h.agent_id, julianday(t.ts) AS day, NULL AS before, julianday(h.last_ts) AS last_day
                              FROM helpers h CROSS JOIN tool_calls t ON t.call_id = h.call_id  -- CROSS: the other order scans helpers per call
                              WHERE t.session_id = h.session_id AND h.finished = 1 AND t.dup = 0 AND t.agent_id = '' AND t.tool IN ('Agent', 'Task')
                              UNION
                              SELECT w.session_id, w.agent_id, w.day, w.before, julianday(h.last_ts)
                              FROM (SELECT u.session_id, u.agent_id, u.origin, julianday(u.ts) AS day,  -- before: the helper's last message until then
                                           (SELECT julianday(COALESCE(m.last_ts, m.ts)) FROM messages m WHERE m.session_id = u.session_id
                                            AND m.agent_id = u.agent_id AND m.ts < u.ts ORDER BY m.ts DESC LIMIT 1) AS before
                                    FROM turns u WHERE u.agent_id <> '' AND u.dup = 0 AND u.is_result = 0 AND u.origin IS NOT NULL) w
                              JOIN helpers h ON h.agent_id = w.agent_id AND h.session_id = w.session_id AND h.finished = 1
                              WHERE w.before IS NOT NULL AND (w.origin <> 'task-notification' OR w.day - w.before > 1 / 24.0)
                                    AND EXISTS (SELECT 1 FROM tool_calls t WHERE t.call_id = h.call_id AND t.session_id = h.session_id
                                                AND t.dup = 0 AND t.agent_id = '' AND t.tool IN ('Agent', 'Task'))))
                  WHERE end_day > start_day))
      GROUP BY session_id, span) m
LEFT JOIN sessions s ON s.session_id = m.session_id;

-- VIEW estimate_misses: each estimate of a task's time beside the real active time after it, with a flag when it missed by 2 times or more
-- example: SELECT project, name, source, minutes, real_min, miss_2x FROM estimate_misses WHERE ts >= strftime('%Y-%m-%dT00:00:00Z', 'now', '-14 day') ORDER BY ts DESC LIMIT 20
-- real_min: the session's active time (`active_spans`) after the estimate, in minutes; a span that began before the
-- estimate counts from the estimate on. It is the whole task for the Lead's first estimate, the time left for a Manager's
-- report. miss_2x: 1 when real_min is 2 times the estimate or more, or half of it or less; NULL while the session has no
-- active time after the estimate. closed: 1 when the Lead recorded the task's outcome (only then is real_min final).
CREATE VIEW estimate_misses AS
SELECT e.ts, e.project, e.session_id, e.name, e.source, e.minutes, e.reason, r.real_min,
       CASE WHEN r.real_min IS NULL THEN NULL WHEN r.real_min >= 2 * e.minutes OR r.real_min * 2 <= e.minutes THEN 1 ELSE 0 END AS miss_2x,
       EXISTS (SELECT 1 FROM task_outcomes o WHERE o.session_id = e.session_id) AS closed
FROM task_estimates e
LEFT JOIN (SELECT q.id, ROUND(SUM(a.end_day - MAX(a.start_day, julianday(q.ts))) * 1440, 1) AS real_min FROM task_estimates q
           JOIN active_spans a ON a.session_id = q.session_id
                AND a.end_day > julianday(q.ts)  -- as times: '10:00:00Z' sorts after '10:00:00.5Z' as text
           GROUP BY q.id) r ON r.id = e.id;

-- VIEW helper_runs: every helper run with the call that launched it, its cost, the model asked and the model used
-- example: SELECT type, COUNT(*) AS runs, SUM(units) AS units, ROUND(SUM(usd), 2) AS usd, SUM(model_asked <> model_used) AS other_model FROM helper_runs WHERE first_ts >= strftime('%Y-%m-%dT00:00:00Z', 'now', '-7 day') GROUP BY type ORDER BY units DESC LIMIT 20
-- launch_*: the Agent call in the parent session that started it. model_asked / effort_asked: the call's own choice (the
-- helper's agent file may set one when the call set none: then the asked model is the one the run recorded). model_used:
-- the model the call's result says it ran on, else the one most of its messages ran on. wall_s: first to last message.
CREATE VIEW helper_runs AS
SELECT h.agent_id, h.session_id, s.name, s.project, h.type, h.depth, h.first_ts, h.last_ts, h.finished,
       ROUND((julianday(h.last_ts) - julianday(h.first_ts)) * 86400, 1) AS wall_s,
       t.call_id AS launch_call, t.ts AS launch_ts, t.tool AS launch_tool, t.target AS launch_type,
       COALESCE(json_extract(t.sub, '$.model'), h.model) AS model_asked, json_extract(t.sub, '$.effort') AS effort_asked,
       COALESCE(t.resolved_model, c.model_used) AS model_used, h.request_shape, t.total_tokens AS reported_tokens, t.total_ms AS reported_ms,
       c.messages, c.tokens, c.units, c.usd
FROM helpers h
LEFT JOIN sessions s ON s.session_id = h.session_id
LEFT JOIN tool_calls t ON t.call_id = h.call_id AND t.session_id = h.session_id AND t.dup = 0
LEFT JOIN (SELECT session_id, agent_id, COUNT(*) AS messages, SUM(tokens) AS tokens, SUM(units) AS units, SUM(usd) AS usd, MAX(model) AS model_used
           FROM message_units WHERE agent_id <> '' GROUP BY session_id, agent_id) c
       ON c.session_id = h.session_id AND c.agent_id = h.agent_id;

-- VIEW waits: how long each helper run and background shell command took, with its kind (helper type or 'shell') and label
-- example: SELECT kind, label, COUNT(*) AS runs, ROUND(AVG(seconds)) AS avg_s, ROUND(MIN(seconds)) AS min_s, ROUND(MAX(seconds)) AS max_s FROM waits WHERE project = 'Zhratva' AND ts >= strftime('%Y-%m-%dT00:00:00Z', 'now', '-14 day') GROUP BY kind, label ORDER BY runs DESC LIMIT 20
-- seconds: launch to the finish notice for a background run, else the result's own duration; NULL when neither is known.
-- `dev-kit-records wait-hint` gives the typical time of a kind from these rows (waits.py).
CREATE VIEW waits AS
SELECT t.file_id, t.call_id, t.ts, substr(t.ts, 1, 10) AS day, t.project, t.session_id, s.name,
       CASE WHEN t.tool IN ('Bash', 'PowerShell') THEN 'shell' ELSE COALESCE(t.target, 'general-purpose') END AS kind,
       t.label, t.background, t.end_ts, t.end_status,
       ROUND(CASE WHEN t.end_ts IS NOT NULL THEN (julianday(t.end_ts) - julianday(t.ts)) * 86400.0 ELSE t.total_ms / 1000.0 END, 1) AS seconds
FROM tool_calls t
LEFT JOIN sessions s ON s.session_id = t.session_id
WHERE t.dup = 0 AND (t.tool IN ('Agent', 'Task') OR (t.tool IN ('Bash', 'PowerShell') AND t.background = 1));

-- VIEW cold_cache: the cache that had to be written again (a miss reason, or a pause longer than the cache lives) with what it cost over a read
-- example: SELECT substr(ts, 1, 10) AS day, reason, COUNT(*) AS n, SUM(cost_units) AS cost_units, ROUND(SUM(cost_usd), 2) AS usd FROM cold_cache WHERE ts >= strftime('%Y-%m-%dT00:00:00Z', 'now', '-7 day') GROUP BY day, reason ORDER BY day DESC
-- The rows are the `cold_cache` problems derive.py found (rule in its docstring); place_kind helper or session. detail
-- holds reason (the miss reason, or 'pause'), gap_s, cache_write, cache_read.
CREATE VIEW cold_cache AS
SELECT p.ts, p.project, p.session_id, s.name, p.agent_id, p.place_kind, p.place, json_extract(p.detail, '$.reason') AS reason,
       json_extract(p.detail, '$.gap_s') AS gap_s, json_extract(p.detail, '$.cache_write') AS cache_write,
       json_extract(p.detail, '$.cache_read') AS cache_read, p.cost_units, p.cost_usd, p.status
FROM problems p LEFT JOIN sessions s ON s.session_id = p.session_id WHERE p.kind = 'cold_cache';

-- VIEW context_cost: what rules, skills, memory files and hooks loaded into contexts: loads and characters by kind and name
-- example: SELECT kind, name, loads, sessions, avg_chars, est_tokens FROM context_cost ORDER BY chars DESC LIMIT 20
-- est_tokens = chars / 4 per load (ESTIMATE). It is the size loaded, not the cost: a loaded text is read again from the
-- cache by every later message. Rows are per project too (a rule file has one name in many projects).
CREATE VIEW context_cost AS
SELECT kind, name, project, COUNT(*) AS loads, COUNT(DISTINCT session_id) AS sessions, SUM(chars) AS chars,
       SUM(chars) / COUNT(*) AS avg_chars, SUM(chars) / 4 AS est_tokens, MIN(ts) AS first_ts, MAX(ts) AS last_ts
FROM context_loads WHERE dup = 0 GROUP BY kind, name, project;

-- VIEW import_state: when the store was last filled, with its failures, and the files that failed
-- example: SELECT item, ts, n, detail FROM import_state
CREATE VIEW import_state AS
SELECT 'last_import' AS item, started AS ts, rows AS n, errors AS detail FROM import_runs WHERE id = (SELECT MAX(id) FROM import_runs)
UNION ALL
SELECT 'file_error', imported_at, NULL, path || ': ' || error FROM files WHERE error IS NOT NULL
UNION ALL
SELECT 'files', MAX(imported_at), SUM(n), group_concat(kind || '=' || n, ' ') FROM
  (SELECT kind, COUNT(*) AS n, MAX(imported_at) AS imported_at FROM files GROUP BY kind)
UNION ALL
SELECT 'derived', NULL, NULL, group_concat(name || '=' || value, ' ') FROM derive_state;

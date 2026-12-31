"""Claude token spend of the sessions: units, the share of the weekly limit, the weekly limit fit and the critical
problems. It reads the transcripts and uses no model.

    spend-kit session [--id SESSION_ID | --path TRANSCRIPT.jsonl] [--no-subagents]
                                                  the units of one session as a share of the weekly limit (see below)
    spend-kit write-session [--id SESSION_ID | --path TRANSCRIPT.jsonl] [--archive]
                                                  write the session's spend file `sessions/<session id>.json` (see below);
                                                  --archive: then the weekly archive line, if missing (see Stats)
    spend-kit stats [--detail projects|tasks|agents|skills] [--week -1] [--json]
                                                  where the current weekly limit went, as a chat table (see Stats);
                                                  --json: the same numbers as one JSON object (see Stats, JSON)
    spend-kit stats --days N [--project NAME] [--compare] [--json]
                                                  one project's share of the weekly limit over the last N days, per helper
                                                  and skill, with --compare against the N days before (see Stats, Project
                                                  and period)
    spend-kit critical [--days N]                 scan if not yet scanned today, then print the critical token problems
    spend-kit calibrate                           refit the weekly limit from the status line log and print the result
    spend-kit scan [--force] [--days N]           the scan of every transcript (once a day without --force)
    spend-kit scan --transcript PATH              only that transcript and its subagents
    spend-kit findings [--transcript PATH] [--days N]
                                                  scan, then print as JSON the spend findings no reader has taken yet
                                                  and the `## Spend` table lines (see Findings)
    spend-kit experiment next --type T [--task NAME]
                                                  pick and log the next variant of a type (a Manager at its start passes
                                                  its session name), print its effort word (see Experiments)
    spend-kit experiment stop|decide --type T --variant V --reason R
                                                  stop a variant / name the winner of a type
    spend-kit experiments [--json]                the status of every experiment type, as plain text (--json: see Experiments)
    spend-kit limit [--day DATE | --since TIME]   the units the weekly limit holds now, on a local day or on average since
    spend-kit units --path FILE --from N --to M   the units of the transcript lines in the byte range [N, M)
    spend-kit hook-end                            SessionEnd hook (JSON on stdin): write the ended session's spend file

The limit notices to the project leads are `limit_notices.py` of this plugin (its own CLI, run by the
Watcher); the status line is `spend-kit-statusline`; the API money client is `spend-kit-api`.

Token spend, in units (owner, 2026-11-19: a subscription, so no dollars; raw tokens mislead, cache reads are most of
them): 1 unit = one fresh Sonnet input token; per kind WEIGHTS (output 5, cache read 0.1, cache write 1.25 for 5 min
and 2 for 1 h), times MODEL_WEIGHTS by the message's model (Opus 1.5, Haiku 1/3; any other model 1). One message id
repeats on several lines with the same usage: it counts once per scan, and a line dated before the previous scan
started (a resumed session copies old lines) is not counted.

Folders: the spend-kit data folder (`spend_dir.py`: env SPEND_KIT_DIR, else `~/.claude/spend-kit`; the files it took
over from `~/.claude/dev-kit` are copied once, see there). Transcripts: every `*.jsonl` under env DEV_KIT_PROJECTS_DIR,
else `~/.claude/projects`, subagent ones in `<session>/subagents/` included. `state.json` keeps: `offsets` (a byte
offset per transcript, up to the last complete line), `last_scan`, `scan_started`, `titles` and `cwds` per
`project/session`, `daily` (per local day by message time, DAILY_KEPT days, and per session with its subagents summed: the
units and the waste in them, and the numbers of the waste signals below), `turns` (main turns so far per session),
`runs` (units of the last RUNS_KEPT runs per subagent type and model), `last_assistant`, `fit`, `fit_checked`,
`fit_windows`, `critical_shown`, `noted_days`, `signal_keys` (the signal events already counted, by key, with their
day), `flags` (the model mismatches and cheap steps redone of a day, per session), `recheck` (sessions with a helper
still running, read again by the next scan) and `pending` (the findings not yet taken by `findings`). It is read, changed and written only while `scan.lock` exists
(stale after LOCK_STALE_S); a transcript scan waits up to LOCK_WAIT_TRANSCRIPT_S and then does nothing, a full scan,
`critical`, `findings` and `calibrate` wait up to LOCK_WAIT_FULL_S. On the first full scan (no full scan yet) a file
last changed before `--days` days ago (default 1) that has no offset is skipped and its offset set to its size.

Waste is counted once per message, in this order:
- idle wake: the whole turn that a background task notification started (not a finished subagent) when it had at most
  IDLE_TEXT_CHARS of text, a re-armed background Bash and only IDLE_TOOLS calls (up to IDLE_MAX_CALLS): it did
  nothing but look and wait again;
- cold restart: the cache write of the first message of any other turn not started by the owner (a task notification,
  a peer or coordinator message) that came after the prompt cache lifetime (5 min after a 5-minute write, 60 min after
  a 1-hour write, as the previous message wrote it) since the previous message of that file;
- bloated context: the cache read above BLOAT_CONTEXT tokens of a message, at the cache read weight.
Waste signals (docs/features/catch-wasted-work.md; the rules are in `signals.py`, pure functions over the transcript
lines, used by the scan, the per-session file and `collect`). Each is found in the main transcript of a session and its
helper files (`<session>/subagents/agent-<id>.jsonl` with `agent-<id>.meta.json`: `agentType`, `toolUseId` of the
parent's `Agent` call, `description`, `finished`). A signal event has a key that does not change when the file grows;
the scan counts an event once (`signal_keys`) and puts it on the day of its time:
- re-ask: an owner message (a `user` line, not meta, no tool result, no slash command, `origin.kind` human) that, after
  `signals.cleaned` (no code, quote lines, table rows, «quoted» words), matches REASK_STRONG (the pattern of the retro's
  correction words), or REASK_SHORT (a bare «?», «що?», or a start with «ще раз» / «again»), or repeats a question: a
  `?`, 3 or more words of 3+ letters, Jaccard >= 0.6 of the word sets with one of the previous 3 owner messages. The
  first owner message of a session titled `M:`, `C:`, `Discuss:`, `Обговорення:`, `Design:`, `Do:` or `Interaction:` is the task and is skipped.
- rework of a re-ask: the units of the main messages from it to the next owner message (exclusive) plus the whole units
  of each helper file whose `toolUseId` is an `Agent` call of that span, a message id once. A re-ask is counted when
  first seen, with the span read so far.
- model and reasoning per run: the family with the most units and the `effort` field of the helper's first assistant
  line; per main session the family with the most units and the most common `effort` (the per-session file's `model`
  and `effort`). `model mismatch`: a finished run whose family (haiku < sonnet < opus < fable) or effort (low < medium
  < high < xhigh < max) ranks above its agent file's `model:` / `effort:` (`plugin:name` -> the plugin's
  `agents/name.md`, found like dev-kit's `narrow-agents.py` does, the plugin folder named by env
  SPEND_KIT_PLUGINS_DIR first and alone when set; a bare `name` -> `<cwd>/.claude/agents/name.md`, then
  `~/.claude/agents/name.md`; no file or `inherit`: no check). A run listed in the experiment log
  `<data folder>/experiments.jsonl` (one JSON per line: `tool_use_id`, `type`, `variant`, `model`, `effort`, `time`,
  `session`; written by the experiment hook, `signals.read_experiments`) is left out. `cheap step redone`: a finished
  run on Sonnet or Haiku, or with effort low, after which the next owner message is a re-ask or another `Agent` call of
  the same type with a description and a prompt of Jaccard >= 0.6 each comes before it and starts after the run's tool result (a parallel
  launch is not a redo).
- duplicated work (units are an estimate): (1) a file read (`Read` `file_path`, resolved, lowercase, forward slashes) by
  2 or more helper runs; (2) a file the main chain reads after a helper that read it has finished; (3) an `Agent` call
  with the type, a description and a prompt (Jaccard >= 0.6 each) of an earlier finished one. Units of (1) and (2): the duplicate read's
  result size in characters / 4 as tokens, at the 5-minute cache write weight times the reader's model weight; of (3):
  the whole units of the repeated run. Reads of the files every agent is told to read (`CLAUDE.md`,
  `.claude/dev-kit.md`, any `SKILL.md`, `agents/*.md`, `rules-subscription.md`, `claude-facts.md`, `messages.md`) are
  left out of (1) and (2).
A run counts as finished when its meta says so or its file did not grow for 10 minutes. The scan reads a session whenever
one of its files grew (and the sessions in `recheck`), so it reads each such main file and its helpers whole.
Noise floor: a model mismatch or cheap step redone is a finding line and a count in `stats` only when its units are
NOTE_WASTE_PCT of the weekly limit or more; duplicated work when the session's day reaches it together. Every re-ask
counts, whatever its share: the `reasks` and `rework` of the day row, the `rework` finding of each session-day with a
re-ask, the count in `stats`. The cause shares in `stats` sum every event.

Problem records (docs/features/ask-one-store-of-records.md; `record_events.py`): the scan also appends to the store's live file
one `problem` line per new signal event (below the noise floor too), long session, opus coder run, finished day with a
token spend or waste problem, and experiment alarm. Keys: `<project folder>/<session>|<event key>` (a re-ask:
`reask|<session>|<line of the owner's message>`, the key the retro slot's plugin gives to the same message),
`...|long_session`, `...|opus_coder|<helper file>`, `...|token_spend|<date>`, `...|token_waste|<date>`,
`experiment_alarm|<type>|<variant>`.

Experiments (docs/features/catch-wasted-work.md; the types, state, pick log and rules are `experiments.py`, the pick
hook for helpers is `hooks/experiment.py`): two variants of one helper or Manager kind alternate by run (a Manager: by
task), each pick logged with its variant in `<data folder>/experiments.jsonl` (the file the model-mismatch check reads).
The daily count runs inside the full scan (the one `findings` forces), never as a scheduler of its own: it joins the log
to the transcripts (a helper pick to the helper file whose `meta.json` `toolUseId` is the pick's `tool_use_id`, in the
pick's session; a Manager pick to the session whose title is its `task`) and counts, per variant, the finished runs,
their units (a Manager: the session with its helpers) and the signs after them: in the parent session after a helper's
tool result and before the next owner message a re-ask, another `Agent` launch of the same type, a failed check (a
Bash or PowerShell result with `is_error` whose command matches `test|lint|check|pytest|unittest`); a Manager run's
signs are the session's re-asks and failed checks. With 3 or more runs of each variant a variant is alarming when its
signs per run are 2 times the other's or more with at least 2 signs, or its units per run 1.5 times the other's or more:
a packet `<data folder>/experiment-packets/<type with : as ->-<variant>-<date>.md` (the numbers, and per run its
transcript, helper file and signs with line numbers and excerpts, about 40 lines) is written and the finding
`experiment alarm` is added: `<type> <variant>: <signs>/<runs> signs, <units per run> units per run vs <other variant>
<...>; packet: <path>; X% of the weekly limit` (X: the units of that variant's runs), once for a run count. With USUAL_MIN or
more runs of each variant one finding `experiment result` with both variants' numbers, once per type until decided.
Both carry the session, title and cwd of the type's newest run. `experiments --json` prints the status as a JSON list, one
object per type: `{"type", "old", "variants": [{"variant", "runs", "units_per_run", "signs_per_run"}], "stopped":
{variant: reason}, "decided": variant or null, "reason"}`. A caller's dearer model for a helper is left alone, a cheaper one is overridden;
a context-heavy helper (CONTEXT_HEAVY) whose model is Opus or Fable is reset to its file's model by the hook.

A session's day is a problem when it spent NOTE_SPEND_PCT or wasted NOTE_WASTE_PCT of the weekly limit
(`Limits`: the size that held on that day; one place), and critical from
CRITICAL_SPEND_PCT or CRITICAL_WASTE_PCT. `critical` prints, for today and CRITICAL_DAYS days before, one line per
critical problem not shown before, or grown to CRITICAL_GROWTH times the share shown (shown shares are kept in
`state.json`; nothing else touches them), biggest first, nothing when none:

    critical | <project> | <session title (id8)> | <date> | spent 2.4% of the weekly limit (16.6M units)
    critical | <project> | <session title (id8)> | <date> | wasted 0.6% of the weekly limit: idle wakes 0.60% (11),
        cold restarts 0.00%, bloated context 0.00%[ (was 0.5% when last shown)]

(each on one line.)

Findings (for a reader such as the rules plugin's retro, which runs `spend-kit findings` as a command and imports
nothing): each scan adds lines to `pending` in the format `- <project folder> | <session title (first 8 of its id)> or
<session id>[ / subagent <type>] | <kind> | <detail>` for these kinds, and `findings` prints them (then clears them) as
`{"findings": [{"session": "<project folder>/<session id>", "title": "...", "cwd": "...", "line": "- ..."}], "table":
["..."]}`:
- `long session`: a main transcript with LONG_TURNS or more main turns so far (an owner or injected message that is
  not a tool result; the total is kept in `state.json`), with this scan's units per turn against the median of the
  sessions under SHORT_TURNS turns (only with USUAL_MIN or more of them);
- `opus coder`: a coder subagent run on Opus, with its units against the usual Sonnet coder run (only with USUAL_MIN
  or more such runs kept); a run listed in the experiment log is left out (the experiment chose its model);
- `token spend` / `token waste`: when a scan runs on a later day, each finished day's problems, once per day:
  `<date>: <detail>[; critical]`;
- the waste signals, when a scan runs on a later day, never critical, each detail with `X% of the weekly limit` in the
  number format of the lines above (the retro sums the numbers before `% of the weekly limit`): `rework` per session per
  finished day with a re-ask: `<date>: N re-asks, rework X% of the weekly limit (U units)`; `model mismatch` per run:
  `<type> ran on <Model> <effort>, its file says <model> <effort>; X% of the weekly limit`; `cheap step redone` per run:
  `<type> ran on <Model> <effort>, then its step was redone; X% of the weekly limit`; `duplicate work` per session per
  finished day: `<date>: N files read by 2+ helpers, M read again by the session, K repeated launches; ~X% of the weekly
  limit, estimate`.
The `table` lines are the `## Spend` section of a full scan (sessions by title, subagents by type and model). "Usual" is
the median units per run of one subagent type on one model over the last RUNS_KEPT runs, shown only with USUAL_MIN or
more runs.

The weekly limit in units is fitted from the status line log (`usage-log.jsonl`, written by `spend-kit-statusline`):
its readings are grouped by weekly window (`week_resets`); in each window the first and last reading give the per cent
used between them, and the units are those of all assistant messages of ALL transcripts (every project, subagents
included, a message id once) dated after the first reading up to the last (the per cent is account-wide). limit = units
* 100 / per cent, summed over the windows with a positive delta, used when the deltas total FIT_MIN_POINTS or more
points; else the last fit stays, else the seed. Reset times under an hour apart are one window; readings without a
numeric reset time, windows that began over FIT_DAYS days ago and windows that began before the oldest transcript file
are left out (deleted transcripts would drag the limit down). The units of a closed window (a later window has
readings) are kept in `state.json` (`fit_windows`), so a refit reads only the transcripts of the current window. `scan`
refits when the log has readings newer than the last check, `calibrate` always does.

The limit has more than one size: during an offer of OFFERS (Claude counts usage lower for some days) it holds more units.
The windows are cut at an offer's start and end; the usual size (`fit`) comes from the spans outside offers, an offer's
(`offer_fits`, by its start date) from the spans inside it, with the same FIT_MIN_POINTS; without a fit an offer has the
usual size times its factor. Every share counts a message with the size that held at its time (`Limits`, `Share`; a per-day
total: the size at that day's local noon), and a `limit_units` beside a share is the mean size that gives it. A new offer is
one line in OFFERS; its end needs no step. `limit` prints the units of the limit now, on a local day (`--day DATE`) or as
the mean since a time (`--since ISO`), for a reader that has units and needs a share.

`session` sums the units of one session (default: env CLAUDE_CODE_SESSION_ID; `--path` names a transcript file) over
its transcript and its subagents (`<session>/subagents/*.jsonl`, left out by `--no-subagents`), a message id once,
with the scan's weights, and prints the share of the weekly limit, the one an agent quotes in a report:

    ~2.3% of the weekly limit, estimate
    main 1.1%, subagents 1.2% (4 runs); 15.9M units; limit 690M units (fit 2026-11-20)

It reads no state but the fits and changes nothing. Exit code 2 when the session or its file is not found.

The per-session spend file (`sessions-file`): `write-session` (and the SessionEnd hook, which starts it detached and
returns at once) writes `<data folder>/sessions/<session id>.json`, replaced whole each time, files older than
SESSIONS_KEPT_DAYS deleted. Other plugins read it, never import this script:

    {"v": 1, "session": "<id>", "written": "<UTC ISO>", "title": "...", "cwd": "...", "units": 15900000,
     "share_pct": 2.3, "limit_units": 690000000, "limit_date": "2026-11-20",
     "main": {"units": 8000000, "share_pct": 1.1, "turns": 120},
     "subagents": {"units": 7900000, "share_pct": 1.2, "runs": [{"type": "dev-kit:coder", "model": "sonnet", "units": 1000}]},
     "models": {"opus": 1000, "sonnet": 2000},
     "waste": {"units": 100, "share_pct": 0.01, "idle": 60, "cold": 30, "bloat": 10, "wakes": 2},
     "rework": {"units": 2000, "share_pct": 0.3, "reasks": 2}, "model": "opus", "effort": "medium"}

(each subagent run also has `effort` when its file names one; `model` and `effort` are the session's own, `null` when
unknown; `rework` is the rework of the re-asks above, whole session.)

Stats (`stats`, docs/features/limit-usage-stats.md): a text table of where the current weekly limit went, for a project
lead to paste in chat. The window is the newest status line reading's `week_resets` minus 7 days up to it (no reading:
the last 7 days); the header's per cent is that reading's, the one the Claude app shows (none: units / the weekly
limit). Every assistant message of ALL transcripts dated in the window counts (subagents included, a message id once,
the scan's weights; files last changed before the window are skipped) and goes to a project (the repository of the
main session's folder), a task (`project · session title`; a subagent counts to its parent session), an agent
(`type · Model`, one run per subagent file) and, roughly, a skill (the units of the main messages from a Skill tool
call or a `/command` launch to the next owner message). A share is the units over the weekly limit, scaled so
that the projects add up to the header's per cent. Groups: Проєкти, Задачі (top 5), Агенти (top 5), Скіли (приблизно, top 5);
`--detail` prints one group in full, agents with runs and the usual (median) units per run. Before the groups (not in
a `--detail` view) the block «Куди пішли токени» shows where the units went by cause, one line each with its share of the
window's units and, next to it, the share of the same cause in the newest archived week (`немає даних` when that line
has no `causes`), then one line with the counts:

    Куди пішли токени
      Великий контекст      31%  (минулого тижня 35%)
      ...
      Перепитування 6, модель вище за файл 3, повтори кроку 1, дубльована робота 4

The causes (`collect`'s `causes`, in units; wider than the waste definitions above, which stay as they are for `critical`
and the `token waste` findings): `large context` (the whole units of every message, main and helper, whose prompt - input
+ cache read + cache write tokens - is above LARGE_PROMPT), `cold restarts` (the cache-write units of the first message
of any turn, the owner's too, that came after the cache lifetime since the previous message of that file: 5 min after a
5-minute write, 60 after a 1-hour write), `expensive models` (units of helper runs whose model is Opus or Fable), `duplicated
work` (the estimate above) and `rework` (the rework units above). Their shares are of the window's units and may add
up to more than 100%: one message can be in several causes (a cold restart inside a re-ask's span). `counts`: re-asks,
model mismatches, cheap steps redone, duplicate-work cases. The signals of a window are those whose time is in it. Every
closed window of the status line log that ended at most ARCHIVE_MAX_AGE_DAYS days ago and is not in the file yet (so a
run after several quiet weeks writes each missing one, oldest first) is
appended once to `<data folder>/weekly.jsonl`, never cut (Claude deletes transcripts after 30 days), by `stats` and by
the detached run of the SessionEnd hook (`write-session --archive`), under `weekly.lock`:

    {"v": 1, "start": "<UTC ISO>", "end": "<UTC ISO>", "pct": 95.0, "units": 549000000, "limit_units": 549000000,
     "shares": {"projects": {"ClaudeDevKit": 0.1}, "tasks": {}, "agents": {}, "skills": {}},
     "projects": {"ClaudeDevKit": 1000}, "tasks": {"ClaudeDevKit · title": 1000},
     "agents": {"coder · Sonnet": {"units": 1000, "runs": 3, "usual": 300}}, "skills": {"fix-bug": 100},
     "causes": {"large context": 100, "cold restarts": 0, "expensive models": 50, "duplicated work": 20, "rework": 10},
     "counts": {"reasks": 6, "mismatches": 3, "redone": 1, "duplicates": 4}}

(`shares`, per cent of the limit by the units, is optional: without it the units count at one size. `causes` and `counts`
are optional: lines archived before them have neither. `stats --week` then counts them from the
transcripts of that window when any are still kept, with `collect`, and shows them; the archived line is not rewritten,
the file stays append-only. No transcripts left: the week shows without them.)

`stats --week -1` prints the newest archived week in the same table, -2 the one before (the causes block compares with
the week before it); exit code 2 when it is not there.

JSON (`stats --json`, for a reader such as the rules plugin's `weekly` report, which runs the command and imports nothing;
with `--week` as above, `--detail` is not allowed with it): one object with the shares already computed (a share is in
per cent of the weekly limit, as in the table; `causes` shares are per cent of the window's units, as in the table):

    {"v": 1, "closed": false, "start": "<UTC ISO>", "end": "<UTC ISO>", "pct": 85.0, "estimated": false, "units": 549000000,
     "causes": [{"key": "large context", "name": "Великий контекст", "share": 42.1, "before": 35.0 or null}, ...] or null,
     "counts": {"reasks": 6, "mismatches": 3, "redone": 1, "duplicates": 4} or null,
     "projects": [{"name": "Zhratva", "share": 31.2}], "tasks": [{"name": "M: title", "project": "Zhratva", "share": 9.1}],
     "agents": [{"type": "coder", "model": "Sonnet", "share": 7.2, "runs": 29}], "skills": [{"name": "manager", "share": 9.0}],
     "current": {"start": "<UTC ISO>", "end": "<UTC ISO>", "pct": 12.0 or null}}

`pct` is the header's per cent, or (`estimated` true) the one computed from the units and the weekly limit; `closed` is
true for an archived week (`--week` below 0); every list is largest first, in full, with the groups' empty rows left out;
`causes` is null for a week archived before the signals, `before` the same cause's share in the week before this one
(null when that week is not archived or has no causes); a window with no units has empty lists and null `causes`.
`current` is the current window of the status line log (its per cent is null when no reading of it exists yet).

Project and period (`stats --days N [--project NAME] [--compare] [--json]`, for a reader such as the rules plugin's retro
that asks what one project spent): `--days` replaces the weekly window with the last N days up to now (N above 0, may
be a fraction); `--project` keeps only the transcripts of the project of that name, as the Проєкти group names it (a
worktree counts to its repository; case ignored; no such project: no units); without it every project counts.
`--project` and `--compare` need `--days`; `--days` has no `--week` or `--detail`. Nothing of the weekly table is shown:
the output is the share of the weekly limit, always units over the limit in units (there is no status line per cent for
such a window, so it is an estimate), then the helpers (`type · Model`: share, runs, units per run) and the skills
(share, launches that have units in the window, units; roughly, as above) of that window, each largest first, and
`Найбільше`: the helper or skill with the most units. With `--compare` the same numbers for the N days before (window
[now - 2N, now - N)) follow, and a helper whose units per run are above the previous period's is marked `зросло` (a helper
not in the previous period has `раніше не було`). The previous period reaches only as far as the transcripts do: Claude
deletes them after about 30 days, so N above about 15 days (two windows in 30) has a thin or empty previous period (an
empty one prints `витрат не знайдено`); the per-session spend files `sessions/<id>.json` last SESSIONS_KEPT_DAYS (60) days
but hold no per-skill or per-helper-run split, so they do not extend it. `--json`:

    {"v": 1, "project": "Alpha" or null, "days": 7.0, "compare": true, "start": "<UTC ISO>", "end": "<UTC ISO>",
     "limit_units": 690000000, "units": 120000000, "share": 17.4,
     "helpers": [{"type": "coder", "model": "Opus", "units": 60000000, "share": 8.7, "runs": 3, "per_run": 20000000,
                  "before": {"units": 15000000, "runs": 1, "per_run": 15000000} or null, "grew": true}],
     "skills": [{"name": "fix-bug", "units": 40000000, "share": 5.8, "runs": 2,
                 "before": {"units": 30000000, "runs": 1} or null}],
     "biggest": {"kind": "helper" or "skill", "name": "coder · Opus", "units": 60000000, "share": 8.7} or null,
     "previous": {"start": "<UTC ISO>", "end": "<UTC ISO>", "units": 90000000, "share": 13.0} or null}

(`before` and `previous` are null without `--compare`; `grew` is false then. Shares are per cent of the weekly limit. A
unit is counted once: a helper's units come from its own subagent file, a skill's only from the main session's, so the
retro report's «Решта роботи» row is the total minus the helpers and skills shown.)

Store (docs/features/ask-one-store-of-records.md; `records_client.py`): `stats` and the limit fit take the numbers of a message
(its time, tokens, model), the titles, the skill launches and the turn starts from dev-kit's store of records, and read a
transcript only where the store does not have the whole file (or is not there at all): the numbers are the same. The window,
the order of the files, `a message id once` and the files that still exist stay decided here. Read from the transcripts as
before: the waste signals (they need the conversation's words), the scan, `session`, `write-session` with its archive line,
`units`.

Exit codes: 0 done, 1 busy (calibrate), 2 bad arguments, no session or no archived week.
"""
import argparse
import contextlib
import datetime
import itertools
import json
import os
import re
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # the launcher runs this file with runpy, which adds nothing
import experiments  # noqa: E402  the experiment state, pick log and rules
import record_events  # noqa: E402  the problem lines for the store of records
import records_client  # noqa: E402  the questions to the store of records
import signals # noqa: E402  the waste signals: re-asks, model against agent file, duplicated work
import spend_dir  # noqa: E402  the data folder and the one-time move from dev-kit
import statusline  # noqa: E402  the status line script owns the usage log file

PROJECTS_ENV = "DEV_KIT_PROJECTS_DIR"
LOCK_NAME = "scan.lock"
LOCK_STALE_S = 600
LOCK_WAIT_TRANSCRIPT_S = 5
LOCK_WAIT_FULL_S = 60
WINDOWS = os.name == "nt"
CREATE_NO_WINDOW = 0x08000000
CREATE_NEW_PROCESS_GROUP = 0x00000200
CREATE_BREAKAWAY_FROM_JOB = 0x01000000
DETAIL_CHARS = 160
WEIGHTS = {"input": 1, "output": 5, "cache_read": 0.1, "cache_5m": 1.25, "cache_1h": 2}
MODEL_WEIGHTS = {"opus": 1.5, "sonnet": 1, "haiku": 1 / 3}  # matched as a part of the model id; Opus set from the
# owner's subscription meter (`/usage`, two 5-hour windows on 2026-11-19/20, fit 1.2-1.8), docs/findings/token-weights-and-weekly-limit.md
LONG_TURNS = 100
SHORT_TURNS = 50
USUAL_MIN = 10
RUNS_KEPT = 50
SPEND_ROWS = 15
WEEKLY_LIMIT_UNITS = 690e6  # the seed of the weekly limit in units: a hand fit at Opus weight 1.5 from `/usage` on
WEEKLY_LIMIT_DATE = "2026-11-20"  # 2026-11-20 (docs/findings/token-weights-and-weekly-limit.md; about 30% uncertain). The
# fit from the status line log (usage-log.jsonl, see `fit_limit`) replaces it once it has FIT_MIN_POINTS points
OFFERS = (  # times when Claude counts usage lower: (start, end, how many times more units the weekly limit holds)
    (datetime.datetime(2026, 12, 21, 19, tzinfo=datetime.timezone.utc),  # half usage, help center article 19096155. It says
     datetime.datetime(2027, 1, 4, 0, tzinfo=datetime.timezone.utc), 1.6),  # 2; the log gave 1.6 (7.3M units per 1% before,
)  # 11.5M during it; the finding above). The factor is only the seed: each offer gets its own fit (see `fit_limit`)
FIT_MIN_POINTS = 10  # the weekly per cent points the log must span, summed over windows, before the fit is used
FIT_DAYS = 28  # only windows that began within this many days count: older transcripts are deleted
WINDOW_ROUND_S = statusline.SAME_WINDOW_S  # reset times of one weekly window differing by less are one window
CRITICAL_SPEND_PCT = 2.0  # a session's day: spent this share of the weekly limit, or ...
CRITICAL_WASTE_PCT = 0.5  # ... wasted this share (idle wakes, cold restarts, bloated context)
NOTE_SPEND_PCT = 0.5  # below the critical shares but from these: a priority item for a reader of the findings
NOTE_WASTE_PCT = 0.1
CRITICAL_DAYS = 2  # `critical` looks at today and the days before it up to this many
CRITICAL_GROWTH = 1.25  # a shown critical problem is shown again when it grew to this many times what was shown
IDLE_TEXT_CHARS = 500  # a wake turn (task notification) with at most this much text, a re-arm and only look-up tools
IDLE_MAX_CALLS = 8  # (IDLE_TOOLS) calls is idle: it re-armed a watcher and acted on nothing
IDLE_TOOLS = {"Bash", "PowerShell", "ListAgents", "Read", "Grep", "Glob", "CronList"}
WAKE_ORIGINS = {"task-notification", "agent-notification", "peer", "coordinator"}  # turn starts not by the owner
BLOAT_CONTEXT = 300_000  # the cache read above this many tokens in one message counts as bloated context
LARGE_PROMPT = 200_000  # a message whose prompt (input + cache read + cache write tokens) is above this is `large context` in `stats`
COLD_TTL_MIN = {"5m": 5, "1h": 60}  # the prompt cache lifetime by write kind
DAILY_KEPT = 14  # days of per-session units kept in `state.json`
WEEK = datetime.timedelta(days=7)
WEEKLY_NAME = "weekly.jsonl"  # the never-cut archive of closed weekly windows (see the module doc, Stats)
WEEKLY_LOCK = "weekly.lock"
ARCHIVE_MAX_AGE_DAYS = 21  # a window that ended longer ago is not archived: its transcripts are partly deleted
STATS_TOP = 5  # rows of the tasks and skills groups of `stats` without --detail
MODEL_NAMES = ("opus", "sonnet", "haiku", "fable")  # the model families `stats` names
COMMAND_NAME = re.compile(r"<command-name>/?([^<\s]+)</command-name>")
BUILTIN_COMMANDS = {"compact", "clear", "model", "help", "exit", "resume", "config", "cost", "usage", "status",
                    "context", "memory", "init", "login", "logout", "rewind", "agents", "mcp", "hooks", "doctor"}
PENDING_KEPT = 300  # findings kept for a reader that does not come
PENDING_DAYS = 14
SESSIONS_KEPT_DAYS = 60  # per-session spend files older than this are deleted
STATE_KEYS_FROM_RETRO = ("offsets", "last_assistant", "titles", "last_scan", "scan_started", "daily", "turns", "runs",
                         "fit", "fit_checked", "fit_windows", "critical_shown", "noted_days")  # the token part of the
# retro's old `state.json` (`~/.claude/dev-kit/retro/state.json`), copied once into the new state


def projects_dir():
    return Path(os.environ[PROJECTS_ENV]) if os.environ.get(PROJECTS_ENV) else Path.home() / ".claude" / "projects"


def today():
    return datetime.date.today().isoformat()


def now_utc():
    return datetime.datetime.now(datetime.timezone.utc)


def parse_time(value):
    try:
        return datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (AttributeError, ValueError):
        return None


def number(value):
    return value if isinstance(value, (int, float)) else 0


def short(text):
    text = " ".join(str(text).split())
    return text if len(text) <= DETAIL_CHARS else text[:DETAIL_CHARS - 3] + "..."


# ---------------------------------------------------------------- state and locks

write_json = spend_dir.write_json


def migrate_state(folder):
    """Once, when the new `state.json` is missing: the token part of the retro's old state (see spend_dir)."""
    old = spend_dir.old_dir()
    if old is None or (folder / "state.json").exists():
        return
    try:
        data = json.loads((old / "retro" / "state.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return
    if isinstance(data, dict):
        kept = {key: data[key] for key in STATE_KEYS_FROM_RETRO if key in data}
        if kept:
            write_json(folder / "state.json", kept)


def load_state(folder):
    """The state (offsets, per-day units, the fit); read-modify-write it only under `scan_lock`."""
    try:
        state = json.loads((folder / "state.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        state = {}
    if not isinstance(state, dict):
        state = {}
    state.setdefault("offsets", {})
    state.setdefault("last_scan", "")
    return state


def save_state(folder, state):
    write_json(folder / "state.json", state)


lock_age = spend_dir.lock_age  # the lock files and the atomic JSON write live in `spend_dir.py` (the experiments use them too)
file_lock = spend_dir.file_lock


def scan_lock(folder, wait):
    return file_lock(folder / LOCK_NAME, wait, LOCK_STALE_S)


def read_new_lines(path, offset):
    """The complete lines appended after `offset`, and the offset after the last complete line."""
    try:
        with open(path, "rb") as handle:
            handle.seek(offset)
            data = handle.read()
    except OSError:
        return [], offset
    end = data.rfind(b"\n")
    if end < 0:
        return [], offset
    return data[:end + 1].splitlines(), offset + end + 1


def launch_id(path):
    """The id of the `Agent` call a subagent's transcript answers (`toolUseId` of its `meta.json`), else None."""
    try:
        meta = json.loads(path.with_suffix(".meta.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return meta.get("toolUseId") if isinstance(meta, dict) else None


def session_label(path, root):
    """(project folder, session key, label) of a transcript path; a subagent's key is its parent session."""
    rel = path.relative_to(root).parts
    project = rel[0] if len(rel) > 1 else ""
    if "subagents" in rel:
        session = rel[rel.index("subagents") - 1]
        kind = "subagent"
        meta = path.with_suffix(".meta.json")
        try:
            kind = "subagent " + str(json.loads(meta.read_text(encoding="utf-8")).get("agentType") or "").strip()
        except (OSError, ValueError):
            pass
        return project, session, kind.strip()
    return project, path.stem, ""


# ---------------------------------------------------------------- units and waste

def model_family(model):
    model = str(model or "").lower()
    return next((family for family in MODEL_WEIGHTS if family in model), "other")


def cache_writes(usage):
    """(5-minute, 1-hour) cache write tokens of one message's usage."""
    cache = usage.get("cache_creation") if isinstance(usage.get("cache_creation"), dict) else None
    if cache:
        return number(cache.get("ephemeral_5m_input_tokens")), number(cache.get("ephemeral_1h_input_tokens"))
    return number(usage.get("cache_creation_input_tokens")), 0


def units_of(usage, model):
    """The units of one message's usage."""
    five, hour = cache_writes(usage)
    raw = (number(usage.get("input_tokens")) * WEIGHTS["input"] + number(usage.get("output_tokens")) * WEIGHTS["output"]
           + number(usage.get("cache_read_input_tokens")) * WEIGHTS["cache_read"]
           + five * WEIGHTS["cache_5m"] + hour * WEIGHTS["cache_1h"])
    return raw * MODEL_WEIGHTS.get(model_family(model), 1)


PRICING = signals.Pricing(units_of, lambda model: MODEL_WEIGHTS.get(model_family(model), 1), WEIGHTS["cache_5m"])


def waste_of(usage, model):
    """(cache write units, units of the cache read above BLOAT_CONTEXT) of one message."""
    five, hour = cache_writes(usage)
    weight = MODEL_WEIGHTS.get(model_family(model), 1)
    over = max(0, number(usage.get("cache_read_input_tokens")) - BLOAT_CONTEXT)
    return (five * WEIGHTS["cache_5m"] + hour * WEIGHTS["cache_1h"]) * weight, over * WEIGHTS["cache_read"] * weight


def new_turn(origin):
    return {"origin": origin, "msgs": [], "text": 0, "calls": 0, "rearms": 0, "acts": 0, "assistant": False}


def day_row(days, stamp):
    """The row of the local date of `stamp` in a per-day table of units."""
    day = (stamp or now_utc()).astimezone().date().isoformat()
    return days.setdefault(day, {"units": 0.0, "idle": 0.0, "cold": 0.0, "bloat": 0.0, "wakes": 0})


def close_turn(turn, days):
    """Add a finished turn's units to the per-day table, and the waste in them (see the module doc)."""
    idle = (turn["origin"] == "task-notification" and turn["text"] <= IDLE_TEXT_CHARS
            and turn["calls"] <= IDLE_MAX_CALLS and not turn["acts"] and (turn["rearms"] or not turn["calls"]))
    for msg in turn["msgs"]:
        row = day_row(days, msg["stamp"])
        row["units"] += msg["units"]
        if idle:
            row["idle"] += msg["units"]
            continue
        row["bloat"] += msg["over"]
        if msg["cold"] and turn["origin"] in WAKE_ORIGINS:
            row["cold"] += msg["write"]
    if idle and turn["msgs"]:
        day_row(days, turn["msgs"][0]["stamp"])["wakes"] += 1


def analyse(lines, seen=None, since=None, last=None):
    """Counters of one transcript window: units by model family, main turns, the per-day units and waste (`days`),
    the title, the `cwd` and the units of the run.

    `seen` is the set of message ids already counted in this scan; lines dated before `since` are not counted. `last` is
    `(time, cache lifetime in minutes)` of the previous assistant message of this file, from an earlier scan; the
    result's `last` is the same for the next scan."""
    seen = set() if seen is None else seen
    days = {}
    turn = new_turn(None)
    prev_assistant, ttl = last if last else (None, COLD_TTL_MIN["1h"])
    units = Counter()  # model family -> units
    turns = 0
    title = ""
    cwd = None
    for raw in lines:
        try:
            entry = json.loads(raw)
        except ValueError:
            continue
        if not isinstance(entry, dict):
            continue
        if cwd is None and isinstance(entry.get("cwd"), str) and entry["cwd"]:
            cwd = entry["cwd"]
        kind = entry.get("type")
        if kind == "custom-title":
            title = entry.get("customTitle") or title
            continue
        if kind not in ("assistant", "user"):
            continue
        stamp = parse_time(entry.get("timestamp"))
        message = entry.get("message") or {}
        content = message.get("content")
        fresh = not (since and stamp and stamp < since)
        if kind == "user" and not entry.get("isMeta") and not (
                isinstance(content, list) and any(isinstance(b, dict) and b.get("type") == "tool_result"
                                                  for b in content)):
            close_turn(turn, days)
            origin = entry.get("origin")
            turn = new_turn(origin.get("kind") if isinstance(origin, dict) else None)
            if isinstance(content, str) and "<summary>Agent " in content:
                turn["origin"] = "agent-notification"  # a finished subagent: real work follows, not an idle wake
            if fresh:
                turns += 1
        if not isinstance(content, list):
            content = []
        if kind != "assistant":
            continue
        usage, model, mid = message.get("usage"), message.get("model"), message.get("id")
        cold = not turn["assistant"] and bool(stamp and prev_assistant
                                              and (stamp - prev_assistant).total_seconds() / 60 >= ttl)
        turn["assistant"] = True
        if stamp:
            prev_assistant = stamp
        if isinstance(usage, dict) and model != "<synthetic>":
            five, hour = cache_writes(usage)
            ttl = COLD_TTL_MIN["1h"] if hour else COLD_TTL_MIN["5m"] if five else ttl
        if isinstance(usage, dict) and model != "<synthetic>" and fresh and mid not in seen:
            if mid:
                seen.add(mid)
            units[model_family(model)] += units_of(usage, model)
            write, over = waste_of(usage, model)
            turn["msgs"].append({"stamp": stamp, "units": units_of(usage, model), "write": write, "over": over,
                                 "cold": cold})
        for block in content:
            if isinstance(block, dict) and block.get("type") == "text":
                turn["text"] += len(str(block.get("text") or "").strip())
            elif isinstance(block, dict) and block.get("type") == "tool_use":
                turn["calls"] += 1
                given = block.get("input")
                if block.get("name") == "Bash" and isinstance(given, dict) and given.get("run_in_background"):
                    turn["rearms"] += 1
                if block.get("name") not in IDLE_TOOLS:
                    turn["acts"] += 1
    close_turn(turn, days)
    return {
        "days": days, "last": (prev_assistant, ttl) if prev_assistant else None, "title": title, "cwd": cwd,
        "units": units, "turns": turns, "runs": 1 if units else 0,
        "run_units": [(units.most_common(1)[0][0], sum(units.values()))] if units else [],
    }


def merge(a, b):
    """The counters of two windows of one label added together."""
    days = {day: {key: a["days"].get(day, {}).get(key, 0) + b["days"].get(day, {}).get(key, 0)
                  for key in ("units", "idle", "cold", "bloat", "wakes")} for day in {*a["days"], *b["days"]}}
    return {
        "days": days, "last": b["last"] or a["last"], "title": b["title"] or a["title"], "cwd": a["cwd"] or b["cwd"],
        "units": a["units"] + b["units"], "turns": a["turns"] + b["turns"], "runs": a["runs"] + b["runs"],
        "run_units": a["run_units"] + b["run_units"], "own_runs": a["own_runs"] + b["own_runs"],
    }


# ---------------------------------------------------------------- the waste signals

def entries_of(path):
    """The parsed `user`, `assistant` and `custom-title` lines of a transcript, in file order (other lines are skipped
    before parsing); each dict gets `_line`, its line number in the file."""
    try:
        handle = open(path, "rb")
    except OSError:
        return
    with handle:
        for number, raw in enumerate(handle, 1):
            if b'"user"' not in raw and b'"assistant"' not in raw and b"custom-title" not in raw:
                continue
            try:
                entry = json.loads(raw)
            except ValueError:
                continue
            if isinstance(entry, dict):
                entry["_line"] = number
                yield entry


def helper_runs(main):
    """`signals.read_run` of every subagent file of a main transcript."""
    runs = []
    for file in sorted((main.with_suffix("") / "subagents").rglob("*.jsonl")):
        try:
            meta = json.loads(file.with_suffix(".meta.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            meta = {}
        runs.append({**signals.read_run(entries_of(file), meta, PRICING, run_id=file.stem), "path": str(file)})
    return runs


def session_signals(main, title="", now=None):
    """The signals of one main transcript and its helpers (`signals.analyse_session`), plus the helpers' `runs`."""
    trace = signals.read_trace(entries_of(main), PRICING, main_only=True)
    runs = helper_runs(main)
    found = signals.analyse_session(trace, runs, PRICING, now or now_utc(), title=title,
                                    experiments=signals.read_experiments(spend_dir.data_dir()))
    found["runs"] = runs
    return found


def event_day(event):
    """The local date of an event's time (today when it has none)."""
    return (event["stamp"] or now_utc()).astimezone().date().isoformat()


SIGNAL_FLAGS = {"mismatch": "model mismatch", "redone": "cheap step redone"}  # event kind -> the finding kind
DAILY_FIELDS = ("units", "idle", "cold", "bloat", "wakes", "reasks", "rework", "dup_files", "dup_reread", "dup_launch",
                "dup_units")  # the numbers of a session's day in `state["daily"]`; the last seven are the signals


def noted(event, limit):
    """True when a model mismatch or cheap step redone is worth a finding: its units are NOTE_WASTE_PCT of the weekly
    limit or more (duplicated work is judged per session and day, in `signal_lines`; a re-ask always counts)."""
    return percent(event["units"], limit) >= NOTE_WASTE_PCT


def add_event(state, key, event, limit):
    """Add one new signal event of the session `key` to the state: re-asks and duplicated work to the session's day
    (`reasks`, `rework`; `dup_files`, `dup_reread`, `dup_launch`, `dup_units`), a model mismatch or a cheap step redone to
    `state["flags"]` (date -> session key -> flags). A mismatch or redone step under the note share (`noted`) is not
    added; every re-ask is (the owner's rule: every re-ask counts)."""
    day = event_day(event)
    if event["kind"] in SIGNAL_FLAGS:
        if noted(event, limit):
            state.setdefault("flags", {}).setdefault(day, {}).setdefault(key, []).append(
                {"kind": SIGNAL_FLAGS[event["kind"]], "detail": event["detail"], "units": round(event["units"])})
        return
    row =state.setdefault("daily", {}).setdefault(day, {}).setdefault(key, {})
    for field in DAILY_FIELDS:
        row.setdefault(field, 0)
    if event["kind"] == "reask":
        row["reasks"] += 1
        row["rework"] = round(row["rework"] + event["units"])
        return
    row["dup_units"] = round(row["dup_units"] + event["units"])
    field = {"dup_shared": "dup_files", "dup_reread": "dup_reread", "dup_launch": "dup_launch"}[event["kind"]]
    row[field] += event["count"]


def scan_signals(state, sessions, root):
    """Add the new signal events of the sessions `{(project folder, session)}` to the state. An event is new when its key
    (`project/session|<event key>`) is not in `state["signal_keys"]`; events older than DAILY_KEPT days are left out.
    Sessions with a helper still running go to `state["recheck"]`: the next scan reads them again."""
    taken = state.setdefault("signal_keys", {})
    keep = (now_utc().astimezone().date() - datetime.timedelta(days=DAILY_KEPT)).isoformat()
    for old in [key for key, day in taken.items() if day < keep]:
        del taken[old]
    recheck = set()
    limits = Limits(state)
    for project, session in sorted(sessions |{tuple(key.rpartition("/")[::2]) for key in state.get("recheck", [])}):
        main = root / project / f"{session}.jsonl"
        if not main.is_file():
            continue
        key = f"{project}/{session}"
        found = session_signals(main, state.get("titles", {}).get(key, ""))
        if found["open_runs"]:
            recheck.add(key)
        for event in found["events"]:
            day = event_day(event)
            if day < keep or f"{key}|{event['key']}" in taken:
                continue
            taken[f"{key}|{event['key']}"] = day
            add_event(state, key, event, limits.at(event["stamp"])[0])
            record_signal(key, event)
    state["recheck"] = sorted(recheck)


def record_problem(kind, session_key, tail, **fields):
    """One problem line of a `project/session` key (module doc, Problem records)."""
    project, _, session = session_key.rpartition("/")
    record_events.problem(kind, f"{session_key}|{tail}", "spend-kit", project=repo_name(project), session=session, **fields)


def record_signal(session_key, event):
    """The problem line of a new signal event. A re-ask's key is the one the retro slot's plugin gives to the same message."""
    kind, detail = event["kind"], event["detail"]
    fields = {"ts": event["stamp"], "cost_units": round(event["units"]), "detail": detail}
    if kind == "reask":
        project, _, session = session_key.rpartition("/")
        record_events.problem(kind, f"reask|{session}|{event['line']}", "spend-kit", project=repo_name(project),
                              session=session, **fields)
        return
    if kind in SIGNAL_FLAGS:
        place = ("helper", detail.partition(" ran on ")[0])
    else:
        place = ("helper" if kind == "dup_launch" else "file", detail)
    run = event["key"].rpartition("|")[2] if kind in SIGNAL_FLAGS or kind == "dup_shared" else ""
    record_problem(kind, session_key, event["key"], place_kind=place[0], place=place[1],
                   agent=run.removeprefix("agent-") or None, **fields)


def day_end(date):
    """The last second of a local day, as a datetime: the time of a problem of the whole day."""
    return datetime.datetime.combine(datetime.date.fromisoformat(date), datetime.time(23, 59, 59))


def record_token_problems(session_key, date, row, limit):
    """The token spend and waste problem lines of one session's finished day."""
    for kind, _, detail, _ in problems(row, limit):
        units = row["units"] if kind == "spend" else row["idle"] + row["cold"] + row["bloat"]
        record_problem(f"token_{kind}", session_key, f"token_{kind}|{date}", ts=day_end(date), cost_units=round(units),
                       detail=f"{date}: {detail}")


def signal_lines(state, date, limit):
    """`(share, session key, scan line)` of the signal findings of one finished day: `rework` and `duplicate work` per
    session, `model mismatch` and `cheap step redone` per run, each with its share of the weekly limit."""
    found = []
    for key, row in state.get("daily", {}).get(date, {}).items():
        project, label = session_label_of(state, key)
        prefix = f"- {project} | {label.replace('|', '/')} | "
        if row.get("reasks"):
            share = percent(row.get("rework", 0), limit)
            found.append((share, key, f"{prefix}rework | {date}: {row['reasks']} re-asks, rework {pct_text(share)} of the "
                                      f"weekly limit ({amount(row.get('rework', 0))} units)"))
        files, reread, launches = (row.get(field, 0) for field in ("dup_files", "dup_reread", "dup_launch"))
        share = percent(row.get("dup_units", 0), limit)
        if (files or reread or launches) and share >= NOTE_WASTE_PCT:
            found.append((share, key, f"{prefix}duplicate work | {date}: {files} files read by 2+ helpers, {reread} read "
                                      f"again by the session, {launches} repeated launches; ~{pct_text(share)} of the "
                                      f"weekly limit, estimate"))
    for key, flags in state.get("flags", {}).get(date, {}).items():
        project, label = session_label_of(state, key)
        for flag in flags:
            share = percent(flag["units"], limit)
            found.append((share, key, f"- {project} | {label.replace('|', '/')} | {flag['kind']} | {flag['detail']}; "
                                      f"{pct_text(share)} of the weekly limit"))
    return found


# ---------------------------------------------------------------- the experiments

EXPERIMENT_DAYS = 30  # picks older than this are not joined to transcripts: Claude deletes those after 30 days


def experiment_runs(state, root, now):
    """The finished runs of the picks in the experiment log, `{type: {variant: [run]}}`; a run is `{"units", "signs",
    "transcript", "subagent", "project", "session", "title", "cwd", "stamp"}`.

    A helper pick is joined to the helper file whose `meta.json` `toolUseId` is the pick's `tool_use_id`, in the pick's
    session; its signs are `signals.run_signs` and its units the run's. A Manager pick is joined to the session whose
    title is the pick's `task`; its units are the session's with its helpers' and its signs `signals.session_signs`.
    A `reset` pick is no run."""
    first = now - datetime.timedelta(days=EXPERIMENT_DAYS)
    seen = {}  # main path -> (trace, runs, reasks)
    found = defaultdict(lambda: defaultdict(list))

    def read(main):
        if main not in seen:
            trace = signals.read_trace(entries_of(main), PRICING, main_only=True)
            seen[main] = (trace, helper_runs(main), signals.find_reasks(trace["owners"], trace["title"]))
        return seen[main]

    def record(main, trace, units, signs, stamp, subagent=""):
        return {"units": units, "signs": signs, "transcript": str(main), "subagent": subagent,
                "project": main.parent.name, "session": main.stem, "title": trace["title"], "cwd": trace["cwd"] or "",
                "stamp": stamp}

    for pick in experiments.read_picks():
        stamp = parse_time(pick.get("time")) or now
        if pick["variant"] == "reset" or stamp < first or pick["type"] not in experiments.EXPERIMENTS:
            continue
        if pick.get("tool_use_id"):
            mains = session_files(str(pick.get("session") or ""), None) if pick.get("session") else []
            if not mains:
                continue
            trace, runs, reasks = read(mains[0])
            run = next((item for item in runs if item["tool_use_id"] == pick["tool_use_id"]), None)
            if run and signals.is_finished(run, now):
                found[pick["type"]][pick["variant"]].append(record(
                    mains[0], trace, run["units"], signals.run_signs(trace, reasks, pick["tool_use_id"]), stamp,
                    run["path"]))
            continue
        titles = state.get("titles", {})
        mains = [root / f"{key.rpartition('/')[0]}" / f"{key.rpartition('/')[2]}.jsonl" for key, title in sorted(titles.items())
                 if pick.get("task") and title == pick["task"]]
        mains = [main for main in mains if main.is_file()]
        if mains:
            trace, runs, reasks = read(mains[-1])
            units = sum(message["units"] for message in trace["messages"]) + sum(item["units"] for item in runs)
            found[pick["type"]][pick["variant"]].append(
                record(mains[-1], trace, units, signals.session_signs(trace, reasks), stamp))
    return {kind: dict(by_variant) for kind, by_variant in found.items()}


def experiment_entries(state, root, day, now=None):
    """The experiment findings of the daily count (`experiment alarm`, `experiment result`: see the module doc,
    Experiments) as pending entries; writes the packet of an alarm and keeps the marks in the experiments state."""
    now = now or now_utc()
    runs = experiment_runs(state, root, now)
    if not runs:
        return []
    limits = Limits(state)
    entries = []
    with experiments.lock() as held:
        if not held:
            return []
        stored = experiments.load_state()
        for kind, by_variant in sorted(runs.items()):
            variants = experiments.EXPERIMENTS[kind]["variants"]
            tallies = {variant: experiments.tally(by_variant.get(variant, [])) for variant in variants}
            newest = max((run for rows in by_variant.values() for run in rows), key=lambda run: run["stamp"])
            key = f"{newest['project']}/{newest['session']}"
            name = newest["title"].replace("|", "/")
            label = f"{name} ({newest['session'][:8]})" if name else newest["session"]
            for action, variant in experiments.actions(kind, tallies, stored["marks"], experiments.type_state(stored, kind)):
                if action == "alarm":
                    other = next(item for item in tallies if item != variant)
                    rows = by_variant[variant]
                    path = experiments.packet_path(spend_dir.data_dir(), kind, variant, day)
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text(experiments.packet_text(kind, variant, tallies, rows, amount, day), encoding="utf-8")
                    stored["marks"][f"alarm|{kind}|{variant}"] = tallies[variant]["runs"]
                    spent = Share(limits)
                    for run in rows:
                        spent.add(run["units"], run["stamp"])
                    share = pct_text(spent.pct)
                    detail = (f"{kind} {variant}: {experiments.numbers(variant, tallies[variant], amount)} vs {other} "
                              f"{experiments.numbers(other, tallies[other], amount)}; packet: {path}; {share} of the "
                              f"weekly limit")
                    what = "experiment alarm"
                    record_events.problem(
                        "experiment_alarm", f"experiment_alarm|{kind}|{variant}", "spend-kit",
                        project=repo_name(newest["project"]), session=newest["session"], place_kind="helper", place=kind,
                        cost_units=round(sum(run["units"] for run in rows)),
                        detail=f"{variant}: {experiments.numbers(variant, tallies[variant], amount)} vs "
                               f"{other}: {experiments.numbers(other, tallies[other], amount)}")
                else:
                    stored["marks"][f"result|{kind}"] = 1
                    detail = f"{kind}: " + "; ".join(f"{variant} {experiments.numbers(variant, tally, amount)}"
                                                      for variant, tally in tallies.items())
                    what = "experiment result"
                entries.append({"session": key, "title": newest["title"], "cwd": newest["cwd"], "day": day,
                                "line": f"- {newest['project']} | {label} | {what} | {detail}"})
        experiments.save_state(stored)
    return entries


def experiments_status(out=None, as_json=False):
    """Print the status of every experiment type: variants with runs, units and signs per run, stopped and decided
    (`as_json`: as the JSON list of the module doc, Experiments)."""
    out = out or sys.stdout
    state = load_state(spend_dir.data_dir())
    runs = experiment_runs(state, projects_dir(), now_utc())
    stored = experiments.load_state()
    found = []
    for kind in experiments.EXPERIMENTS:
        tallies = {variant: experiments.tally(runs.get(kind, {}).get(variant, []))
                   for variant in experiments.EXPERIMENTS[kind]["variants"]}
        entry = experiments.type_state(stored, kind)
        if as_json:
            found.append({"type": kind, "old": experiments.EXPERIMENTS[kind]["old"],
                          "variants": [{"variant": variant, "runs": mine["runs"],
                                        "units_per_run": experiments.per_run(mine["units"], mine),
                                        "signs_per_run": experiments.per_run(mine["signs"], mine)}
                                       for variant, mine in tallies.items()],
                          "stopped": dict(entry["stopped"]), "decided": entry["decided"], "reason": entry["reason"]})
        else:
            print("\n".join(experiments.status_text(kind, tallies, entry, amount)), file=out)
    if as_json:
        print(json.dumps(found, ensure_ascii=False), file=out)
    return 0


def experiment_command(args, out=None, err=None):
    """`spend-kit experiment next|stop|decide`; exit code 2 for an unknown type or variant."""
    out, err = out or sys.stdout, err or sys.stderr
    try:
        if args.action == "next":
            if args.type not in experiments.EXPERIMENTS:
                raise ValueError(f"unknown type {args.type!r}; known: {', '.join(experiments.EXPERIMENTS)}")
            spec = experiments.EXPERIMENTS[args.type]
            picked = experiments.choose(args.type, os.environ.get("CLAUDE_CODE_SESSION_ID", ""), task=args.task or "")
            print((picked or (spec["old"], *spec["variants"][spec["old"]]))[2], file=out)
        else:
            (experiments.decide if args.action == "decide" else experiments.stop)(args.type, args.variant, args.reason)
    except ValueError as problem:
        print(problem, file=err)
        return 2
    return 0


# ---------------------------------------------------------------- the weekly limit and the problems

def offer_key(stamp):
    """The start date of the offer (OFFERS) that holds at `stamp`, or None: the limit has its usual size."""
    return next((start.date().isoformat() for start, end, _ in OFFERS if stamp and start <= stamp < end), None)


class Limits:
    """The size of the weekly limit at any time: the usual one, or an offer's (OFFERS) while it holds. Each is the fit kept in
    the state; without one the usual is the seed constants and an offer's the usual times its factor."""

    def __init__(self, state=None):
        state = load_state(spend_dir.data_dir()) if state is None else state
        fit = state.get("fit")
        fitted = isinstance(fit, dict) and number(fit.get("units")) > 0
        usual = (fit["units"], str(fit.get("date") or "")) if fitted else (WEEKLY_LIMIT_UNITS, WEEKLY_LIMIT_DATE)
        self.sizes = {None: usual}
        fits = state.get("offer_fits") if isinstance(state.get("offer_fits"), dict) else {}
        for start, _, factor in OFFERS:
            fit = fits.get(offer_key(start))
            self.sizes[offer_key(start)] = (fit["units"], str(fit.get("date") or "")) \
                if isinstance(fit, dict) and number(fit.get("units")) > 0 else (usual[0] * factor, usual[1])

    def at(self, stamp=None):
        """`(units, fit date)` at a time (default now)."""
        return self.sizes[offer_key(stamp or now_utc())]

    def of_day(self, date):
        """The units on a local day (ISO date): the size at its noon."""
        return self.at(noon(date))[0]

    def between(self, start, end):
        """The mean units over [start, end], for a spend spread evenly over it."""
        cuts = sorted({start, end, *(edge for offer in OFFERS for edge in offer[:2] if start < edge < end)})
        parts = [((after - before).total_seconds(), self.at(before)[0]) for before, after in zip(cuts, cuts[1:])]
        length = sum(seconds for seconds, _ in parts)
        return length / sum(seconds / units for seconds, units in parts) if length > 0 else self.at(start)[0]


class Share:
    """Units with their share of the weekly limit, each part counted with the size that held at its time."""

    def __init__(self, limits):
        self.limits, self.units, self.pct, self.date = limits, 0.0, 0.0, ""

    def add(self, units, stamp=None):
        size, date = self.limits.at(stamp)
        self.units += units
        self.pct += percent(units, size)
        self.date = max(self.date, date)

    @property
    def limit(self):
        """The size of the limit that gives `pct` from `units`: a mean when they span two sizes."""
        return self.units * 100 / self.pct if self.pct else self.limits.at()[0]


def joined(*shares):
    """The sum of `Share`s with the same `limits`."""
    total = Share(shares[0].limits)
    for share in shares:
        total.units, total.pct, total.date = total.units + share.units, total.pct + share.pct, max(total.date, share.date)
    return total


def noon(date):
    return datetime.datetime.combine(datetime.date.fromisoformat(date), datetime.time(12)).astimezone()


def weekly_limit(state=None, stamp=None):
    """`(units, date)` of the weekly limit at a time (default now), see `Limits`."""
    return Limits(state).at(stamp)


def percent(units, limit=None):
    """Units as a share of the weekly limit (`limit` in units, default the current one), in per cent."""
    return units * 100 / (limit or weekly_limit()[0])


def pct_text(value):
    return f"{value:.1f}%" if value >= 1 else f"{value:.2f}%"


def amount(units):
    """Units in a short form: 950, 7.5k, 12k, 3.4M."""
    if units >= 1e6:
        return f"{units / 1e6:.1f}M"
    if units >= 1e4:
        return f"{units / 1e3:.0f}k"
    return f"{units / 1e3:.1f}k" if units >= 1e3 else f"{units:.0f}"


def median(values):
    values = sorted(values)
    if not values:
        return 0
    middle = len(values) // 2
    return values[middle] if len(values) % 2 else (values[middle - 1] + values[middle]) / 2


def mix(units):
    """Model families by share: `opus 90%, sonnet 10%`."""
    total = sum(units.values()) or 1
    return ", ".join(f"{family} {value * 100 / total:.0f}%" for family, value in units.most_common() if value)


def project_name(folder):
    """A project folder in the table: `Zhratva/next-categories` for a worktree of `...-MyRepositories-Zhratva`."""
    repo, _, worktree = folder.partition("--claude-worktrees-")
    repo = repo.rsplit("-MyRepositories-", 1)[-1]
    return f"{repo}/{worktree}" if worktree else repo


def problems(row, limit=None):
    """The token problems of one session's day, from the note shares up: `(kind, share, detail, critical)`.

    kind is `spend` (units spent) or `waste` (idle wakes, cold restarts, bloated context)."""
    limit = limit or weekly_limit()[0]
    found = []
    spend_share = percent(row["units"], limit)
    if spend_share >= NOTE_SPEND_PCT:
        found.append(("spend", spend_share,
                      f"spent {pct_text(spend_share)} of the weekly limit ({amount(row['units'])} units)",
                      spend_share >= CRITICAL_SPEND_PCT))
    waste = percent(row["idle"] + row["cold"] + row["bloat"], limit)
    if waste >= NOTE_WASTE_PCT:
        found.append(("waste", waste, f"wasted {pct_text(waste)} of the weekly limit: idle wakes "
                      f"{pct_text(percent(row['idle'], limit))} ({row['wakes']}), cold restarts "
                      f"{pct_text(percent(row['cold'], limit))}, bloated context {pct_text(percent(row['bloat'], limit))}",
                      waste >= CRITICAL_WASTE_PCT))
    return found


def session_label_of(state, key):
    """(project folder, `title (id8)` or the session id) of a `project/session` key of `state['daily']`."""
    project, _, session = key.rpartition("/")
    title = state.get("titles", {}).get(key)
    return project, f"{title} ({session[:8]})" if title else session


def priority_lines(state, day):
    """`(session key, scan line)` for the token problems of every finished day not written yet.

    A day is finished once a scan runs on a later day. The days older than DAILY_KEPT are dropped from the state."""
    keep = (datetime.date.fromisoformat(day) - datetime.timedelta(days=DAILY_KEPT)).isoformat()
    daily = state.setdefault("daily", {})
    for old in [date for date in daily if date < keep]:
        del daily[old]
    flags = state.setdefault("flags", {})
    for old in [date for date in flags if date < keep]:
        del flags[old]
    stale = (now_utc() - datetime.timedelta(days=3)).isoformat()
    last = state.setdefault("last_assistant", {})
    for old in [path for path, (stamp, _) in last.items() if parse_time(stamp) < parse_time(stale)]:
        del last[old]
    written = state.setdefault("noted_days", [])
    limits = Limits(state)
    lines = []
    for date in sorted(date for date in {*daily, *flags} if date < day and date not in written):
        written.append(date)
        limit = limits.of_day(date)
        found = []
        for key, row in daily.get(date, {}).items():
            project, label = session_label_of(state, key)
            found += [(share, key, f"- {project} | {label.replace('|', '/')} | token {kind} | {date}: {detail}"
                       + ("; critical" if critical else ""))
                      for kind, share, detail, critical in problems(row, limit)]
            record_token_problems(key, date, row, limit)
        found += signal_lines(state, date, limit)
        lines += [(key, line) for _, key, line in sorted(found, key=lambda item: -item[0])]
    state["noted_days"] = written[-DAILY_KEPT:]
    alive = {key for sessions in daily.values() for key in sessions}
    cwds = state.setdefault("cwds", {})
    for old in [key for key in cwds if key not in alive]:
        del cwds[old]  # the folder of a session is kept as long as its days are
    return lines


def is_opus_coder(family, sub):
    """Whether a run of the model family under a `subagent <type>` label is a coder run on Opus."""
    return family == "opus" and sub.endswith("coder")


def spend_findings(windows, titles, state):
    """The spend findings (long sessions, Opus coders) as `(project, session, line)` and the `## Spend` table lines."""
    def label(project, session):
        name = titles[(project, session)].replace("|", "/") if (project, session) in titles else ""
        return f"{name} ({session[:8]})" if name else session

    total = Counter()
    sessions = defaultdict(lambda: {"main": Counter(), "subs": 0.0, "turns": 0})
    subagents = defaultdict(list)  # (type, model family) -> units per run
    for (project, session, sub), result in windows.items():
        total += result["units"]
        row = sessions[(project, session)]
        if sub:
            row["subs"] += sum(result["units"].values())
            for family, units in result["run_units"]:
                subagents[(sub[len("subagent "):] or "?", family)].append(units)
        else:
            row["main"] += result["units"]
            row["turns"] += result["turns"]
    grand = sum(total.values())
    if not grand:
        return [], []
    history = state.setdefault("runs", {})
    for (kind, family), runs in subagents.items():
        key = f"{kind} {family}"
        history[key] = (history.get(key, []) + [round(units) for units in runs])[-RUNS_KEPT:]
    found = []
    turns_total = state.setdefault("turns", {})
    per_turn = {}
    for (project, session), row in sessions.items():
        if row["turns"]:
            key = f"{project}/{session}"
            turns_total[key] = turns_total.get(key, 0) + row["turns"]
            per_turn[(project, session)] = sum(row["main"].values()) / row["turns"]
    shorts = [cost for (project, session), cost in per_turn.items() if turns_total[f"{project}/{session}"] < SHORT_TURNS]
    short_usual = median(shorts) if len(shorts) >= USUAL_MIN else 0
    for (project, session), cost in per_turn.items():
        so_far = turns_total[f"{project}/{session}"]
        if so_far < LONG_TURNS:
            continue
        ratio = f", x{cost / short_usual:.1f} of a session under {SHORT_TURNS} turns" if short_usual else ""
        found.append((project, session, f"- {project} | {label(project, session)} | long session | {so_far} main turns "
                      f"so far; this scan {sessions[(project, session)]['turns']} turns at {amount(cost)} units per "
                      f"turn{ratio}"))
    sonnet_runs = [units for key, runs in history.items() if key.endswith("coder sonnet") for units in runs]
    sonnet_coder = median(sonnet_runs) if len(sonnet_runs) >= USUAL_MIN else 0
    for (project, session, sub), result in windows.items():
        for family, units in result["own_runs"]:
            if is_opus_coder(family, sub):
                ratio = f", x{units / sonnet_coder:.0f} of a usual Sonnet coder run" if sonnet_coder else ""
                found.append((project, session, f"- {project} | {label(project, session)} / {sub} | opus coder | "
                              f"{amount(units)} units{ratio}"))
    subs_share = sum(sum(runs) for runs in subagents.values()) * 100 / grand
    table = [f"Total {amount(grand)} units ({mix(total)}); subagents {subs_share:.0f}%.", "",
             "| project | session | main models | main turns | main units | subagent units | share |",
             "|---|---|---|---|---|---|---|"]
    ranked = sorted(sessions.items(), key=lambda item: -(sum(item[1]["main"].values()) + item[1]["subs"]))
    for (project, session), row in ranked[:SPEND_ROWS]:
        both = sum(row["main"].values()) + row["subs"]
        table.append(f"| {project_name(project)} | {label(project, session)} | {mix(row['main']) or '-'} | {row['turns']} | "
                     f"{amount(sum(row['main'].values()))} | {amount(row['subs'])} | {both * 100 / grand:.0f}% |")
    if subagents:
        table += ["", "| subagent | model | runs | units | median per run | usual per run | share |",
                  "|---|---|---|---|---|---|---|"]
        for (kind, family), runs in sorted(subagents.items(), key=lambda item: -sum(item[1]))[:SPEND_ROWS]:
            usual = history.get(f"{kind} {family}", [])
            shown = amount(median(usual)) if len(usual) >= USUAL_MIN else "-"
            table.append(f"| {kind} | {family} | {len(runs)} | {amount(sum(runs))} | {amount(median(runs))} | "
                         f"{shown} | {sum(runs) * 100 / grand:.0f}% |")
    return found, table


# ---------------------------------------------------------------- the scan

def scan(days=1, force=False, out=None, transcript=None, drain=False):
    """The full scan, or with `transcript` only that transcript and its subagents (see the module doc).

    Returns `{"code": 0|1, "findings": [...], "table": [...]}`; `findings` only with `drain` (the pending ones, taken)."""
    out = out or sys.stdout
    folder = spend_dir.data_dir()
    migrate_state(folder)
    result = {"code": 0, "findings": [], "table": []}
    with scan_lock(folder, LOCK_WAIT_TRANSCRIPT_S if transcript else LOCK_WAIT_FULL_S) as held:
        if not held:
            if not transcript:
                print("scan busy: another scan holds scan.lock", file=out)
            return result
        scan_locked(folder, days, force, out, transcript, drain, result)
    return result


def scan_locked(folder, days, force, out, transcript, drain, result):
    state = load_state(folder)
    day = today()
    if not transcript and state["last_scan"] == day and not force:
        print("already scanned today", file=out)
        if drain:
            result["findings"] = take_pending(state)
            save_state(folder, state)
        return
    root = projects_dir()
    started = now_utc()
    since = parse_time(state.get("scan_started", ""))
    seen = set()  # message ids counted in this scan
    first = not state["last_scan"] and not transcript
    cutoff = time.time() - days * 86400
    known = state.setdefault("titles", {})  # a title is written once, often in an earlier scan's lines
    cwds = state.setdefault("cwds", {})
    windows = {}  # (project, session, subagent type) -> counters; subagents of one type in one session are summed
    picks = signals.read_experiments(folder)  # the launches whose model the experiment chose: no `opus coder`
    changed = set()  # (project folder, session) of every transcript with new lines: the signals read these sessions
    if transcript:
        main_file = Path(transcript)
        root = main_file.parent.parent  # the project folder is its parent: the same labels as in the full scan
        paths = [main_file] + sorted((main_file.with_suffix("") / "subagents").rglob("*.jsonl"))
    else:
        paths = sorted(root.rglob("*.jsonl")) if root.is_dir() else []
    index = {os.path.normcase(known_key): known_key for known_key in state["offsets"]}  # a hook's path may differ in case
    for path in paths:
        key = index.get(os.path.normcase(str(path)), str(path))
        try:
            size = path.stat().st_size
            mtime = path.stat().st_mtime
        except OSError:
            continue
        offset = state["offsets"].get(key, 0)
        if key not in state["offsets"] and first and mtime < cutoff:
            state["offsets"][key] = size
            continue
        if offset > size:  # the file was rewritten; read it again
            offset = 0
        if offset == size:
            continue
        lines, state["offsets"][key] = read_new_lines(path, offset)
        if not lines:
            continue
        project, session, sub = session_label(path, root)
        changed.add((project, session))
        before = state.setdefault("last_assistant", {}).get(key)
        found = analyse(lines, seen, since, (parse_time(before[0]), before[1]) if before else None)
        if found["last"]:
            state["last_assistant"][key] = [found["last"][0].isoformat(), found["last"][1]]
        for date, row in found["days"].items():
            total = state.setdefault("daily", {}).setdefault(
                date, {}).setdefault(f"{project}/{session}", {"units": 0, "idle": 0, "cold": 0, "bloat": 0, "wakes": 0})
            for field, value in row.items():
                total[field] = round(total[field] + value)
        if found["title"] and not sub:
            known[f"{project}/{session}"] = found["title"]
        if found["cwd"]:
            cwds[f"{project}/{session}"] = found["cwd"]
        found["own_runs"] = [] if sub and launch_id(path) in picks else found["run_units"]
        for family, units in found["own_runs"]:
            if is_opus_coder(family, sub):
                record_problem("opus_coder", f"{project}/{session}", f"opus_coder|{path.stem}",
                               ts=found["last"][0] if found["last"] else None, place_kind="helper",
                               place=sub[len("subagent "):], cost_units=round(units), agent=path.stem.removeprefix("agent-"),
                               detail=f"{amount(units)} units")
        merged = windows.get((project, session, sub))
        windows[(project, session, sub)] = merge(merged, found) if merged else found
    scan_signals(state, changed, root)
    titles ={(project, session): known[f"{project}/{session}"] for project, session, _ in windows
              if known.get(f"{project}/{session}")}
    new = []  # (project, session, line)
    findings, table = spend_findings(windows, titles, state)
    new += findings
    entries = []
    for project, session, line in new:
        key = f"{project}/{session}"
        entries.append({"session": key, "title": titles.get((project, session), ""),
                        "cwd": cwds.get(key) or next((r["cwd"] for (p, s, _), r in windows.items()
                                                      if (p, s) == (project, session) and r["cwd"]), None) or "",
                        "line": line, "day": day})
        if " | long session | " in line:
            record_problem("long_session", key, "long_session", detail=line.rpartition(" | ")[2])
    if not transcript:
        refit_if_new(state)
        for key, line in priority_lines(state, day):
            entries.append({"session": key, "title": state.get("titles", {}).get(key, ""),
                            "cwd": cwds.get(key, ""), "line": line, "day": day})
        entries += experiment_entries(state, root, day)
    else:
        table = []
    pending = state.setdefault("pending", [])
    pending.extend(entries)
    keep = (datetime.date.fromisoformat(day) - datetime.timedelta(days=PENDING_DAYS)).isoformat()
    state["pending"] = [entry for entry in pending if entry.get("day", day) >= keep][-PENDING_KEPT:]
    result["table"] = table
    if drain:
        result["findings"] = take_pending(state)
    if not transcript:
        state["scan_started"] = started.isoformat()
        state["last_scan"] = day
    save_state(folder, state)
    print(f"scanned {len(windows)} transcript(s)", file=out)


def take_pending(state):
    """The pending findings, cleared from the state (the caller saves it)."""
    taken = [{key: value for key, value in entry.items() if key != "day"} for entry in state.get("pending", [])]
    state["pending"] = []
    return taken


def quiet_scan(days):
    """The full scan of today when none ran, with no output."""
    if load_state(spend_dir.data_dir())["last_scan"] != today():
        with open(os.devnull, "w", encoding="utf-8") as quiet:
            scan(days=days, out=quiet)


def critical(days=1, out=None):
    """Print the critical token problems of today and the days before it not shown yet, or grown since shown."""
    out = out or sys.stdout
    folder = spend_dir.data_dir()
    migrate_state(folder)
    quiet_scan(days)
    lines = []
    with scan_lock(folder, LOCK_WAIT_FULL_S) as held:
        if not held:
            return 0
        state = load_state(folder)
        first = (datetime.date.fromisoformat(today()) - datetime.timedelta(days=CRITICAL_DAYS)).isoformat()
        shown = {key: value for key, value in state.setdefault("critical_shown", {}).items()
                 if key.split("|")[0] >= first}
        limits = Limits(state)
        for date, sessions in state.get("daily", {}).items():
            if date < first:
                continue
            limit = limits.of_day(date)
            for key, row in sessions.items():
                project, label = session_label_of(state, key)
                for kind, share, detail, is_critical in problems(row, limit):
                    before = shown.get(f"{date}|{key}|{kind}")
                    if not is_critical or (before is not None and share < before * CRITICAL_GROWTH):
                        continue
                    shown[f"{date}|{key}|{kind}"] = share
                    grown = f" (was {pct_text(before)} when last shown)" if before is not None else ""
                    lines.append((share, f"critical | {project_name(project)} | {label.replace('|', '/')} | {date} | "
                                         f"{detail}{grown}"))
        state["critical_shown"] = shown
        save_state(folder, state)
    for _, line in sorted(lines, key=lambda item: -item[0]):
        print(line, file=out)
    return 0


def findings(days=1, transcript=None, out=None):
    """Scan and print the pending spend findings as JSON (see the module doc, Findings)."""
    out = out or sys.stdout
    with open(os.devnull, "w", encoding="utf-8") as quiet:
        result = scan(days=days, force=not transcript, out=quiet, transcript=transcript, drain=True)
    print(json.dumps({"findings": result["findings"], "table": result["table"]}, ensure_ascii=False), file=out)
    return 0


# ---------------------------------------------------------------- the weekly limit fit

def usage_messages(path):
    """`(time, message id, units)` of every assistant message with usage in a transcript, in file order.

    Lines without usage are skipped before parsing, so a week of transcripts reads fast."""
    try:
        with open(path, "rb") as handle:
            for raw in handle:
                parsed = usage_message(raw)
                if parsed:
                    yield parsed
    except OSError:
        return


def usage_message(raw, main_only=False):
    """`(time, message id, units)` of one transcript line, or None when it is no assistant message with usage
    (`main_only`: or when it is a side chain line, a message of a subagent kept in the main file)."""
    if b'"usage"' not in raw or b'"assistant"' not in raw:
        return None
    try:
        entry = json.loads(raw)
    except ValueError:
        return None
    message = entry.get("message") if isinstance(entry, dict) else None
    if entry.get("type") != "assistant" or not isinstance(message, dict) or (main_only and entry.get("isSidechain")):
        return None
    usage, model = message.get("usage"), message.get("model")
    if isinstance(usage, dict) and model != "<synthetic>":
        return parse_time(entry.get("timestamp")), message.get("id"), units_of(usage, model)
    return None


def read_log():
    """The readings of the status line log with a valid time and weekly per cent, oldest first (`five_only` lines
    are skipped: their weekly per cent did not rise)."""
    readings = []
    try:
        with open(statusline.log_file(), "rb") as handle:
            lines = handle.read().splitlines()
    except OSError:
        return readings
    for raw in lines:
        try:
            entry = json.loads(raw)
        except ValueError:
            continue
        stamp = parse_time(entry.get("ts")) if isinstance(entry, dict) and not entry.get("five_only") else None
        pct = statusline.number(entry.get("week_pct")) if stamp else None
        if pct is not None:
            readings.append({"ts": stamp, "pct": pct, "resets": entry.get("week_resets")})
    return sorted(readings, key=lambda reading: reading["ts"])


def window_spans(readings, now=None):
    """`(first time, last time, per cent between, closed)` of each weekly window of the log with a positive delta.

    Readings without a numeric reset time are left out. Readings whose reset times differ by under WINDOW_ROUND_S
    (one window, the time jitters) are one window; a window whose first reading is older than FIT_DAYS is left out.
    A window is cut where an offer (OFFERS) starts or ends, so each span lies in one size of the limit. A span is closed
    once a later one has readings: no reading will be added to it."""
    since = (now or now_utc()) - datetime.timedelta(days=FIT_DAYS)
    numbered = sorted((reading for reading in readings if statusline.number(reading["resets"]) is not None),
                      key=lambda reading: reading["resets"])
    windows = []
    for reading in numbered:
        if windows and reading["resets"] - windows[-1][-1]["resets"] < WINDOW_ROUND_S:
            windows[-1].append(reading)
        else:
            windows.append([reading])
    parts = []
    for rows in windows:
        rows.sort(key=lambda reading: reading["ts"])
        parts += [list(part) for _, part in itertools.groupby(rows, key=lambda reading: offer_key(reading["ts"]))]
    spans = []
    for index, rows in enumerate(parts):
        delta = rows[-1]["pct"] - rows[0]["pct"]
        if delta > 0 and rows[0]["ts"] >= since:
            spans.append((rows[0]["ts"], rows[-1]["ts"], delta, index < len(parts) - 1))
    return sorted(spans)


def transcripts(root):
    """`(path, mtime)` of every transcript under `root`."""
    found = []
    for path in root.rglob("*.jsonl") if root.is_dir() else []:
        try:
            found.append((path, path.stat().st_mtime))
        except OSError:
            continue
    return found


# ---------------------------------------------------------------- the store of records (module doc, Store)

STORED_FILES = ("SELECT 'f' AS k, id AS f, pos AS p, kind='transcript' AS q, error AS t, session_id AS b, mtime AS i, size AS o, "
                "path AS a, NULL AS u, NULL AS r, NULL AS w, NULL AS h FROM files WHERE kind IN ('transcript', 'subagent')")
STORED_MESSAGES = ("SELECT 'm', file_id, pos, last_pos, ts, model, input, output, message_id, last_ts, cache_read, "
                   "cache_write_5m, cache_write_1h FROM messages")  # in the order of STORED_FILES's columns


def stored_bounds(first, last):
    """The ISO texts around [first, last] for a comparison with the store's times as text (2 s wider: the store's texts
    with and without milliseconds sort apart; the exact test is done on the parsed time)."""
    slack = datetime.timedelta(seconds=2)
    return stamp_text(first - slack), stamp_text(last + slack)


def stored_rows(sql, root, files):
    """`(file id by path, rows by file id, all rows)` of a STORED_FILES query over the transcripts `files` (`(path, mtime)`),
    or None when the store cannot be asked. Only a file the store read to its end, as it was when it was listed, has an id:
    any other is read from its transcript, so a late or failed import never changes a number."""
    if not records_client.reads(root):
        return None
    found = records_client.rows(sql)
    if found is None:
        return None
    stored = {row["a"]: row for row in found if row["k"] == "f"}
    ids, by_file = {}, defaultdict(list)
    for path, mtime in files:
        row = stored.get(path.as_posix())
        if row and not row["t"] and row["p"] == row["o"] and row["i"] is not None and row["i"] >= mtime:
            ids[path] = row["f"]
    for row in found:
        if row["k"] not in ("f", "s"):
            by_file[row["f"]].append(row)
    return ids, by_file, found


def message_lines(rows):
    """`(position, time, usage or None, model, message id or None)` of the first and the last line of each stored message (the
    readers of transcripts take a message's first line inside their window)."""
    for row in rows:
        if row["k"] != "m":
            continue
        usage = None if row["i"] is None else {
            "input_tokens": row["i"], "output_tokens": row["o"], "cache_read_input_tokens": row["r"],
            "cache_creation": {"ephemeral_5m_input_tokens": row["w"], "ephemeral_1h_input_tokens": row["h"]}}
        mid = None if row["a"].startswith("#") else row["a"]
        yield row["p"], parse_time(row["t"]), usage, row["b"], mid
        if row["q"] != row["p"]:
            yield row["q"], parse_time(row["u"]), usage, row["b"], mid


def stored_usage(rows):
    """`usage_messages` from the rows of one file."""
    for _, stamp, usage, model, mid in sorted(message_lines(rows), key=lambda line: line[0]):
        if usage is not None and model != "<synthetic>":
            yield stamp, mid, units_of(usage, model)


def stored_spans(spans, files, root):
    """`{path: its rows}` of the messages in `spans` from the store; {} when it cannot be asked."""
    low, high = stored_bounds(min(span[0] for span in spans), max(span[1] for span in spans))
    found = stored_rows(f"{STORED_FILES} UNION ALL {STORED_MESSAGES} WHERE ts < '{high}' AND last_ts >= '{low}' "
                        "AND input IS NOT NULL", root, files)
    return {path: found[1].get(ident, []) for path, ident in found[0].items()} if found else {}


def units_in_spans(spans, files, root=None):
    """The units of the transcripts `files` (a message id once) per span, for messages in (first, last]. `root`: the folder
    of the files; with it the store is asked first."""
    totals = [0.0] * len(spans)
    if not spans:
        return totals
    earliest = min(span[0] for span in spans).timestamp()
    stored = stored_spans(spans, files, root) if root else {}
    seen = set()
    for path, mtime in files:
        if mtime < earliest:
            continue  # last written before the first window began
        for stamp, mid, units in stored_usage(stored[path]) if path in stored else usage_messages(path):
            if stamp is None or (mid and mid in seen):
                continue
            for index, (first, last, *_) in enumerate(spans):
                if first < stamp <= last:
                    totals[index] += units
                    if mid:
                        seen.add(mid)
                    break
    return totals


def fit_limit(readings, root, now=None, cache=None, offer=None):
    """`(fit, why)`: the fitted weekly limit (its usual size, or the one during the offer of the key `offer`) as `{"units", "date", "points", "windows"}` or None, and a sentence.

    A window that began before the oldest transcript is left out: its units are partly deleted, which would drag the
    limit down. `cache` (the state's `fit_windows`) keeps the units of each closed window, by the time of its first
    reading: a cached window is not read again (and stays usable after its transcripts are deleted); the cache is
    updated here and loses the windows older than FIT_DAYS."""
    cache = {} if cache is None else cache
    files = transcripts(root)
    oldest = min((mtime for _, mtime in files), default=None)
    usable = []  # (span, cached units or None)
    for span in window_spans(readings, now):
        first, last, delta, closed = span
        if offer_key(first) != offer:
            continue
        kept = cache.get(first.isoformat())
        if closed and kept and kept.get("last") == last.isoformat() and kept.get("points") == delta:
            usable.append((span, kept["units"]))
        elif oldest is not None and first.timestamp() >= oldest:
            usable.append((span, None))
    points = sum(span[2] for span, _ in usable)
    if points < FIT_MIN_POINTS:
        return None, (f"the log spans {points:.1f} per cent points in {len(usable)} usable window(s) "
                      f"(the last {FIT_DAYS} days, inside the kept transcripts); "
                      f"need {FIT_MIN_POINTS} before the limit is refitted")
    fresh = [span for span, kept in usable if kept is None]
    counted = iter(units_in_spans(fresh, files, root))
    total = 0.0
    for span, kept in usable:
        units = kept if kept is not None else next(counted)
        total += units
        if kept is None and span[3] and units > 0:
            cache[span[0].isoformat()] = {"last": span[1].isoformat(), "points": span[2], "units": units}
    since = ((now or now_utc()) - datetime.timedelta(days=FIT_DAYS)).isoformat()
    for old in [key for key in cache if key < since]:
        del cache[old]
    spans = [span for span, _ in usable]
    units = total
    if units <= 0:
        return None, "no transcript messages between the log readings"
    fit = {"units": round(units * 100 / points), "date": today(), "points": round(float(points), 1), "windows": len(spans)}
    return fit, f"{amount(fit['units'])} units from {fit['points']} points in {len(spans)} window(s)"


def refit(state):
    """Refit the weekly limit from the log into `state`; a sentence on the result."""
    readings = read_log()
    state["fit_checked"] = readings[-1]["ts"].isoformat() if readings else ""
    if not readings:
        return f"kept {amount(Limits(state).sizes[None][0])} units: the usage log has no readings yet"
    cache = state.setdefault("fit_windows", {})
    fit, why = fit_limit(readings, projects_dir(), cache=cache)
    if fit:
        state["fit"] = fit
    kept, date = Limits(state).sizes[None]
    lines = [f"weekly limit fitted: {why}" if fit else f"kept {amount(kept)} units ({date}): {why}"]
    fits = state.setdefault("offer_fits", {})
    for key in sorted({offer_key(span[0]) for span in window_spans(readings)} - {None}):
        fit, why = fit_limit(readings, projects_dir(), cache=cache, offer=key)
        if fit:
            fits[key] = fit
        kept = amount(Limits(state).sizes[key][0])
        lines.append(f"during the offer of {key} " + (f"fitted: {why}" if fit else f"{kept} units: {why}"))
    return "\n".join(lines)


def refit_if_new(state):
    """`scan` refits only when the log has readings newer than the last check, or the fit is from before OFFERS."""
    readings = read_log()
    checked = parse_time(state.get("fit_checked", ""))
    if readings and (checked is None or readings[-1]["ts"] > checked or "offer_fits" not in state):
        refit(state)


def calibrate(out=None):
    out = out or sys.stdout
    folder = spend_dir.data_dir()
    migrate_state(folder)
    state = load_state(folder)
    print(refit(state), file=out)
    with scan_lock(folder, LOCK_WAIT_FULL_S) as held:
        if not held:
            print("scan busy: the fit was not saved, run calibrate again", file=sys.stderr)
            return 1
        fresh = load_state(folder)  # a scan may have finished meanwhile: keep its offsets, set only the fit keys
        for key in ("fit", "fit_checked", "fit_windows", "offer_fits"):
            if key in state:
                fresh[key] = state[key]
        save_state(folder, fresh)
    return 0


# ---------------------------------------------------------------- one session

def share_text(pct, tilde=True):
    if pct < 0.1:
        return "<0.1%"
    return f"{'~' if tilde else ''}{pct:.1f}%"


def session_files(session_id, path):
    """The main transcripts of a session (a resumed copy is another file) from an id or a path; [] when none."""
    if path:
        return [Path(path)] if Path(path).is_file() else []
    root = projects_dir()
    return sorted(root.glob(f"*/{session_id}.jsonl")) if root.is_dir() else []


def subagent_files(mains):
    return sorted({file for main in mains for file in (main.with_suffix("") / "subagents").rglob("*.jsonl")})


def sum_units(files, seen, limits):
    """`(Share, files with units)` of transcript files, a message id once over `seen`."""
    total, used = Share(limits), 0
    for file in files:
        before = total.units
        for stamp, mid, value in usage_messages(file):
            if mid and mid in seen:
                continue
            if mid:
                seen.add(mid)
            total.add(value, stamp)
        used += total.units > before
    return total, used


def session(session_id=None, path=None, subagents=True, out=None, err=None):
    """Print a session's units as a share of the weekly limit (see the module doc); exit code 2 when not found."""
    out, err = out or sys.stdout, err or sys.stderr
    session_id = session_id or os.environ.get("CLAUDE_CODE_SESSION_ID")
    if not session_id and not path:
        print("no session: give --id or --path, or run inside a Claude Code session (CLAUDE_CODE_SESSION_ID)", file=err)
        return 2
    mains = session_files(session_id, path)
    if not mains:
        print(f"no transcript found for {path or session_id} under {projects_dir()}", file=err)
        return 2
    migrate_state(spend_dir.data_dir())  # the fit of the old retro state, on the first run
    seen, limits = set(), Limits()
    main, _ = sum_units(mains, seen, limits)
    sub, runs = sum_units(subagent_files(mains) if subagents else [], seen, limits)
    both = joined(main, sub)
    print(f"{share_text(both.pct)} of the weekly limit, estimate", file=out)
    parts = [f"main {share_text(main.pct, False)}"]
    if subagents:
        parts.append(f"subagents {share_text(sub.pct, False)} ({runs} run{'' if runs == 1 else 's'})")
    print(f"{', '.join(parts)}; {amount(both.units)} units; limit {both.limit / 1e6:.0f}M units "
          f"(fit {both.date or limits.at()[1]})", file=out)
    return 0


def analyse_files(files, seen):
    """The merged `analyse` result of whole files (a message id once over `seen`), or None for no files."""
    merged = None
    for file in files:
        lines, _ = read_new_lines(file, 0)
        found = analyse(lines, seen)
        merged = merge(merged, found) if merged else found
    return merged


def add_days(share, found):
    """Add the per-day units of an `analyse` result to a `Share`."""
    for date, row in found["days"].items():
        share.add(row["units"], noon(date))


def subagent_runs(files, seen, efforts=None, share=None):
    """`[{"type", "model", "effort", "units"}]` of the subagent files that spent units, a message id once over `seen`;
    `efforts` maps a file's name to the reasoning level of its first assistant line (the key is left out when unknown);
    `share`: a `Share` that gets their units."""
    runs = []
    for file in files:
        lines, _ = read_new_lines(file, 0)
        found = analyse(lines, seen)
        if found["units"]:
            if share:
                add_days(share, found)
            kind = session_label(file, file.parents[2])[2][len("subagent "):] or "?"
            run = {"type": kind, "model": found["run_units"][0][0], "units": round(sum(found["units"].values()))}
            if (efforts or {}).get(file.stem):
                run["effort"] = efforts[file.stem]
            runs.append(run)
    return runs


def session_record(session_id, mains):
    """The per-session spend file's content (see the module doc) of a session's main files and its subagents."""
    seen = set()
    main = analyse_files(mains, seen)
    subs = subagent_files(mains)
    found = [session_signals(path, main["title"] if main else "") for path in mains]
    efforts = {run["id"]: run["effort"] for result in found for run in result["runs"]}
    limits = Limits()
    main_share, sub_share, rework_share, waste_share = (Share(limits) for _ in range(4))
    if main:
        add_days(main_share, main)
    runs = subagent_runs(subs, seen, efforts, sub_share)
    whole = joined(main_share, sub_share)
    reasks = [event for result in found for event in result["events"] if event["kind"] == "reask"]
    for event in reasks:
        rework_share.add(event["units"], event["stamp"])
    main_units = sum(main["units"].values()) if main else 0
    sub_units = sum(run["units"] for run in runs)
    models = Counter(main["units"] if main else {})
    waste = {"idle": 0.0, "cold": 0.0, "bloat": 0.0, "wakes": 0}
    for date, row in (main["days"].items() if main else []):
        waste_share.add(row["idle"] + row["cold"] + row["bloat"], noon(date))
        for key in waste:
            waste[key] += row[key]
    wasted = waste["idle"] + waste["cold"] + waste["bloat"]
    for run in runs:
        models[run["model"]] += run["units"]
    return {
        "v": 1, "session": session_id, "written": now_utc().strftime("%Y-%m-%dT%H:%M:%SZ"),
        "title": main["title"] if main else "", "cwd": (main["cwd"] if main else None) or "",
        "units": round(main_units + sub_units), "share_pct": round(whole.pct, 3),
        "limit_units": round(whole.limit), "limit_date": whole.date or limits.at()[1],
        "main": {"units": round(main_units), "share_pct": round(main_share.pct, 3),
                 "turns": main["turns"] if main else 0},
        "subagents": {"units": round(sub_units), "share_pct": round(sub_share.pct, 3), "runs": runs[:RUNS_KEPT]},
        "models": {family: round(units) for family, units in models.items()},
        "waste": {"units": round(wasted), "share_pct": round(waste_share.pct, 3), "idle": round(waste["idle"]),
                  "cold": round(waste["cold"]), "bloat": round(waste["bloat"]), "wakes": waste["wakes"]},
        "rework": {"units": round(rework_share.units), "share_pct": round(rework_share.pct, 3), "reasks": len(reasks)},
        "model": next((result["model"] for result in found if result["model"]), None),
        "effort": next((result["effort"] for result in found if result["effort"]), None),
    }


def sessions_dir():
    return spend_dir.data_dir() / "sessions"


def write_session(session_id=None, path=None, out=None, err=None, archive=False):
    """Write the session's spend file; exit code 2 when the session or its file is not found. `archive`: then also
    write the weekly archive line of the previous window when it is missing (the SessionEnd run, never its own 10 s)."""
    out, err = out or sys.stdout, err or sys.stderr
    session_id = session_id or os.environ.get("CLAUDE_CODE_SESSION_ID")
    if path:
        session_id = Path(path).stem
    if not session_id:
        print("no session: give --id or --path, or run inside a Claude Code session (CLAUDE_CODE_SESSION_ID)", file=err)
        return 2
    mains = session_files(session_id, path)
    if not mains:
        print(f"no transcript found for {path or session_id} under {projects_dir()}", file=err)
        return 2
    folder = spend_dir.data_dir()
    migrate_state(folder)
    target = sessions_dir() / f"{Path(session_id).name}.json"
    write_json(target, session_record(session_id, mains))
    limit = time.time() - SESSIONS_KEPT_DAYS * 86400
    for old in sessions_dir().glob("*.json"):
        with contextlib.suppress(OSError):
            if old != target and old.stat().st_mtime < limit:
                old.unlink()
    print(f"wrote {target}", file=out)
    if archive:
        with contextlib.suppress(OSError):
            archive_previous(use_store=False)  # at a session's end nothing waits for the store's import
    return 0


def range_units(path, start, end):
    """The units of the main-chain assistant messages on the complete lines of `path` in the byte range [start, end), an
    id once (the wake counter of `dev-kit-sessions size --wakes` runs this)."""
    try:
        with open(path, "rb") as handle:
            handle.seek(start)
            data = handle.read(max(0, end - start))
    except OSError:
        return 0.0
    units, seen = 0.0, set()
    for raw in data.splitlines():
        parsed = usage_message(raw, main_only=True)
        if parsed and not (parsed[1] and parsed[1] in seen):
            if parsed[1]:
                seen.add(parsed[1])
            units += parsed[2]
    return units


# ---------------------------------------------------------------- the weekly stats and the archive

def stats_events(path, main):
    """The events of one transcript, in file order, for `collect`: `("title", text)`, `("owner", command or None)` (a real
    owner message, with the slash command it launched), `("skill", name)` (a Skill tool call), `("msg", time, id, units,
    model)`. A main transcript only gives titles, owner messages and skills.

    Lines that cannot be one of these are skipped before parsing, so a week of transcripts reads fast."""
    try:
        handle = open(path, "rb")
    except OSError:
        return
    with handle:
        for raw in handle:
            has_usage = b'"usage"' in raw and b'"assistant"' in raw
            if not has_usage and not (main and (b'"Skill"' in raw or b"custom-title" in raw or b'"user"' in raw)):
                continue
            if not has_usage and b'"tool_result"' in raw:
                continue
            try:
                entry = json.loads(raw)
            except ValueError:
                continue
            message = entry.get("message") if isinstance(entry, dict) else None
            kind = entry.get("type") if isinstance(entry, dict) else None
            if kind == "custom-title" and entry.get("customTitle"):
                yield "title", str(entry["customTitle"])
            elif kind == "user" and main and isinstance(message, dict) and not entry.get("isMeta"):
                content = message.get("content")
                origin = entry.get("origin")
                text = content if isinstance(content, str) else " ".join(
                    str(block.get("text") or "") for block in content or [] if isinstance(block, dict))
                woken = (origin.get("kind") if isinstance(origin, dict) else None) in WAKE_ORIGINS
                if woken or "<summary>Agent " in text or text.startswith("<task-notification"):
                    continue  # a background task or a finished subagent: the same work goes on
                found = COMMAND_NAME.search(text)
                yield "owner", found.group(1) if found else None
            elif kind == "assistant" and isinstance(message, dict):
                usage, model = message.get("usage"), message.get("model")
                if isinstance(usage, dict) and model != "<synthetic>":
                    yield "msg", parse_time(entry.get("timestamp")), message.get("id"), units_of(usage, model), model
                if main and isinstance(message.get("content"), list):
                    for block in message["content"]:
                        given = block.get("input") if isinstance(block, dict) else None
                        if (isinstance(block, dict) and block.get("type") == "tool_use" and block.get("name") == "Skill"
                                and isinstance(given, dict) and given.get("skill")):
                            yield "skill", str(given["skill"])


def skill_name(name):
    """A skill as shown: no slash, no plugin prefix."""
    return str(name).lstrip("/").rpartition(":")[2]


def model_name(model):
    model = str(model or "").lower()
    return next((name.capitalize() for name in MODEL_NAMES if name in model), "Other")


def repo_name(folder):
    """The project of a project folder: a worktree counts to its repository, the throwaway job folders of Claude to
    `claude-jobs`, the home folder to `~`."""
    if "--claude-jobs-" in folder:
        return "claude-jobs"
    if re.fullmatch(r"[A-Za-z]--Users-[^-]+", folder):
        return "~"
    return project_name(folder).partition("/")[0] or "?"


CAUSES = ("large context", "cold restarts", "expensive models", "duplicated work", "rework")  # the keys of `causes`
COUNTS = ("reasks", "mismatches", "redone", "duplicates")  # the keys of `counts`
EXPENSIVE_MODELS = ("Opus", "Fable")  # helper runs on these models are the `expensive models` cause
EVENT_COUNTS = {"reask": "reasks", "mismatch": "mismatches", "redone": "redone", "dup_shared": "duplicates",
                "dup_reread": "duplicates", "dup_launch": "duplicates"}


def prompt_tokens(usage):
    """The prompt of one message: input, cache read and cache write tokens."""
    five, hour = cache_writes(usage)
    return number(usage.get("input_tokens")) + number(usage.get("cache_read_input_tokens")) + five + hour


def cause_lines(path):
    """What `cause_units` reads of a transcript, in file order: None for a user line that starts a turn, `(time, usage or
    None, model, message id)` for an assistant line."""
    for entry in entries_of(path):
        kind = entry.get("type")
        message = entry.get("message") if isinstance(entry.get("message"), dict) else {}
        content = message.get("content")
        if kind == "user" and not entry.get("isMeta") and not (
                isinstance(content, list) and any(isinstance(b, dict) and b.get("type") == "tool_result" for b in content)):
            yield None
        if kind == "assistant":
            yield parse_time(entry.get("timestamp")), message.get("usage"), message.get("model"), message.get("id")


def cause_units(lines, start, end, seen):
    """`(large context, cold restarts)` units of the messages of one transcript (its `cause_lines`) dated in [start, end),
    a message id once over `seen` (module doc, Stats): the whole units of every message with a prompt above LARGE_PROMPT
    tokens, and the cache-write units of the first message of any turn (the owner's too) that came after the cache lifetime since the
    previous message of the file (5 min after a 5-minute write, 60 after a 1-hour write)."""
    large = cold = 0.0
    turn_open, previous, ttl = False, None, COLD_TTL_MIN["1h"]
    for line in lines:
        if line is None:
            turn_open = True
            continue
        stamp, usage, model, mid = line
        first = turn_open
        turn_open = False
        late = bool(first and stamp and previous and (stamp - previous).total_seconds() / 60 >= ttl)
        if stamp:
            previous = stamp
        if not isinstance(usage, dict) or model == "<synthetic>":
            continue
        counted = bool(stamp and start <= stamp < end) and not (mid and mid in seen)
        if counted and mid:
            seen.add(mid)
        if counted and prompt_tokens(usage) > LARGE_PROMPT:
            large += units_of(usage, model)
        if counted and late:
            cold += waste_of(usage, model)[0]
        five, hour = cache_writes(usage)
        ttl = COLD_TTL_MIN["1h"] if hour else COLD_TTL_MIN["5m"] if five else ttl
    return large, cold


def window_events(path, start, end, causes, counts, limits):
    """Add the signal events of the main transcript `path` dated in [start, end) to `causes` (units, every event) and
    `counts` (every re-ask; a mismatch or redone step only of NOTE_WASTE_PCT of the weekly limit or more; the
    duplicate-work cases of a session's day that reach it together)."""
    duplicates = {}  # local day -> [units, cases]
    for event in session_signals(path)["events"]:
        if event["stamp"] is None or not start <= event["stamp"] < end:
            continue
        if event["kind"].startswith("dup_"):
            causes["duplicated work"] += event["units"]
            day = duplicates.setdefault(event_day(event), [0.0, 0])
            day[0] += event["units"]
            day[1] += event["count"]
            continue
        if event["kind"] == "reask":
            causes["rework"] += event["units"]
        if event["kind"] == "reask" or noted(event, limits.at(event["stamp"])[0]):
            counts[EVENT_COUNTS[event["kind"]]] += event["count"]
    counts["duplicates"] += sum(cases for day, (units, cases) in duplicates.items()
                                if percent(units, limits.of_day(day)) >= NOTE_WASTE_PCT)


class StoredWindow:
    """What `collect` needs of the window [start, end) from the store: `paths` (the files the store answers for), and per
    file the events of `stats_events` and the lines of `cause_lines`."""

    def __init__(self, start, end, files, root, project=None):
        low, high = stored_bounds(start, end)
        only = ""
        if project and project.isascii():
            name = project.lower().replace("'", "''")
            only = f" AND file_id IN (SELECT id FROM files WHERE lower(repo) = '{name}')"
        hot = f"file_id IN (SELECT file_id FROM messages WHERE ts < '{high}' AND last_ts >= '{low}'{only})"
        found = stored_rows(
            f"{STORED_FILES} UNION ALL {STORED_MESSAGES} WHERE {hot} "
            "UNION ALL SELECT 't', file_id, pos, has_agent_summary OR is_task_notification, NULL, command, NULL, NULL, origin, "
            f"NULL, NULL, NULL, NULL FROM turns WHERE is_meta = 0 AND is_result = 0 AND {hot} "
            "UNION ALL SELECT 'k', file_id, pos, NULL, NULL, NULL, NULL, NULL, target, NULL, NULL, NULL, NULL FROM tool_calls "
            f"WHERE tool = 'Skill' AND target <> '' AND {hot} "
            "UNION ALL SELECT 's', NULL, NULL, NULL, NULL, name, NULL, NULL, session_id, NULL, NULL, NULL, NULL FROM sessions "
            "WHERE name IS NOT NULL", root, files)
        self.paths, self.rows, every = found or ({}, {}, [])
        self.names = {row["a"]: row["b"] for row in every if row["k"] == "s"}
        self.copies = Counter(row["b"] for row in every if row["k"] == "f" and row["q"])  # main files per session id

    def title(self, path):
        """The last title of a main transcript; read from the file when its session id has several (a copy in another
        folder, a rewritten file), where the store keeps one name for all."""
        if self.copies[path.stem] < 2:
            return self.names.get(path.stem)
        return last_title(path)

    def events(self, path, main):
        rows = self.rows.get(self.paths[path], ())
        if main:
            title = self.title(path)
            if title:
                yield "title", title
        found = [(pos, 0, ("msg", stamp, mid, units_of(usage, model), model))
                 for pos, stamp, usage, model, mid in message_lines(rows) if usage is not None and model != "<synthetic>"]
        for row in rows if main else ():
            if row["k"] == "k":
                found.append((row["p"], 1, ("skill", row["a"])))
            elif row["k"] == "t" and not row["q"] and row["a"] not in WAKE_ORIGINS:
                found.append((row["p"], 0, ("owner", row["b"])))
        for _, _, event in sorted(found, key=lambda item: item[:2]):
            yield event

    def lines(self, path):
        rows = self.rows.get(self.paths[path], ())
        found = [(pos, (stamp, usage, model, mid)) for pos, stamp, usage, model, mid in message_lines(rows)]
        found += [(row["p"], None) for row in rows if row["k"] == "t"]
        return [line for _, line in sorted(found, key=lambda item: item[0])]


def last_title(path):
    title = None
    for raw in read_new_lines(path, 0)[0]:
        if b"custom-title" in raw:
            with contextlib.suppress(ValueError):
                entry = json.loads(raw)
                if isinstance(entry, dict) and entry.get("type") == "custom-title" and entry.get("customTitle"):
                    title = str(entry["customTitle"])
    return title


SHARE_GROUPS = ("projects", "tasks", "agents", "skills")


def collect(start, end, root=None, project=None, use_store=True):
    """Where the units of the window [start, end) went, over ALL transcripts under `root` (subagents included, a message
    id once, the scan's weights): `{"units", "projects", "tasks", "agents", "skills", "skill_runs", "causes",
    "counts", "limit_units", "shares"}`. `project`: only the transcripts of the project of that name (`repo_name`, case ignored). `use_store`: ask the
    store of records first (module doc, Store).

    projects/tasks/skills map a name to units; agents map `type · Model` to `{"units", "runs", "usual"}` (a run is one
    subagent file with units in the window, usual the median units per run); `skill_runs` maps a skill to the number of
    its launches that have units in the window. A subagent's units go to its parent
    session's task. `causes` maps each of CAUSES to units and `counts` each of COUNTS to a number (the signals of the
    module doc, Waste signals; the causes may overlap). `shares` maps each of SHARE_GROUPS to name -> per cent of the weekly
    limit, every message counted with the size that held at its time; `limit_units` is the mean size that gives the window's
    share. See the module doc, Stats."""
    root = root or projects_dir()
    wanted = project.casefold() if project else None
    state_titles = load_state(spend_dir.data_dir()).get("titles", {})
    first = start.timestamp()
    seen = set()
    seen_causes = set()
    causes, counts = Counter(), Counter()
    projects, sessions, skills = Counter(), Counter(), Counter()  # sessions: (project folder, session) -> units
    skill_runs = Counter()
    limits = Limits()
    session_pct, agent_pct, skill_pct = Counter(), Counter(), Counter()  # the same in per cent of the weekly limit
    titles = {}
    runs = defaultdict(list)  # (type, Model) -> units per run
    files = sorted((path, mtime) for path, mtime in transcripts(root) if mtime >= first)
    stored = StoredWindow(start, end, files, root, project) if use_store else None
    for path, _ in files:
        in_store = stored is not None and path in stored.paths
        folder, session, sub = session_label(path, root)
        if wanted and repo_name(folder).casefold() != wanted:
            continue
        total, models, spent = 0.0, Counter(), Share(limits)
        skill, skill_counted = None, False
        for event in stored.events(path, not sub) if in_store else stats_events(path, main=not sub):
            if event[0] == "title":
                titles[(folder, session)] = event[1]
            elif event[0] == "owner":
                skill = skill_name(event[1]) if event[1] and event[1].lstrip("/") not in BUILTIN_COMMANDS else None
                skill_counted = False
            elif event[0] == "skill":
                if skill_name(event[1]) != skill:  # the same skill again inside its own launch is one run
                    skill_counted = False
                skill = skill_name(event[1])
            else:
                _, stamp, mid, units, model = event
                if stamp is None or not start <= stamp < end or (mid and mid in seen):
                    continue
                if mid:
                    seen.add(mid)
                total += units
                spent.add(units, stamp)
                models[model_name(model)] += units
                if skill and not sub:
                    skills[skill] += units
                    skill_pct[skill] += percent(units, limits.at(stamp)[0])
                    if not skill_counted:
                        skill_counted = True
                        skill_runs[skill] += 1
        lines = stored.lines(path) if in_store else cause_lines(path)
        large, cold = cause_units(lines, start, end, seen_causes)
        causes["large context"] += large
        causes["cold restarts"] += cold
        if not sub:
            window_events(path, start, end, causes, counts, limits)
        if total:
            projects[repo_name(folder)] += total
            sessions[(folder, session)] += total
            session_pct[(folder, session)] += spent.pct
            if sub:
                kind = sub[len("subagent "):].rpartition(":")[2] or "?"
                family = models.most_common(1)[0][0]
                runs[(kind, family)].append(total)
                agent_pct[f"{kind} · {family}"] += spent.pct
                if family in EXPENSIVE_MODELS:
                    causes["expensive models"] += total
    tasks, task_pct, project_pct = Counter(), Counter(), Counter()
    for (folder, session), units in sessions.items():
        title = titles.get((folder, session)) or state_titles.get(f"{folder}/{session}") or session[:8]
        tasks[f"{repo_name(folder)} · {title}"] += units
        task_pct[f"{repo_name(folder)} · {title}"] += session_pct[(folder, session)]
        project_pct[repo_name(folder)] += session_pct[(folder, session)]
    agents = {f"{kind} · {model}": {"units": sum(values), "runs": len(values), "usual": median(values)}
              for (kind, model), values in runs.items()}
    shares = {"projects": dict(project_pct), "tasks": dict(task_pct), "agents": dict(agent_pct), "skills": dict(skill_pct)}
    pct = sum(project_pct.values())
    return {"units": sum(projects.values()), "limit_units": sum(projects.values()) * 100 / pct if pct else limits.at()[0],
            "shares": shares, "projects": dict(projects), "tasks": dict(tasks), "agents": agents,
            "skills": dict(skills), "skill_runs": dict(skill_runs), "causes": {name: causes[name] for name in CAUSES},
            "counts": {name: counts[name] for name in COUNTS}}


def log_windows(readings):
    """`(start, end, per cent)` of each weekly window of the log with a numeric reset time, oldest first: the end is the
    reset time of its newest reading, the start a week before, the per cent that reading's. Reset times under
    WINDOW_ROUND_S apart are one window."""
    groups = []
    for reading in sorted((r for r in readings if statusline.number(r["resets"]) is not None),
                          key=lambda reading: reading["resets"]):
        if groups and reading["resets"] - groups[-1][-1]["resets"] < WINDOW_ROUND_S:
            groups[-1].append(reading)
        else:
            groups.append([reading])
    found = []
    for rows in groups:
        last = max(rows, key=lambda reading: reading["ts"])
        try:
            end = datetime.datetime.fromtimestamp(last["resets"], datetime.timezone.utc)
        except (OverflowError, OSError, ValueError):
            continue
        found.append((end - WEEK, end, last["pct"]))
    return found


def current_window(readings, now):
    """`(start, end, per cent or None)` of the current weekly window: the newest reading with a numeric reset time gives
    the end and the per cent. A window that ended since (no reading in the next one yet) is stepped on by whole weeks,
    with no per cent. No such reading: the last 7 days."""
    numbered = [reading for reading in readings if statusline.number(reading["resets"]) is not None]
    if not numbered:
        return now - WEEK, now + datetime.timedelta(seconds=1), None
    try:
        end = datetime.datetime.fromtimestamp(numbered[-1]["resets"], datetime.timezone.utc)
    except (OverflowError, OSError, ValueError):
        return now - WEEK, now + datetime.timedelta(seconds=1), None
    pct = numbered[-1]["pct"]
    while end <= now:
        end += WEEK
        pct = None
    return end - WEEK, end, pct


def weekly_path():
    return spend_dir.data_dir() / WEEKLY_NAME


def read_weekly():
    """The archived weeks of `weekly.jsonl`, oldest first."""
    weeks = []
    try:
        lines = weekly_path().read_text(encoding="utf-8").splitlines()
    except OSError:
        return weeks
    for line in lines:
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if isinstance(entry, dict) and parse_time(entry.get("end")):
            weeks.append(entry)
    return sorted(weeks, key=lambda entry: entry["end"])


def stamp_text(moment):
    return moment.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def closed_windows(now):
    """`(start, end, per cent)` of every weekly window of the log that has ended and is young enough for its
    transcripts to be kept, oldest first."""
    return [window for window in log_windows(read_log())
            if window[1] <= now and window[1] >= now - datetime.timedelta(days=ARCHIVE_MAX_AGE_DAYS)]


def is_archived(window):
    return any(abs((parse_time(entry["end"]) - window[1]).total_seconds()) < WINDOW_ROUND_S for entry in read_weekly())


def archive_previous(now=None, use_store=True):
    """Append every closed weekly window of the log (`closed_windows`) that is not in `weekly.jsonl` yet, oldest first
    (never cut, one line per window): a run after several quiet weeks loses none that is still young enough. True when a
    line was written. A lock file keeps two runs from appending the same window twice."""
    now = now or now_utc()
    wrote = False
    for window in closed_windows(now):
        if is_archived(window):
            continue
        with file_lock(spend_dir.data_dir() / WEEKLY_LOCK, LOCK_WAIT_FULL_S, LOCK_STALE_S) as held:
            if not held or is_archived(window):  # the other run wrote it while this one waited
                continue
            start, end, pct = window
            data = collect(start, end, use_store=use_store)
            record = {"v": 1, "start": stamp_text(start), "end": stamp_text(end), "pct": pct,
                      "units": round(data["units"]), "limit_units": round(data["limit_units"]),
                      **{name: {key: round(value) for key, value in data[name].items()}
                         for name in ("projects", "tasks", "skills")},
                      "shares": {name: {key: round(value, 3) for key, value in data["shares"][name].items()}
                                 for name in SHARE_GROUPS},
                      "agents": {key: {field: round(value) for field, value in row.items()}
                                 for key, row in data["agents"].items()},
                      "causes": {key: round(value) for key, value in data["causes"].items()}, "counts": data["counts"]}
            weekly_path().parent.mkdir(parents=True, exist_ok=True)
            with open(weekly_path(), "a", encoding="utf-8") as handle:
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")
            wrote = True
    return wrote


def runs_text(count):
    last, last_two = count % 10, count % 100
    word = "запуск" if last == 1 and last_two != 11 else "запуски" if 2 <= last <= 4 and not 12 <= last_two <= 14 \
        else "запусків"
    return f"{count} {word}"


def share_cell(share):
    return "<1%" if share < 1 else f"{int(share + 0.5)}%"


def group_lines(title, rows, shares, agents=False, full=False):
    """The lines of one group: a heading and `(name, units, agent row)` rows, largest first, as `name   share` (`shares`: name -> per cent); agents
    add the runs (`full`: and the usual units per run on every row)."""
    cells = [(name, share_cell(number(shares.get(name))), row) for name, _, row in rows]
    width = max(len(name) for name, _, _ in cells)
    cell = max(len(text) for _, text, _ in cells)
    lines = [title]
    for index, (name, text, row) in enumerate(cells):
        extra = ""
        if agents:
            if full:
                extra = f"  ({runs_text(row['runs'])}, зазвичай {amount(row['usual'])} на запуск)"
            else:
                extra = f"  ({runs_text(row['runs']) if index == 0 else row['runs']})"
        lines.append(f"  {name.ljust(width)}   {text.rjust(cell)}{extra}")
    return lines


CAUSE_NAMES = {"large context": "Великий контекст", "cold restarts": "Холодні перезапуски",
               "expensive models": "Дорогі моделі", "duplicated work": "Дубльована робота", "rework": "Переробка"}
COUNT_NAMES = {"reasks": "Перепитування", "mismatches": "модель вище за файл", "redone": "повтори кроку",
               "duplicates": "дубльована робота"}


def cause_share(share):
    return "0%" if share <= 0 else share_cell(share)


def cause_lines_text(data, before):
    """The block «Куди пішли токени»: a line per cause with its share of the window's units and, from the archived week
    `before` (None: no such week), the same share of that week or `немає даних` when it has no `causes`; then the counts."""
    total = data["units"]
    width = max(len(name) for name in CAUSE_NAMES.values())
    last = before.get("causes") if isinstance(before, dict) and isinstance(before.get("causes"), dict) else None
    before_total = number(before.get("units")) if isinstance(before, dict) else 0
    lines = ["Куди пішли токени"]
    shares = [cause_share(data["causes"].get(key, 0) * 100 / total) for key in CAUSE_NAMES]
    cell = max(len(text) for text in shares)
    for (key, name), text in zip(CAUSE_NAMES.items(), shares):
        if last is not None and before_total > 0:
            then = f"минулого тижня {cause_share(number(last.get(key)) * 100 / before_total)}"
        else:
            then = "минулого тижня немає даних"
        lines.append(f"  {name.ljust(width)}   {text.rjust(cell)}  ({then})")
    counts = data.get("counts") or {}
    lines.append("  " + ", ".join(f"{name} {int(number(counts.get(key)))}" for key, name in COUNT_NAMES.items()))
    return lines


def shares_of(data, pct, limit):
    """`(per cent of the window, {group: {name: per cent}})` of the weekly limit: the `shares` of `collect` data (a week archived
    before them: units over `limit`), scaled so that the projects add up to the header's per cent `pct` when there is one."""
    shares = data.get("shares")
    if not isinstance(shares, dict):
        shares = {name: {key: percent(number(row["units"] if name == "agents" else row), limit)
                         for key, row in data[name].items()} for name in SHARE_GROUPS}
    total = sum(shares["projects"].values())
    scale = pct / total if pct and total else 1
    return pct or total, {name: {key: value * scale for key, value in shares[name].items()} for name in SHARE_GROUPS}


def render_stats(data, start, end, pct, limit, detail=None, before=None):
    """The stats table (see the module doc) of `collect` data, with the shares of `shares_of`. `before`: the archived week the causes block compares with."""
    total = data["units"]
    used, shares = shares_of(data, pct, limit)
    head = f"витрачено {used:.0f}%" if pct else f"витрачено ~{used:.0f}% (обчислено з одиниць і ліміту)"
    lines = [f"Тиждень ліміту: {start.astimezone():%d.%m} - {end.astimezone():%d.%m}, {head}"]
    if not total:
        return lines + ["", "Витрат у цьому тижні не знайдено."]

    def ranked(name, top):
        rows = sorted(((key, value, None) for key, value in data[name].items() if value > 0), key=lambda row: -row[1])
        return rows if detail == name else rows[:top]

    agent_rows = sorted(((key, row["units"], row) for key, row in data["agents"].items() if row["units"] > 0),
                        key=lambda row: -row[1])
    groups = [("projects", "Проєкти", ranked("projects", None), False),
              ("tasks", "Задачі" if detail == "tasks" else f"Задачі (топ-{STATS_TOP})", ranked("tasks", STATS_TOP), False),
              ("agents", "Агенти", agent_rows if detail == "agents" else agent_rows[:STATS_TOP], True),
              ("skills", "Скіли (приблизно)", ranked("skills", STATS_TOP), False)]
    if detail is None and "causes" in data:
        lines += [""] + cause_lines_text(data, before)
    for name, title, rows, agents in groups:
        if rows and detail in (None, name):
            lines += [""] + group_lines(title, rows, shares[name], agents, full=detail == "agents")
    return lines


def json_report(data, start, end, pct, limit, before, current, closed):
    """The `stats --json` object (module doc, Stats, JSON) of `collect` data: the shares the table shows, as numbers."""
    total = data["units"]
    estimated = not pct
    head, shares = shares_of(data, pct, limit)

    def share_of(group, key):
        return round(number(shares[group].get(key)), 3)

    def ranked(name):
        return sorted(((key, value) for key, value in data[name].items() if value > 0), key=lambda row: -row[1]) \
            if total else []

    last = before.get("causes") if isinstance(before, dict) and isinstance(before.get("causes"), dict) else None
    before_total = number(before.get("units")) if isinstance(before, dict) else 0
    causes = None
    if total and isinstance(data.get("causes"), dict):
        causes = [{"key": key, "name": name, "share": round(number(data["causes"].get(key)) * 100 / total, 3),
                   "before": round(number(last.get(key)) * 100 / before_total, 3)
                   if last is not None and before_total > 0 else None}
                  for key, name in CAUSE_NAMES.items()]
    tasks = []
    for key, _ in ranked("tasks"):
        project, _, title = key.partition(" · ")
        tasks.append({"name": title, "project": project, "share": share_of("tasks", key)})
    agents = []
    for key, _ in sorted(((key, row["units"]) for key, row in data["agents"].items() if row["units"] > 0),
                             key=lambda row: -row[1]) if total else []:
        kind, _, model = key.partition(" · ")
        agents.append({"type": kind, "model": model, "share": share_of("agents", key), "runs": int(data["agents"][key]["runs"])})
    counts = data.get("counts")
    current_start, current_end, current_pct = current
    return {"v": 1, "closed": closed, "start": stamp_text(start), "end": stamp_text(end), "pct": head,
            "estimated": estimated, "units": total, "causes": causes,
            "counts": {key: int(number(counts.get(key))) for key in COUNTS} if isinstance(counts, dict) else None,
            "projects": [{"name": key, "share": share_of("projects", key)} for key, _ in ranked("projects")],
            "tasks": tasks, "agents": agents, "skills": [{"name": key, "share": share_of("skills", key)}
                                                         for key, _ in ranked("skills")],
            "current": {"start": stamp_text(current_start), "end": stamp_text(current_end),
                        "pct": current_pct if current_pct else None}}


def project_window(project, start, end):
    """What one project (None: every project) spent in [start, end): units, the share of the weekly limit, its helpers
    (`type · Model` -> units, runs, units per run) and its skills (name -> units, launches)."""
    data = collect(start, end, project=project)
    shares = data["shares"]
    helpers = {}
    for key, row in data["agents"].items():
        if row["units"] > 0:
            kind, _, model = key.partition(" · ")
            runs = int(row["runs"])
            helpers[key] = {"type": kind, "model": model, "units": row["units"], "runs": runs,
                            "per_run": row["units"] / max(runs, 1), "share": shares["agents"][key]}
    skills = {name: {"units": units, "runs": int(data.get("skill_runs", {}).get(name, 0)),
                     "share": shares["skills"][name]}
              for name, units in data["skills"].items() if units > 0}
    name = next(iter(data["projects"]), project) if project else None
    return {"project": name, "start": start, "end": end, "units": data["units"],
            "limit_units": data["limit_units"], "share": sum(shares["projects"].values()), "helpers": helpers, "skills": skills}


def project_report(project, days, compare, now=None):
    """The numbers of `stats --days N [--project NAME] [--compare]`: the last `days` days up to now (and, with `compare`,
    the `days` days before them, as far as the transcripts reach), as a dict `{"project", "days", "start", "end",
    "limit_units", "units", "share", "helpers", "skills", "biggest", "previous"}`. `share` is of the weekly limit (units
    over the limit in units, each message at the size of its time; `limit_units` is the mean size). `helpers` is largest first, each with `before` (the same helper in the previous period, or
    None) and `grew` (its units per run are above `before`'s); `skills` the same with `before` but no `grew`; `biggest` the helper or
    skill with the most units; `previous` the previous period's `start`, `end`, `units` and `share` (None without
    `compare`)."""
    now = now or now_utc()
    span = datetime.timedelta(days=days)
    current = project_window(project, now - span, now)
    before = project_window(project, now - 2 * span, now - span) if compare else None
    helpers = []
    for row in sorted(current["helpers"].values(), key=lambda row: -row["units"]):
        was = before["helpers"].get(f"{row['type']} · {row['model']}") if before else None
        helpers.append({**row, "before": was,
                        "grew": bool(was and was["per_run"] > 0 and row["per_run"] > was["per_run"])})
    skills = [{"name": name, **row,
               "before": before["skills"].get(name) if before else None}
              for name, row in sorted(current["skills"].items(), key=lambda item: -item[1]["units"])]
    candidates = [{"kind": "helper", "name": f"{row['type']} · {row['model']}", "units": row["units"],
                   "share": row["share"]} for row in helpers]
    candidates += [{"kind": "skill", "name": row["name"], "units": row["units"], "share": row["share"]}
                   for row in skills]
    previous = None
    if before:
        previous = {key: before[key] for key in ("start", "end", "units", "share")}
    return {"project": current["project"] or project, "days": days, "start": current["start"], "end": current["end"],
            "limit_units": current["limit_units"], "units": current["units"], "share": current["share"], "helpers": helpers,
            "skills": skills, "biggest": max(candidates, key=lambda row: row["units"], default=None),
            "previous": previous}


def days_text(days):
    return f"{days:g} дн."


def project_lines(report, compare):
    """The chat text of `project_report`: the share of the weekly limit, with the previous period's when compared, the
    biggest consumer, then the helpers (runs, units per run, `зросло` when it grew) and the skills."""
    def span(start, end):
        return f"{start.astimezone():%d.%m} - {end.astimezone():%d.%m}"

    who = f"Проєкт {report['project']}" if report["project"] else "Усі проєкти"
    lines = [f"{who}, останні {days_text(report['days'])} ({span(report['start'], report['end'])}): "
             f"~{pct_text(report['share'])} тижневого ліміту ({amount(report['units'])} одиниць, обчислено з одиниць і "
             "ліміту)"]
    if compare:
        before = report["previous"]
        if before["units"]:
            lines.append(f"Попередні {days_text(report['days'])} ({span(before['start'], before['end'])}): "
                         f"~{pct_text(before['share'])} ({amount(before['units'])} одиниць)")
        else:
            lines.append(f"Попередні {days_text(report['days'])}: витрат не знайдено (транскрипти зберігаються "
                         "недовго)")
    if not report["units"]:
        return lines + ["", "Витрат за цей період не знайдено."]
    if report["biggest"]:
        biggest = report["biggest"]
        lines.append(f"Найбільше: {biggest['name']} ({'помічник' if biggest['kind'] == 'helper' else 'скіл'}), "
                     f"{pct_text(biggest['share'])} ({amount(biggest['units'])} одиниць)")
    if report["helpers"]:
        lines += ["", "Помічники"]
        for row in report["helpers"]:
            extra = f"{runs_text(row['runs'])}, {amount(row['per_run'])} на запуск"
            if compare:
                was = row["before"]
                extra += f"; було {amount(was['per_run'])}" if was else "; раніше не було"
                extra += ", зросло" if row["grew"] else ""
            lines.append(f"  {row['type']} · {row['model']}   {pct_text(row['share'])}  ({extra})")
    if report["skills"]:
        lines += ["", "Скіли (приблизно)"]
        for row in report["skills"]:
            lines.append(f"  {row['name']}   {pct_text(row['share'])}  ({runs_text(row['runs'])}, "
                         f"{amount(row['units'])} одиниць)")
    return lines


def project_json(report, compare):
    """The `stats --days --json` object (module doc, Stats, Project and period): shares in per cent of the weekly limit."""
    def helper(row):
        was = row["before"]
        return {"type": row["type"], "model": row["model"], "units": round(row["units"]), "share": round(row["share"], 3),
                "runs": row["runs"], "per_run": round(row["per_run"]),
                "before": {"units": round(was["units"]), "runs": was["runs"], "per_run": round(was["per_run"])}
                if was else None, "grew": row["grew"]}

    previous = report["previous"]
    return {"v": 1, "project": report["project"], "days": report["days"], "compare": compare,
            "start": stamp_text(report["start"]), "end": stamp_text(report["end"]), "limit_units": round(report["limit_units"]),
            "units": round(report["units"]), "share": round(report["share"], 3),
            "helpers": [helper(row) for row in report["helpers"]],
            "skills": [{"name": row["name"], "units": round(row["units"]), "share": round(row["share"], 3),
                        "runs": row["runs"], "before": {"units": round(row["before"]["units"]), "runs": row["before"]["runs"]}
                        if row.get("before") else None} for row in report["skills"]],
            "biggest": {**report["biggest"], "units": round(report["biggest"]["units"]),
                        "share": round(report["biggest"]["share"], 3)} if report["biggest"] else None,
            "previous": {"start": stamp_text(previous["start"]), "end": stamp_text(previous["end"]),
                         "units": round(previous["units"]), "share": round(previous["share"], 3)} if previous else None}


def stats(detail=None, week=0, out=None, err=None, as_json=False, project=None, days=None, compare=False):
    """Print where the weekly limit went (the current window, or an archived one with `week` -1, -2, ...); first writes
    the archive lines of the closed windows that are missing. `as_json`: the JSON object of the module doc instead of the
    table. Exit code 2 when the archived week is not there. `days` (with `project`, `compare`): instead the report of
    the last `days` days of one project, see `project_report`."""
    out, err = out or sys.stdout, err or sys.stderr
    folder = spend_dir.data_dir()
    migrate_state(folder)
    now = now_utc()
    try:
        archive_previous(now)
    except OSError as problem:
        print(f"the weekly archive was not written: {problem}", file=err)
    if days is not None:
        report = project_report(project, days, compare, now)
        if as_json:
            print(json.dumps(project_json(report, compare), ensure_ascii=False), file=out)
        else:
            print("\n".join(project_lines(report, compare)), file=out)
        return 0
    current = current_window(read_log(), now)
    if week < 0:
        weeks = read_weekly()
        if -week > len(weeks):
            print(f"no archived week {week}: weekly.jsonl has {len(weeks)} week(s)", file=err)
            return 2
        entry = weeks[week]
        data = {"units": number(entry.get("units")), "projects": entry.get("projects") or {},
                "tasks": entry.get("tasks") or {}, "skills": entry.get("skills") or {},
                "agents": {key: {"units": number(row.get("units")), "runs": number(row.get("runs")),
                                 "usual": number(row.get("usual"))}
                           for key, row in (entry.get("agents") or {}).items() if isinstance(row, dict)}}
        for name in ("causes", "counts", "shares"):  # optional: a line archived before them has none
            if isinstance(entry.get(name), dict):
                data[name] = entry[name]
        if data["units"] > 0 and any(name not in data for name in ("causes", "counts")):
            fresh = collect(parse_time(entry["start"]), parse_time(entry["end"]))  # from the transcripts still kept
            if fresh["units"] > 0:
                for name in ("causes", "counts"):
                    data.setdefault(name, fresh[name])
        start, end, pct = parse_time(entry["start"]), parse_time(entry["end"]), number(entry.get("pct"))
        earlier = weeks[week - 1] if -week < len(weeks) else None
        shown_limit = number(entry.get("limit_units")) or weekly_limit(stamp=start)[0]
    else:
        start, end, pct = current
        weeks = read_weekly()
        data, earlier = collect(start, end), weeks[-1] if weeks else None
        shown_limit = data["limit_units"]
    if as_json:
        print(json.dumps(json_report(data, start, end, pct, shown_limit, earlier, current, week < 0), ensure_ascii=False),
              file=out)
    else:
        print("\n".join(render_stats(data, start, end, pct, shown_limit, detail, earlier)), file=out)
    return 0


# ---------------------------------------------------------------- the SessionEnd hook

def spawn(argv):
    """Start a command detached from this process (no window, no console, outlives the caller)."""
    options = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL,
               "close_fds": True}
    if not WINDOWS:
        subprocess.Popen(argv, start_new_session=True, **options)
        return
    # Not DETACHED_PROCESS: with it CREATE_NO_WINDOW is ignored and every console child opens a window. The breakaway
    # lets the child outlive the session's job object; a job that forbids it makes Popen raise: retry without.
    flags = CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP
    try:
        subprocess.Popen(argv, creationflags=flags | CREATE_BREAKAWAY_FROM_JOB, **options)
    except OSError:
        subprocess.Popen(argv, creationflags=flags, **options)


def hook_end(payload):
    """SessionEnd: start the writing of the ending session's spend file, detached, and return at once."""
    transcript = payload.get("transcript_path")
    if isinstance(transcript, str) and transcript and Path(transcript).is_file():
        spawn([sys.executable, "-X", "utf8", str(Path(__file__).resolve()), "write-session", "--path", transcript,
               "--archive"])


def hook_main():
    """Run the hook from the JSON on stdin; never fails and prints nothing."""
    try:
        payload = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
        if isinstance(payload, dict):
            hook_end(payload)
    except Exception:  # a hook must never block a session
        pass
    return 0


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):  # transcripts hold any language; a Windows console code page cannot
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(prog="spend-kit")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("scan", "critical", "findings"):
        command = sub.add_parser(name)
        command.add_argument("--days", type=float, default=1)
        if name == "scan":
            command.add_argument("--force", action="store_true")
        if name in ("scan", "findings"):
            command.add_argument("--transcript")
    sub.add_parser("calibrate")
    sub.add_parser("hook-end")
    for name in ("session", "write-session"):
        one = sub.add_parser(name)
        which = one.add_mutually_exclusive_group()
        which.add_argument("--id")
        which.add_argument("--path")
        if name == "session":
            one.add_argument("--no-subagents", action="store_true")
        else:
            one.add_argument("--archive", action="store_true")
    shown = sub.add_parser("stats")
    shown.add_argument("--detail", choices=("projects", "tasks", "agents", "skills"))
    shown.add_argument("--week", type=int, default=0)
    shown.add_argument("--json", action="store_true")
    shown.add_argument("--project")
    shown.add_argument("--days", type=float)
    shown.add_argument("--compare", action="store_true")
    sub.add_parser("experiments").add_argument("--json", action="store_true")
    experiment = sub.add_parser("experiment").add_subparsers(dest="action", required=True)
    following = experiment.add_parser("next")
    following.add_argument("--type", required=True)
    following.add_argument("--task", default="")
    for name in ("stop", "decide"):
        closing = experiment.add_parser(name)
        closing.add_argument("--type", required=True)
        closing.add_argument("--variant", required=True)
        closing.add_argument("--reason", required=True)
    size = sub.add_parser("limit").add_mutually_exclusive_group()
    size.add_argument("--day", type=datetime.date.fromisoformat)
    size.add_argument("--since", type=datetime.datetime.fromisoformat)
    units = sub.add_parser("units")
    units.add_argument("--path", required=True)
    units.add_argument("--from", dest="start", type=int, required=True)
    units.add_argument("--to", dest="end", type=int, required=True)
    args = parser.parse_args(argv)
    if args.command == "hook-end":
        return hook_main()
    if args.command == "calibrate":
        return calibrate()
    if args.command == "experiment":
        return experiment_command(args)
    if args.command == "experiments":
        return experiments_status(as_json=args.json)
    if args.command == "session":
        return session(args.id, args.path, not args.no_subagents)
    if args.command == "write-session":
        return write_session(args.id, args.path, archive=args.archive)
    if args.command == "stats":
        if args.week > 0:
            parser.error("--week is 0 (this week) or negative: -1 is the last archived week")
        if args.json and args.detail:
            parser.error("--json has no --detail: it always has every group in full")
        if (args.project or args.compare) and args.days is None:
            parser.error("--project and --compare need --days N")
        if args.days is not None and (args.days <= 0 or args.week or args.detail):
            parser.error("--days is above 0 and has no --week or --detail")
        return stats(args.detail, args.week, as_json=args.json, project=args.project, days=args.days,
                     compare=args.compare)
    if args.command == "critical":
        return critical(days=args.days)
    if args.command == "findings":
        return findings(days=args.days, transcript=args.transcript)
    if args.command == "limit":
        print(round(Limits().of_day(args.day.isoformat()) if args.day
                    else Limits().between(args.since.astimezone(), now_utc()) if args.since else weekly_limit()[0]))
        return 0
    if args.command == "units":
        print(f"{range_units(args.path, args.start, args.end):.3f}")
        return 0
    return scan(days=args.days, force=args.force, transcript=args.transcript)["code"]


if __name__ == "__main__":
    sys.exit(main())

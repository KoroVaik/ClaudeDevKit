# Map

Top level only. Most of the repo is Markdown prompts (skills and agents); the code that runs as a program
is listed below.

## Code folders

What each script does in detail is in the docstring at its top.

- `plugins/dev-kit/skills`, `plugins/dev-kit/agents` - the process as Markdown: skills and generic agents (one file per agent type).
- `plugins/dev-kit/scripts` - Python of the process: the docs check (`check_docs.py`), the tests check (`check_tests.py`), a project's app runs (`run_app.py`), the session registry, mailbox, handoffs and watch events of the project lead (`sessions.py` and its readers), migrations, hard bans, the docs session (`docs_weekly.py`), session titles (`title_count.py`) and what a talk waits for (`talk_state.py`), the marks that take old chats off the desktop app's list (`old_chats.py`, run by `title_count.py sweep`), the switch of every automatic start (`autostart.py`, its list `plugins/dev-kit/autostart.json`), the install check.
- `plugins/dev-kit/scripts/records` - Python and SQL of the store of records ([Store of records](record-store.md)); `record_events.py` of spend-kit and rules-kit and `records-lib.ps1` of pc-kit append live records to it, `records_client.py` of spend-kit reads it.
- `plugins/dev-kit/bin` - the commands on the Bash tool PATH while dev-kit is enabled: `dev-kit-check-docs`, `dev-kit-check-tests`, `dev-kit-app`, `dev-kit-sessions`, `dev-kit-migrations`, `dev-kit-docs`, `dev-kit-bans`, `dev-kit-records`, `dev-kit-install-check` (what the plugin needs on this PC), `dev-kit-push-approve` (the owner's yes to a push that deploys), `dev-kit-self-push` (a talk session's own reminder push), `dev-kit-worktree` (removes a closed task's worktree and old empty worktree folders), `dev-kit-autostart` ([stop everything automatic](../features/stop-everything-automatic.md)).
- `plugins/dev-kit/slots.md`, `plugins/dev-kit/migrations.md` - the process steps (slots) and the changes every project must make after an update. Plugins find each other by slot (the columns Command and Data of `slots.md`, read by each plugin's `slot_plugin.py`), never by name; a link goes only from an add-on to the base it depends on (`tools/tests/test_no_addon.py` runs dev-kit's hooks and commands with each add-on's folder missing). Left on purpose: `OLD_ENV` in `slot_plugin.py`, the watcher parameters `-SpendKitDir` and `-RulesKitDir`, and `tools/lint.py` loading rules-kit's `subscriptions.py`.
- `plugins/agent-kit` - common agent rules for every project, self-contained: `rules.md` (the rules), `values.json` (default caps, labels, templates), `plugins/agent-kit/scripts` (the merged settings and values), `plugins/agent-kit/docs` (docs read on demand); settings: its `README.md`.
- `plugins/rules-kit/scripts` - Python of the retro: `retro.py` (the scan, what is due, the commands) with its stages `retro_*.py`, `subscriptions.py` (which rule set owns a file), `parts.py`, `packets.py` and `talk.py` (what the readers get), `fixes.py` (the fix loop), `claude_ask.py` (one headless haiku call), `claude_news.py` (the daily check of the Claude news sources), `claude_benefits.py` (pushes about temporary Claude benefits) ([Fix agent problems in the retro](../features/fix-agent-problems-in-the-retro.md)).
- `plugins/rules-kit/skills`, `plugins/rules-kit/agents` - the `retro` and `edit-rules` skills and the retro's reader, reviewer, approver and replayer agents.
- `plugins/rules-kit/bin` - the command `rules-kit`.
- `plugins/*/rules-subscription.md` - the subscription of each plugin as a rule set; `plugins/rules-kit/templates/global-rules-subscription.md` is the template of the owner's global set, which the retro writes into the user's .claude folder on its first run.
- `plugins/spend-kit/scripts` - Python of Claude spend: `spend.py` (token units, the weekly limit, `stats`), `statusline.py`, `limit_notices.py`, `api_client.py` (the Claude API client with its log; prices in `plugins/spend-kit/api-prices.json`), `signals.py` (waste signals), `experiments.py` (model experiments).
- `plugins/spend-kit/skills`, `plugins/spend-kit/agents` - the `spend` skill, the `run-reader` and `console-reader` agents.
- `plugins/spend-kit/bin` - the commands `spend-kit`, `spend-kit-statusline`, `spend-kit-api`.
- `plugins/web-kit` - browser checks and screen design: skills, agents, `browser-checks.md`, `.mcp.json` (the headless browser server); `scripts` behind `web-kit-mockups`, `web-kit-shot` and `web-kit-pair` in `bin`; `gallery` (looks the owner approved or rejected) and `catalogue` (free components), both as mockup JSON pieces.
- `plugins/design-kit` - the designer for any session: the `design-page` skill, the agents `page-drawer` and `page-judge`; it uses the shot script, `gallery` and `catalogue` of `plugins/web-kit`. Its page folders and `lessons.md` are in design-kit under the user's .claude folder.
- `plugins/unity-kit` - Unity: skills and agent; `scripts` behind `unity-kit-user-check`, `unity-kit-gif` and `unity-kit-wait` (the operator's wait for a long command) in `bin`.
- `plugins/pc-kit/scripts`, `plugins/pc-kit/rules` - PowerShell and Python that start, stop, watch and restart the leads, the status page, the session list, `pc_memory.py` behind `pc-memory` in `bin` (who gets the PC's memory); the PC Service rules.
- `plugins/*/hooks` - the hooks, each described in [hooks](hooks.md).
- `.claude-plugin`, `plugins/*/.claude-plugin` - the marketplace and plugin manifests.
- `plugins/*/releases.json` - the critical or routine mark (and the optional `clean` flag) of each release of that plugin, read by the watcher (the rule: `.claude/dev-kit.md`).
- `docs/claude-news` - text copies of the official Claude news pages ([Claude updates news](../features/claude-updates-news.md)).
- `tools/lint.py` - checks this repo: plugin manifests, skill and agent front matter, slot tables, hook config, rule subscriptions, project profiles, the list of automatic starts against the code ([repo checks](repo-checks.md)).
- `tools/tests` - the tests of the scripts and hooks.
- `.githooks/pre-commit`, `.github/workflows/ci.yml` - the checks before a commit and in CI.

## Processes

- The watcher (`plugins/pc-kit/scripts/watch-servers.ps1`, started at logon and kept alive by the scheduled task
  "pc-kit watcher guard", `ensure-watcher.ps1`) checks the leads every minute,
  runs `dev-kit-sessions check` for each lead and wakes the leads and PC Service by a cross-session message (a one-shot
  `claude -p`) only on an event, after the messages repairs the session titles in the Claude app (dev-kit's `title_count.py sweep`) and imports new records into the store of records; it also moves a lead that saved a handoff by a custom compact (a resume with the clear command, or a fresh session as the fallback).
- The Remote Control server "PC Service", with cwd = the home folder, serves the phone; it passes the owner's requests to
  a lead, and on his ask a message to any live session, by `plugins/pc-kit/scripts/send-to-lead.ps1`, the same one-shot
  sender as the watcher's (`send-lib.ps1`).
- The session watcher (`dev-kit-sessions watch`) runs in the background only of a project lead on dev-kit before 0.1.78.
- The spend file of an ended session is written by spend-kit's SessionEnd hook; the retro takes its token findings by running `spend-kit findings`.
- The retro scan runs from rules-kit's SessionEnd hook (one transcript) and SessionStart hook (the full pass once a day, then the daily read by headless haiku calls); no hook starts a retro session: a project's Lead starts «Retro: <project>» with `rules-kit start` when `rules-kit due` says a retro is due. A dev-kit SessionStart hook starts, once in two weeks, a «Docs: <project>» docs session, after reading the retro's run file in the rules-kit data folder.
- The search for useful practice ([feature](../features/find-useful-practice.md); `plugins/rules-kit/scripts/practice.py`): the schedule line of each project that turned it on runs `due` hourly, which starts the detached `work` (one at a time on the PC) and prints a find for the Lead.
- `dev-kit-app start` queues a project's app start between worktrees with a lock.

## Data stores

- The store of records (`records` under the user's .claude folder): `records.sqlite`, `live.jsonl`, weekly copies ([Store of records](record-store.md)).
- `.claude/dev-kit.md` in every project - its profile ([project profile](project-profile.md)).
- The pc-kit state folder (pc-kit under the user's .claude folder): logs (`servers.log`), `heartbeat` (written every round: the Watcher lives), `lead-versions.json` (with the day a lead first fell behind), the hold file, `status.html`, the wake files (`wake-pending.json`: messages not delivered yet; `wake-state.json`: size pushes and last send per target; `size-state.json`: transcript offsets for the size log), `limit-notices.json` (the limit notices already sent).
- `memory` in the pc-kit state folder: the queue for the PC's memory and the programs agents started, written only by `pc_memory.py` ([feature](../features/share-pc-memory-between-projects.md)).
- `autostart-stop.json` in the dev-kit folder of the user's .claude folder: the full stop that stands now (since, until, kept sessions), read by every automatic starter; beside it `autostart-held.jsonl`, the messages held back during it. Its field `mode` holds a saving mode for the weekly limit instead ([feature](../features/save-the-weekly-limit.md)); `saving-modes.json`, `saving-helpers.json`, `autostart-closed.json`, `autostart-finish.json` and `saving-modes.log` beside it are the state and log of the modes.
- `practice` in the rules-kit data folder: `practice.db` (titles, what each project judged, how sources answer), `finds-<project>.json` (the checked finds with the owner's answers) and a log for each project.
- `push-queue` in the same folder: dated phone pushes (one JSON file each) that rules-kit writes and the Watcher sends.
- The dev-kit state folder of a project: the session registry, locks, `restart.json`, the delivered marks of `check` (`delivered.json`, `check-closed.json`, beside `limits.json` and `stale.json`), and the docs session's `docs.json` (the stamps, the commits the runs started from and each doc's last check date) with its `docs-items` folder.
- The rules-kit data folder (`rules-kit` under the user's .claude folder; the retro's files it took over from the old retro folder of dev-kit are copied once on the first run): the retro's global `state.json`, `notes.md` and scan logs, one folder per rule set (in `sets`: `new`, `seen`, `items`), one state folder per project (`state.json`, the levels of the owner's messages in `levels.jsonl`), the part packets of `rules-kit parts` and `rules-kit replay` (`packets`), the message batches of `rules-kit messages` (`messages`), the done list `done.jsonl` that `rules-kit list` shows, revert requests (`requests`), and `runs/<project folder>.json`, the retro's run file that the dev-kit docs hook reads (never imported).
- The API spend log (`api-calls.jsonl` in the spend-kit folder of the user's .claude folder, beside `credits.md`, both copied once from the old dev-kit folder; other projects' programs still append to the old path, so the client reads both; its client `spend-kit-api` is in spend-kit; `spend-kit-api balance` estimates the credit left from the last `credits.md` line minus the logged spend since): one line per paid Claude API call from every project ([log and reconcile API spend](../features/log-and-reconcile-api-spend.md); the line format: [API spend](api-spend.md)).
- The spend-kit data folder (`spend-kit` under the user's .claude folder; files it took over from the dev-kit folder are copied once on first use): `usage-log.jsonl`, one line per change of the weekly subscription per cent, written by `spend-kit-statusline`; `state.json`, the transcript offsets, per-day units, the weekly limit fits that `spend-kit` makes from the log (the usual size and one per usage offer), and the critical problems shown; `sessions/<session id>.json`, one spend file per ended session (read by other plugins, never imported). The watcher's limit notices read the log (`limit_notices.py`).

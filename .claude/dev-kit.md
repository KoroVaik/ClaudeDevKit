# dev-kit profile

## project-lead

| Setting | Value |
|---|---|
| migrations applied | 6 |
| hard bans | present 2026-11-21 |
| main deploys | no |
| docs migration | offered 2026-11-19: yes |

## All agents

- Orientation: `docs/README.md` (index of the docs), `docs/tech/map.md` (code folders), `README.md` (install and develop commands).
- The plugins under `plugins/` are the product: their skills, agents, `slots.md` and `rules/` are edited through `rules-kit:edit-rules`.
- Never kill the running PC Service server or project leads by hand; stop or restart them only with the pc-kit scripts (`plugins/pc-kit/rules/hub.md`, section "Servers").
- Checks: the commands in `README.md`, section "Develop".
- A commit that bumps a plugin's version (`dev-kit`, `pc-kit`, `web-kit`, `design-kit`, `unity-kit`, `rules-kit`, `spend-kit`) adds its
  release mark to that plugin's own `plugins/<plugin>/releases.json` (create it when missing):
  `"<version>": {"kind": "critical" | "routine", "date": "<YYYY-MM-DD>", "reason": "<one line>"}`, optionally with `"clean": true` (below). Critical only
  when agents cannot cope without it: messages lost, sessions stuck or looping, a Lead or Manager cannot do its job,
  harm to data; everything else is routine (a missing mark counts as routine). The watcher restarts the
  leads for a routine release on a later day at a quiet moment, for a critical one the same day
  (`plugins/dev-kit/skills/project-lead/restarts.md`, "Restart for a plugin update"). A number another branch took first is renumbered at merge by `tools/release-number.py`. One bump, so one mark, for
  the whole merged result. Why: owner, 2026-11-23 (`docs/features/start-leads-at-logon-and-heal-them.md`): a restart per bump cut into
  talks with the owner several times an hour.
  The mark also gets `"clean": true` when the release renames or changes something a running Lead holds in its
  context: a session name prefix, a role or term name, a command or script name, a message or event-line format,
  a fixed line the Lead writes. Everything else (fixes, new rules that rename nothing) gets no `clean` field. A
  clean release restarts the Lead with a clean context (a handoff and `/clear`) instead of resuming its
  conversation; the timing still follows the kind. Why: owner, 2026-11-26 (`docs/features/lead-keeps-running.md`): after
  dev-kit 0.1.135 renamed the session prefixes, a resumed Lead in Zhratva still started sessions with the old ones.
- A change that moves, renames or deletes a file a running session may still use (a hook script named in a plugin's
  `hooks/hooks.json`, a `bin` command, a plugin folder) keeps the old path working with a stub (exits 0 or forwards to
  the new file) until every session restarted (`plugins/dev-kit/claude-facts.md`, "A running session keeps its plugins'
  hook paths; a missing hook file blocks tool calls"); the stub goes in a later release, only once `claude agents --json` lists no session started before
  the release that added the stub (a `clean` mark does not help: `/clear` is not shown to reload hook paths). The reviewer checks every path
  in the old `hooks/hooks.json` and `bin` against the branch tree and reports a missing one as critical; the Lead checks
  it again before the merge (`plugins/dev-kit/skills/project-lead/merge-checks.md`, "Deleted or renamed files"). Why: the merge that moved `plugins/pult` to `plugins/pc-kit` blocked every Bash, PowerShell and Write
  call in every session.

## useful-practice

| Setting | Value |
|---|---|
| every days | 7 |
| topics | agents, algorithms |
| question search | off |

A personal set of Claude Code plugins for one developer with several projects on one Windows PC. It gives agents a process (plan, code, review, test,
docs), many background sessions run by a "Lead" session, helper agents on cheaper models, sessions that message each other, a phone as the owner's main
screen, a watcher that wakes sessions on events, hooks that enforce rules, a "retro" that finds rule problems in past transcripts and tests fixes by replay,
a store of records of spend.

GOAL NOW: the same quality of work for less of the weekly subscription limit. Pains: agents ignore or misread long rule texts; the cost of upkeep and of
sessions with long contexts; proving that a rule change helped; choosing the model and effort per step; autonomous work with fewer questions; short messages
the owner can read; UI design by agents.

A gain: less of the weekly limit for the same work, fewer agent mistakes or fewer questions to the owner, shown by a measurement; or a ready tool for one of the pains.

Has already: subagents on cheap models, handoffs between sessions, custom compaction, worktrees, reviewers, session dashboards, transcript analysis, spend
tracking, a daily watch of the official Claude news.

## schedule

- L: ClaudeDevKit | every 60 min | run python C:/Users/korov/MyRepositories/ClaudeDevKit/plugins/rules-kit/scripts/practice.py due | Корисна знахідка, скіл rules-kit:useful-practice, "The Lead's part":

## long commands

| Pattern | Why |
|---|---|
| `python[^\n;&]*run-tests\.py` | the full run takes minutes; one quick test file runs alone: `python -m unittest discover -s tools/tests -p <file>` |
| `python[^\n;&]*unittest discover(?![^\n;&]*-p\s+\S*(test_[a-z]|\$))` | with no single file named it runs every test one by one, over 20 minutes |
| `python[^\n;&]*test_watch_servers` | the watcher tests start real PowerShell processes and take minutes |

## documentation

| Setting | Value |
|---|---|
| code-root | plugins 3 |
| code-root | tools 1 |
| scan | .claude: .md |
| scan | plugins/agent-kit/docs: .md |
| scan | plugins/dev-kit/messages.md |
| scan | plugins/dev-kit/claude-facts.md |
| skip-dirs | claude-news |
| skills-lock | none |

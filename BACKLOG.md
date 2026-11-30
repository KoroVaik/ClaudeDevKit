# Backlog

Ideas for the plugins (`dev-kit`, `web-kit`, `unity-kit`, `pult`) that the owner has not agreed yet. Agents in
other projects add their wanted plugin changes here instead of editing the plugins; the plugin's own
agent decides and builds them after the owner's yes. A project's own web-kit or unity-kit change needs no entry:
that project's session lands it (`dev-kit:manager`, "Exception: a project's own kit plugin"). An idea leaves the backlog when the owner agrees
it and it is built, or when the owner drops it.

Entry format: see the Backlog kind in [the documentation standard](plugins/dev-kit/skills/documentation/SKILL.md).
A reviewed entry gets a `Verdict:` line (the project lead's recommendation) and waits for the owner's yes or no.

## Pult: own remote client for agents

What: a status page that refreshes itself (the built `plugins/pult/scripts/status-page.py` page is a snapshot), built by a script from a status file per project that also keeps a history of finished tasks; then maybe an own Claude client app with grouping by project, what waits on me and health.
Why: the phone app's session list lacks grouping by project and what waits on the owner (`plugins/dev-kit/claude-facts.md`, "The phone app's session list does not group by project or show what waits on the owner"); the attached snapshot goes stale.
Cheapest test: serve the page from the PC (or publish it) and open it from the phone once; the own client waits on that answer.
Verdict (2026-11-20): keep as an idea; owner: yes. Both the live page and its task history wait on one open point: where a live page lives and how the phone opens it; the own client app is parked behind it.

## A manager (C) with its own sub-sessions

What: a task session gets more freedom inside its feature and starts its own sub-sessions (a sub-C under a C for a huge dependent part), taking over part of the lead's duties. Not supported today: dependent parts stay in one C with parallel subagents, an independent part goes to P as a new task.
Why: owner, 2026-11-15 (lead authority discussion): managers should take over part of the lead's duties with sub-managers; left unsupported for now, to revisit if a subagent's context proves too small.
Cheapest test: give a C a dependent part too big for one subagent's context and see whether the talk between C and sub-C stays away from P.
Verdict (2026-11-20): keep as an idea: `manager/SKILL.md` still bans a C's own sessions and no case since 2026-11-15 showed a subagent's context too small. Owner: yes.

## Retro: decision items reused across projects

What: every retro decision (a "no, the rule is not to blame" too) becomes a local file with a short cause key; another project's retro reads only the list of keys and opens the matching decisions; one that worked in two projects becomes a dev-kit rule and its file is deleted. Needs a way to keep the number of decision files manageable over time.
Why: owner, 2026-11-21: reuse of experience between projects; today each project's retro starts from its own items only.
Cheapest test: replay one real case, e.g. a decision of the Zhratva retro, and see whether the ClaudeDevKit retro would have found it by its cause key.
Verdict (2026-11-22): keep as an idea; moved from the finished retro plan, the owner has not agreed it; no case yet shows it missing. Owner: yes (2026-11-23).

## Long commands: suggest new rows from slow runs

What: record commands that took over 60 seconds in a foreground call, to suggest new `## long commands` rows of a project's profile.
Why: weekly docs review, ClaudeDevKit, 2026-11-29: the idea sat in the Open list of `docs/features/run-long-commands-in-the-background.md` with no owner's yes; ideas live here.
Cheapest test: run one 70-second foreground command and see it listed as a candidate row.

## Lead: task importance when the weekly limit is low

What: when less than 10% of the weekly limit is left, the Lead marks each proposal to start a task (and each running Manager in its status) with its importance in plain words, for example «можна і потім», so the owner can decide what to pause or put off.
Why: owner, 2026-11-29, L: ClaudeDevKit: «додай у беклог ідею щоб ти вказував важливість задачі (типу можна і потім) якщо ліміти тижневі нижче 10% лишилось»; he paused a cleanup task by hand at the limit edge.
Note: today `dev-kit:project-lead` ("Wake-up", `ЛІМІТ`) says importance is no reason to stop a Manager; this entry would add a label, not change who decides.
Cheapest test: at the next weekly 90% notice, check that the Lead's next proposal and status carry the label.

## MOVE idle never moves L: Zhratva (handoff save --go leaves no pending handoff)

What: the Pult watcher sends L: Zhratva (job 9d8a1c43, session cede7ca0-542c-402b-b813-75ae869b25a5) a MOVE idle ask every ~2 h (2026-11-30 05:35, 07:34, 09:34). Each time the Lead ran continue-work-in-another-context save and `dev-kit-sessions handoff save --file <file> --go` (prints «handoff saved: <file>»), yet servers.log shows no MOVE and no HANDOFF-CLEAR line for L: Zhratva after 03:44, while L: Prishch and L: ClaudeDevKit do get HANDOFF-CLEAR. Right after `handoff save --go`, `dev-kit-sessions handoff status` already prints `none`.
Why: each ask is a paid Lead turn and the cache still expires, so the move feature does nothing for this Lead.
Suspected (unchecked): the handoff record is keyed by an id the watcher does not match for this Lead (the Lead was itself started by an earlier handoff resume / its session id differs from the one the watcher tracks), or `status` reads a different record than `save` writes.
Cheapest test: in L: Zhratva run `dev-kit-sessions handoff save --file x.md --go` then `dev-kit-sessions handoff status`; compare with the file the watcher reads for 9d8a1c43.

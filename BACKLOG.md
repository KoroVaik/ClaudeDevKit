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
Verdict: do not build now - the hook has no timing, so it needs a new hook, a store and a reader for one known case (Lead, 2026-12-02; asked the owner).

## Lead: task importance when the weekly limit is low

What: when less than 10% of the weekly limit is left, the Lead marks each proposal to start a task (and each running Manager in its status) with its importance in plain words, for example «можна і потім», so the owner can decide what to pause or put off.
Why: owner, 2026-11-29, L: ClaudeDevKit: «додай у беклог ідею щоб ти вказував важливість задачі (типу можна і потім) якщо ліміти тижневі нижче 10% лишилось»; he paused a cleanup task by hand at the limit edge.
Note: today `dev-kit:project-lead` ("Wake-up", `ЛІМІТ`) says importance is no reason to stop a Manager; this entry would add a label, not change who decides.
Cheapest test: at the next weekly 90% notice, check that the Lead's next proposal and status carry the label.
Verdict: do, as a label only - from the weekly 90% notice until the reset notice, on start proposals and on `працює` / «ще працюють» lines; it stops no Manager (Lead, 2026-12-02; asked the owner).

## False `gone` for a moved Manager after the session list switches ids

What: 2026-11-30 21:34 the watchdog sent L: ClaudeDevKit `gone: M: Чистка завершених планів | 54cde1f3-... | not in the session list`, yet the session was alive and idle (job 92c722d7). After its earlier move the registry held the rekeyed id 54cde1f3 (its live transcript), but `claude agents --json` now lists the job with sessionId 92c722d7 (the job's first id). The Lead re-registered it by hand under 92c722d7 with `--predecessor`. Then `claude agents --json` flipped back to 54cde1f3 and later again to 92c722d7, each flip giving one more false `gone` (2026-11-30 21:37, 2026-12-01 04:38); the watchdog also ran HEAL-TASK on it. The Lead stopped that Manager to end the loop; a fresh one resumes it from its task file after the limit reset.
Why: a Lead that trusts `gone` ends a live Manager and its work stops (or the owner gets a false crash line).
Suspected (unchecked): `dev-kit-sessions check` matches the registry id against the session list's sessionId only; after a move (or the 0.1.156 move fix) the two differ. Match by job id or by worktree as well.
Cheapest test: move a throwaway Manager once, then compare `dev-kit-sessions list` with `claude agents --json` and run `dev-kit-sessions check`.
Verdict: do - a Manager (plans/false-gone.md on c/false-gone) after c/finished-plans is merged (Lead, 2026-12-02).

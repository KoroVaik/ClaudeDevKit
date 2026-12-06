# Backlog

Ideas for the plugins (`dev-kit`, `web-kit`, `unity-kit`, `pc-kit`) that the owner has not agreed yet. Agents in
other projects add their wanted plugin changes here instead of editing the plugins; the plugin's own
agent decides and builds them after the owner's yes. A project's own web-kit or unity-kit change needs no entry:
that project's session lands it (`dev-kit:manager`, "Exception: a project's own kit plugin"). An idea leaves the backlog when the owner agrees
it and it is built, or when the owner drops it.

Entry format: see the Backlog kind in [the documentation standard](plugins/dev-kit/skills/documentation/SKILL.md).
A reviewed entry gets a `Verdict:` line (the project lead's recommendation) and waits for the owner's yes or no.

## PC Service: own remote client for agents

What: a status page that refreshes itself (the built `plugins/pc-kit/scripts/status-page.py` page is a snapshot), built by a script from a status file per project that also keeps a history of finished tasks; then maybe an own Claude client app with grouping by project, what waits on me and health.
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

## Push to main after the owner's yes: approval hook, the Lead pushes itself

What: (1) a PreToolUse hook on Bash and PowerShell that stops any `git push` that would update main (explicit `main` target, refspec ending in `main` incl. `HEAD:main`, bare `git push` while on main, any remote, `--all`, `--mirror`, `--force`, `git -C <path> push`) unless: the session works in the main checkout (`git rev-parse --git-dir` equals `--git-common-dir`), a one-time approval file exists (gitignored, outside data folders; the Lead writes it right after the owner's «так»; holds time, the owner's words and the commit to push), the file is at most 10 minutes old and its commit equals local main. The hook deletes the file when it lets the push through (one «так», one push); on a stop it says why in one line. Known limit accepted by the owner: it stops mistakes, not a session that deliberately writes the file. (2) `dev-kit:project-lead`: before a deploy the Lead asks one plain question naming what goes to prod (e.g. «Викладаємо на прод обід на одного? (пуш у main)») and after the owner's «так» pushes itself; it never hands the owner a file to run for a push. (3) project-lead «Hard bans» (`SKILL.md` around lines 849 and 878) still expects push deny lines where main deploys; it should name this check instead. Scope: projects whose dev-kit profile says main deploys.
Why: owner, Zhratva «Discuss: push-approval», 2026-12-06 (Zhratva `plans/push-approval.md`, «Owner's approval»): the Lead gave him a `.cmd` file to push, assuming a push ban he had lifted on 2026-11-22; «Херня правило. Ти просто маєш вимагати від мене чіткого апрува».
Cheapest test: in a scratch repo, a push to main without the file is stopped, with a fresh file it passes once, from a worktree it is stopped.

## Lead reply-form hook message should ban the waiting line after a Stop-hook block

What: add to the NUDGE message of the Lead reply-form Stop hook (`plugins/dev-kit/hooks/lead-reply-form.py`; word-caps.py no longer blocks, checked by «M: Docs 2026-12-06») an explicit ban on a waiting or status line («чекаю...», any line about waiting), so after a block the session ends the step with no text.
Why: retro of project Job, 2026-12-06: after the hook blocked a reply, the agent's next output was sometimes a waiting line instead of ending the step silently. Source: Retro: Job, 2026-12-06.
Cheapest test: trigger a block on an over-long reply in a scratch session and check that the next output is empty, not a waiting line.

## Tests with fixed dates that expire

What: sweep `tools/tests` for fixed November dates and make them relative to today, as done for test_retro and test_spend on 2026-12-04.
Why: two tests failed when a fixed date passed `fixes.EXPIRE_DAYS` and `DAILY_KEPT`; a path with a 30- or 60-day window could expire the same way later.
Cheapest test: grep `tools/tests` for `2026-11-` dates next to an age window and run that test module.

## new-feature still asks up to 3 numbered questions at once

What: align `plugins/dev-kit/skills/new-feature/SKILL.md` (around line 25, «Ask at most 3 numbered questions») with the one-question-per-message rule of `dev-kit:discovery-round` and the owner's global «One question per message» (batches only for linked questions).
Why: left open by the finished plan owner-questions (2026-12-03, its «Result»: «`new-feature` keeps its 3 numbered questions (outside the entries)»); found again by the docs fixes of 2026-12-06 when the plan was retired.
Cheapest test: read the new-feature step against the global rule; one real feature start asks one question, or a linked batch.

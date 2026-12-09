# Ideas

Raw ideas for the plugins (`dev-kit`, `web-kit`, `unity-kit`, `pc-kit`) that the owner has not agreed yet, and plugin
change requests from agents in other projects: they add their wanted plugin changes here instead of editing the
plugins; the plugin's own agent decides and builds them after the owner's yes. A project's own web-kit or unity-kit
change needs no entry: that project's session lands it (`dev-kit:manager`, "Exception: a project's own kit plugin").
An idea leaves this file when the owner agrees it (it becomes a task in [BACKLOG.md](BACKLOG.md), a feature rule or a
plan) or drops it.

Entry format: see the Idea kind in [the documentation standard](plugins/dev-kit/skills/documentation/SKILL.md).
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

## Sessions handle misheard words in the owner's voice messages

What: a session that gets a voice-dictated owner message reads a word that makes no sense as a likely misheard one (e.g. «Хайко» for Haiku) and goes by the sense, asking only when two readings change the outcome.
Why: owner, 2026-12-07 («Discuss: Ретро розбирає розмови з тобою»): «часто голосові неправильно розпізнаються, це також потрібно хендлить, але це не так важливо».
Cheapest test: one past owner voice message with a misheard word, given to a session; it acts on the meant word.
Verdict (2026-12-09): build - one small line, the owner named the problem. Waiting for the owner's yes.

## Retro reviews every kind of talk, not only talks with the owner

What: after the whole-conversation review of the owner's talks (plans/retro-talk.md), the same scoring and improvement search for the talk between sessions, between a session and its helpers, and for how a Lead starts other sessions (where a new session was not needed, and so on); the owner's own talks stay first.
Why: owner, 2026-12-07 («Discuss: Ретро розбирає розмови з тобою»): «треба буде оформити розгляд проблем при спілкуванні між сесіями, при спілкуванні сесій з помічниками, тобто для всіх видів спілкування. Звісно, що найпріоритетніше це те, як сесії спілкуються зі мною. І також треба, як сесія лід ... створює інші сесії, де це надлишкове ... Поки що це додаємо в беклог». Today the sends batch of `rules-kit messages` already marks needless messages between sessions one by one.
Cheapest test: one past Lead day scored by the agreed criteria; a redundant session start is found.
Verdict (2026-12-09): keep as an idea - the owner said «Поки що це додаємо в беклог». Owner: yes (2026-12-09, via the Lead).

## Lead honours project push kinds and status sections from the profile

- What: `dev-kit:project-lead` lets a project's `.claude/dev-kit.md` `## project-lead` section add its own push kinds (an exception to "only critical items push") and its own status sections built from a project command, and reads that section on every status and every mailbox letter.
- Why: Job, 2026-12-08 («Discuss: Розклад пише Lead», plans/scheduled-to-lead.md): scheduled job runs send «L: Job» a letter «ВАКАНСІЇ ...» per worthy job; the owner wants a push per job and a status section «Гідні вакансії» from `scripts/reviews.py worthy`. Project-lead SKILL.md "Phone push" says nothing else pushes, so the project rule may be ignored.
- Cheapest test: send L: Job a mailbox letter «ВАКАНСІЇ test 2026-12-08» with one job line; the Lead pushes once and its next status shows «Гідні вакансії».
Verdict (2026-12-09): build - Job already plans on it; without it the project rule is ignored. Waiting for the owner's yes.

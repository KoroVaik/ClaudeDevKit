# Backlog

Ideas for the plugins (`dev-kit`, `web-kit`, `unity-kit`, `pult`) that the owner has not agreed yet. Agents in
other projects add their wanted plugin changes here instead of editing the plugins; the plugin's own
agent decides and builds them after the owner's yes. A project's own web-kit or unity-kit change needs no entry:
that project's session lands it (`dev-kit:manager`, "Exception: a project's own kit plugin"). An idea leaves the backlog when the owner agrees
it and it is built, or when the owner drops it.

Entry format: see the Backlog kind in [the documentation standard](plugins/dev-kit/skills/documentation/SKILL.md).
A reviewed entry gets a `Verdict:` line (the project lead's recommendation) and waits for the owner's yes or no.

## Names that say what each part is: the watcher is not Pult

What: give the watcher script (`plugins/pult/scripts/watch-servers.ps1`, called «Pult watcher» / «Pult server watcher» in code, logs, docs and event lines) and the other parts of the `pult` plugin names that say what they are, so «Pult» means only the phone entry point (the hub session); consider moving the watcher out of the `pult` plugin. Covers the script and log names, the `[EVT-<id>] Pult server watcher: ...` line, README, `hub.md`, the Lead skill, `claude-facts.md` and the feature docs.
Why: owner, 2026-12-04, «Discuss: Скринька для повідомлень між сесіями», after a session called the watcher «Pult»: «Мені не подобається, що пульт в черговий раз фігурує як якийсь суперменеджер, а не точка доступу для телефону», «чому ти його називаєш пультом, якщо це наглядач або watchdog», «заведи backlog item на те, щоб зробити адекватний неймінг».
Cheapest test: list every owner-visible place that names the watcher «Pult» (`rg -n "Pult (server )?watcher"`) and draft the new names for the owner's yes before any rename.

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

## Messages between sessions through a mailbox, not straight into the chat

What: a session writes a non-urgent message into the receiver's mailbox file; the receiver reads its mailbox when it suits it (between its own steps, at the end of its planned work), in one go. Only an urgent message goes straight by SendMessage. The biggest gain is for Leads, whose chat fills up with messages from their sessions.
Why: owner, 2026-12-04, «Discuss: Що пропускає ретро»: «щоб сесії спілкувались не напряму а типу шляхом лісенерів і івентів ... це щоб зменшити кількість випадків коли посеред роботи сесія отримує сповіщення і вимушена відповісти замість того щоб доробити заплановане»; owner: «Дійсно перебиває». A week had about 330 sends between named sessions (`plans/retro-gaps.md`, "Talk notes"). Checked 2026-12-04 in a week of transcripts: a message lands mid-turn rarely (Leads: 13 of about 490) and the model mostly finishes its work first; nearly every message to a Lead starts a turn of its own (median about 4-5 a day, up to 57), so the gain is fewer turns and a cleaner chat, not fewer interruptions.
Cheapest test: count in a week of Lead transcripts how many incoming messages land mid-turn and how often the Lead drops its work to answer; then send one Lead a few non-urgent messages through a mailbox file read at its turn end and compare.
Verdict (2026-12-04): owner: yes to a talk; «Discuss: Скринька для повідомлень між сесіями», task file plans/mailbox.md.

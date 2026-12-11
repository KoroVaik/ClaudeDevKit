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

## Retro reviews every kind of talk, not only talks with the owner

What: after the whole-conversation review of the owner's talks (plans/retro-talk.md), the same scoring and improvement search for the talk between sessions, between a session and its helpers, and for how a Lead starts other sessions (where a new session was not needed, and so on); the owner's own talks stay first.
Why: owner, 2026-12-07 («Discuss: Ретро розбирає розмови з тобою»): «треба буде оформити розгляд проблем при спілкуванні між сесіями, при спілкуванні сесій з помічниками, тобто для всіх видів спілкування. Звісно, що найпріоритетніше це те, як сесії спілкуються зі мною. І також треба, як сесія лід ... створює інші сесії, де це надлишкове ... Поки що це додаємо в беклог». Today the sends batch of `rules-kit messages` already marks needless messages between sessions one by one.
Cheapest test: one past Lead day scored by the agreed criteria; a redundant session start is found.
Verdict (2026-12-09): keep as an idea - the owner said «Поки що це додаємо в беклог». Owner: yes (2026-12-09, via the Lead).

## The owner's own request is the yes; a mockup of it carries no «робимо?»

What: (1) In the owner's global rules (`C:/Users/korov/.claude/CLAUDE.md`), the "Exception: an explicit instruction..." bullet of "Check before you act or agree": a direct request to do a named thing («давай зробимо X», «додай X в беклог», «зроби X») is the yes itself; never ask it back. (2) In the web-kit `design-screen` SKILL.md, "Show to the owner" (near "A yes/no becomes "as now" against "changed""): a change the owner himself asked for is drawn and shown with no «робимо?» question; ask only about details the mockup leaves open (for example whether folded parts start open); the mockup exists so he sees the change, and his reaction to the picture is the answer.
Why: owner, 2026-12-10 («Discuss: Перегляд входу без пароля», Zhratva): «Ну я ж сам попросив це зробити, нащо ти мене перепитуєш, бісиш?» (the session asked «Робимо секції, що згортаються?» right after he asked for them; same pattern with «додай в беклог»). Refinement: «в макапах нормально перепитувати, якщо щось не ясно, якісь деталі, але не перепитувати один в один, чи я дійсно хочу зробити те, що я хочу побачити в макапі». Cause found by a reviewer: the CLAUDE.md "Exception" bullet covers only "how" instructions («зроби саме так»), not "what" requests; design-screen "Show to the owner" turns every visual yes/no into a drawn question.
Cheapest test: replay a design talk where the owner says «давай зробимо X»; the session draws X and shows it with no «робимо?».
Status: approved by the owner (idea, 2026-12-10); wording by L: ClaudeDevKit via `rules-kit:edit-rules`.

## Never promise a message «will arrive later» without checking the receiver runs

What: `plugins/dev-kit/messages.md`, the undelivered-message rule (about lines 48-54, «waits for it, resends, or asks the Lead»): a «later» with no time is an unchecked promise. Before telling anyone a message will arrive, check `claude agents --json`; a receiver not listed there is not running and never reconnects by itself (a ListAgents Remote Control row «offline ... queued until that machine reconnects» is stale), so the sender tells its Lead at once (the owner when it has no Lead) and promises nothing. Optional: a fact line in `plugins/dev-kit/claude-facts.md`, section Remote Control, that such a row can outlive its session (not yet verified: stop a test session with Remote Control and compare ListAgents with `claude agents --json`).
Why: owner, 2026-12-10/11 («Discuss: Перегляд входу без пароля», Zhratva): a ВКАЗІВКА to a Manager that was not running was reported as «дійде, щойно вона повернеться»; «ти надіявся, що воно якимось магічним чином сама запуститься»; «Коли ти кажеш "дійде пізніше" ... ти не перевірив факт того, що в принципі воно коли-небудь дійде». Cause found by a reviewer: `messages.md` offers "wait" as an equal option with no check that the receiver process exists; `claude-facts.md` has no entry for the Remote Control "queued until reconnects" answer.
Cheapest test: send to a stopped session; the sender checks the process list and tells the Lead instead of promising delivery.
Status: approved by the owner (idea, 2026-12-11).

## Retire a replaced or crashed Manager from the owner's list

What: in `plugins/dev-kit/skills/project-lead/SKILL.md`, only the after-merge cleanup ("Acceptance and merge") runs `claude rm <short id>` and `dev-kit-sessions archive --id <short id>`. The `gone:` crash bullet (Wake-up, about lines 1053-1057), "Refresh an overfull Manager" step 3 (about line 1161, only `claude stop <old id>`) and the fresh-restart path never do, so the dead session stays offline in the owner's phone list next to its fresh copy of the same name. Proposed: one rule in "Acceptance and merge" next to "A Manager that ended without a merge": whenever a Manager session crashes and is replaced, or is replaced by a refresh, the Lead retires the old session without asking (`claude rm <old short id>` then `dev-kit-sessions archive --id <old short id>`, same failure handling as after a merge), after the new Manager's «picked up» for a refresh; plus a pointer to it from the `gone:` bullet and from Refresh step 3. A cancelled Manager whose worktree stays is left out (it may be resumed).
Why: owner, 2026-12-11 (L: Zhratva): a crashed Manager stayed offline in the phone list next to its fresh copy: «Чому ти її раніше не прибрав зі списку? Це проблема явна.»; owner said «так» to this rule idea the same day.
Cheapest test: crash-restart one Manager and check the phone list shows one session.
Status: approved by the owner (idea, 2026-12-11).

## Designer misses differences in scale and spacing between a built screen and its board

What: `web-kit:designer` often misses differences in scale (computer: built screen drawn much larger than its board) and spacing between a built screen and its mockup board. Concrete case (2026-12-11, Zhratva, screen «Вхід вибором акаунта», phone, tab «Мобілка»): the board draws each group heading («Справжні акаунти (2)», «Симулятор · ...») tight against its first account row; the built screen puts a large gap under the heading, about equal to the gap above it, so the heading floats between groups. The designer reported «phone matches»; the owner prefers the board's tight spacing. Also missed: the board's chevron sits right after the heading text while the build puts it at the right edge (that one was approved, but the board was not redrawn).
Why: owner, 2026-12-11: «З масштабами і відстанями в дизайнера часто проблеми». `plugins/web-kit/agents/designer.md` step 1 already lists "spacing" under the look to compare, but line ~76 says "For a built screen, sizes, fonts and exact shades the board leaves open are not compared", a likely reason the designer treats spacing and scale as "left open". Cause not confirmed.
Cheapest test: rerun `web-kit:designer` on the pair [1-phone-list.png](ideas-evidence/designer-scale-spacing/1-phone-list.png) with a brief that lists no deliberate spacing differences and see whether it flags the heading-to-first-row gap; then repeat with a rule line saying that relative spacing (heading to its rows against between groups) and relative scale are always compared, even when exact values are left open.

Evidence (board on the left, built screen on the right):
- [1-phone-list.png](ideas-evidence/designer-scale-spacing/1-phone-list.png): phone, the heading floats with a big gap above its first row; the board draws it tight.
- [6-desktop-admin.png](ideas-evidence/designer-scale-spacing/6-desktop-admin.png): computer, the built screen is drawn at a much larger scale than the board.

## Evidence an entry cites is copied into the repo, never linked from a temp folder

What: in `plugins/dev-kit/skills/documentation/SKILL.md`, add an "Evidence" bullet next to the Defect / Idea bullets (about line 125): "Evidence: an entry (idea, defect, backlog item, finding) that cites a file (screenshot, log, output) copies it first into the target repo and links that copy. It never links a temp, job, scratchpad or run folder that will be deleted." Open points for the lead: where the copies live (this repo used `ideas-evidence/<topic>/` for the first case), and whether a project's run folders count as durable (the Findings bullet, about line 134, allows "run folder").
Why: owner, 2026-12-11 («Так» to the idea). Case: a Zhratva session filed the entry "Designer misses differences in scale and spacing..." citing a screenshot only by a path under `C:/Users/korov/.claude/jobs/<id>/tmp/`, which is deleted with the session; the owner had to ask for the evidence and said he expected the agent to see that this recurs in other sessions. A read-only check found no current rule on durable evidence (documentation SKILL.md lines 36 and 108-131; manager SKILL.md 324-332; the `other-repo-editor` agent).
Cheapest test: give a session a brief to file a defect with a screenshot sitting in its job tmp folder, and see whether the entry links a repo copy.
Status: approved by the owner (idea, 2026-12-11).

## Lead does agent-doable owner hand steps itself

What: in `plugins/dev-kit/skills/project-lead/SKILL.md`, section «Owner queue and critical items», the sentence starting «A Manager's ask for hand data work by the owner (labelling, spot-checking rows, a data dispute)» becomes: «A Manager's ask, or a plan or doc step, for hand work by the owner that an agent can do (labelling, spot-checking rows, a data dispute, pressing a button or calling an endpoint in a local or test copy)», keeping the rest of the sentence.
Why: owner, 2026-12-11, L: Zhratva: the Lead queued «press «Підготувати БД» in «Симулятор» of your local Zhratva copy» (a step a Manager wrote into a plan and feature doc) as an owner hand step; it was one admin API call the Lead could do. Owner: «Нащо мені шось робить, якщо це тестовий енв і ти сам можеш все натиснуть». The Manager skill («Less of the owner's involvement») already says to look for an agent way first; the Lead's queue filter only sends back hand data work, not app actions. The owner said «так» to recording this rule.
Cheapest test: give a Lead a queued «press a button in the local copy» item and check that it does the step itself instead of asking.

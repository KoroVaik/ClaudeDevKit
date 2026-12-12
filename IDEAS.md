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
## A project's own session kind picks its push level

What: a project's profile names its own session kind and which push level it follows (quiet talk, critical talk, or a
work session the Lead pushes for); dev-kit runs the pushes the same way.
Why: today only the «Discuss:»/«Interaction:» title prefix (and the Lead's critical mark) picks the self-push; a project with its own session kind
could not set its pushes. From «Discuss: Коли слати пуші», [plans/discuss-when-push.md](plans/discuss-when-push.md).
Cheapest test: wait until a project adds its own session kind, then map it in its profile by hand.
Owner said (2026-12-11): «Поки відкладаємо як ідею, просто не обов'язково до імплементації. Хай воно буде.»

## The owner's ask to pass something goes as ДОРУЧЕННЯ, never a mailbox letter

What: when a session passes the owner's words or his request to another session (his «+» to «Передати «L: Job» цю помилку?»),
it must use `ДОРУЧЕННЯ` by SendMessage (`plugins/dev-kit/messages.md`, «On the owner's ask», lines 23-27, and «How it is
sent», line 37). Make it hold mechanically: `dev-kit-sessions mail send` refuses (or warns and asks for `--kind`)
a letter whose text says «на прохання власника» / «власник погодився» / quotes the owner, pointing to SendMessage
with `ДОРУЧЕННЯ`; and/or one line in `dev-kit:project-lead` where a Lead passes a defect to another project's Lead.
Why: owner, 2026-12-12 (via «L: Job»): L: ClaudeDevKit sent his defect (a visible console window from Job's
`scripts/refresh.py`) to L: Job as a mailbox `ДО ВІДОМА`; it waited while he talked with L: Job, and L: Job learned
of it only from his question. Owner: «лід дев кіта затупив і не позначив це важливим, бо консолька це те що я бачу і
воно мені муляє очі»; he asked for this rule in the plugin backlog. The rule already existed; the Lead did not read
messages.md before sending and chose the kind itself.
Cheapest test: in a Lead session, the owner says «+» to passing a defect to another Lead; check the send is a
SendMessage `ДОРУЧЕННЯ` with his words in «», and that `mail send` refuses the same text as a letter.

## agent-kit: the user's direct request counts as the yes in a rule talk too

What: in `plugins/agent-kit` rules.md, «Check before you act or agree», the bullet «The user's own request to do a named thing is the yes: never ask it back (in a rule talk the bullet above holds)»: drop the rule-talk exception, so a direct «зроби X» / «запиши X» in a talk about a rule is the yes and the agent does not ask «Записати?» back. Ideas and refinements in a rule talk stay hypotheses as before.
Why: owner's «Так» on 2026-12-12 in L: Zhratva to «Вважати твоє пряме «зроби X» згодою і в обговоренні правил?»; owner, 2026-12-10: «Ну я ж сам попросив це зробити, нащо ти мене перепитуєш»; 2026-12-11: «Ну я ж сам попросив, нащо ти перепитуєш мене, чи треба це зробити? Звісно, що треба.» Found by the Zhratva retro.
Cheapest test: a rule talk where the owner writes «запиши X»: the agent edits with no «Записати?».
Verdict: owner said yes (2026-12-12, L: Zhratva); start a Manager.

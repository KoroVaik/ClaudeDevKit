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

What: the whole-conversation score and improvement search of the owner's talks also for the talk between sessions and between a session and its helpers. Built already: needless messages between sessions are marked one by one, and whole sessions are read for needless helpers and sessions (docs/features/fix-agent-problems-in-the-retro.md, "Whole sessions are read for what could be better").
Why: owner, 2026-12-07 («Discuss: Ретро розбирає розмови з тобою»): «треба буде оформити розгляд проблем при спілкуванні між сесіями, при спілкуванні сесій з помічниками, тобто для всіх видів спілкування».
Cheapest test: one past Lead day with its session messages scored by the agreed criteria; a loss the one-by-one marks missed is found.
Verdict (2026-12-09): keep as an idea; owner: yes («Поки що це додаємо в беклог»).

## A project's own session kind picks its push level

What: a project's profile names its own session kind and which push level it follows (quiet talk, critical talk, or a
work session the Lead pushes for); dev-kit runs the pushes the same way.
Why: today only the «Discuss:»/«Interaction:» title prefix (and the Lead's critical mark) picks the self-push; a project with its own session kind
could not set its pushes. From «Discuss: Коли слати пуші», [Push fewer times](docs/features/fewer-pushes.md).
Cheapest test: wait until a project adds its own session kind, then map it in its profile by hand.
Owner said (2026-12-11): «Поки відкладаємо як ідею, просто не обов'язково до імплементації. Хай воно буде.»
Verdict (2026-12-13): keep as an idea; owner: yes (2026-12-11).

## web-kit designer: sizes measured by the shot tool

What: `web-kit-shot` prints the measured sizes of the elements on a shot, and `web-kit:designer` judges space and size from them. The rest of the owner's remark on how the designer works is built (web-kit 0.4.28: every check runs whatever the brief narrows, no sizes guessed by eye).
Why: owner, Zhratva, 2026-12-17 («Discuss: Сповіщення над списком страв»): «Він надто часто тупить... підхід, можливо, в нього невірний»; the designer called a 72 px card 125 px and passed a card twice the height of its text.
Cheapest test: one shot with the measured height of a half-empty card in the designer's brief: it flags the empty space (`plugins/web-kit/agents/designer.md`, rule 2c).

## dev-kit discuss: a talk does not settle by itself a point that changes rules or the owner's work

What: `plugins/dev-kit/skills/project-lead/discuss.md`, the closing check: «The session settles itself what the owner's words already answer» gets a limit: a point that changes the rules or the owner's own work is always asked, never settled by the session.
Why: a process mistake in «Discuss: Тести з тобою поза чатом Lead», 2026-12-07: a talk settled such a point itself. Proposed wording: «Обговорення не вирішуватиме саме питання, що міняють правила чи твою роботу, а питатиме тебе».
Cheapest test: the next talk whose closing check finds an open point on the rules asks the owner about it.

## web-kit designer: judges what a rebuild dropped

What: in live work in the design sandbox (web-kit `design-screen` stage 2 and dev-kit «Design:» sessions) the designer also gets the shot of the look before the change and judges each part that vanished (an icon, a label, a count): better without it, or bring it back. The decision is the designer's, not a fixed "keep it" rule.
Why: in Zhratva a product group card was rebuilt with a pick box and silently lost its picture; the designer reviewed only the new shots and could not notice; the owner asked why the picture was gone. The "Nothing lost" check exists only for drawn boards (web-kit `skills/design-screen/stage1-mockup.md`, item 9).
Cheapest test: give the designer a before and an after shot with one icon removed and see that it names the icon and gives a verdict.
Owner: yes (2026-12-18).

## design session: a new slider puts away the old ones

What: in `plugins/dev-kit/skills/project-lead/design.md`, "A change to an existing screen", after "sliders of exactly that place ... and the owner tunes them;" say that in the same step the session adds the keys of every control of earlier, settled places to `hidden` in the project's state file, so the popup shows only the place being tuned; a hidden control's value keeps working.
Why: in Zhratva's «Design:» session a slider for one gap was added next to five controls of settled items, and the owner asked why the others were not put away, since they confuse. The rule says what to put on the popup, never what to take off. Zhratva's own popup guide (`frontend/src/sandbox/tweak/README.md`, "The owner's values") already says it.
Cheapest test: in the next «Design:» session, after a second place gets a slider, the state file's `hidden` holds the first place's keys.
Owner: yes (2026-12-18).

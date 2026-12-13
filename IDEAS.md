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
could not set its pushes. From «Discuss: Коли слати пуші», [Push fewer times](docs/features/fewer-pushes.md).
Cheapest test: wait until a project adds its own session kind, then map it in its profile by hand.
Owner said (2026-12-11): «Поки відкладаємо як ідею, просто не обов'язково до імплементації. Хай воно буде.»
Verdict (2026-12-13): keep as an idea; owner: yes (2026-12-11).

## Scheduled sessions get the idle move (custom compact) from the scheduler

What: the scheduler (the watcher's Invoke-Schedule part) does the idle move for every scheduled session itself, the same way as for registry sessions, outside the session and the Lead. It keeps the existing guards: not shortly before or during the slot's work, nothing open in the session. Once built, Job's project rule "Compact" in its `.claude/dev-kit.md` (Standing session section) is dropped or points to the plugin.
Why: owner, 2026-12-13, Job chat (Ukrainian, verbatim): «Сесія Scheduled вакансії не компактиться. ... зараз вона розрослась і фактично там нічого не відбувалося ... Вона мала б скомпактитися раніше. Бо зараз я маю подавати заявки, а вона вже розрослась, тому фактично мені доводиться чекати, поки вона скомпактиться», «треба, щоб ззовні все перевірялось. Тобто DevKit має про це заботитися», «нехай додасть у нормальний скедулер це все». Cause (checked): pc-kit `scripts/watch-servers.ps1` sends `MOVE idle` only to the Lead and its registry sessions (Manager, Discuss, Interaction). A session of a `## schedule` slot (Job: «Scheduled: Вакансії», started by the owner, not in the registry) gets no idle move and no fill check; Invoke-Schedule only wakes it and checks its code word. Job's `.claude/dev-kit.md` says the Lead compacts it when idle 30 min and nothing waits, but nothing triggers that check, so the session grew to about 260k tokens idle and the owner waited for a compact before applying for jobs.
Cheapest test: leave a scheduled session idle past the idle limit and see whether the watcher sends it the idle move on its own.

## Every picture sent to the owner has a caption saying what it is and why it is shown

What: in agent-kit's reply rules (`plugins/agent-kit/rules.md`, "Answering", the pictures bullet, "one send per block with its caption"), every picture sent to the owner gets a caption that says what it is and why it is there, in the owner's words (for example «Знімок тестувальника», «1. Варіант А: як зараз»); never a bare picture, never a caption that only analyses it. Where a client drops the text written before tool calls (the Claude phone and desktop apps showed only file cards and the final text), the context a picture needs goes in its caption. The picture's own description in the caption is underlined text (`<u>...</u>`, which the Claude desktop app renders), not bold; bold is kept for sections and attention (for example «Скарга:», «Пропоную рішення:»). The caption shows above the picture, so the picture's own description is the caption's last line, right above the picture; context text (the complaint, the solution) comes before it.
Why: owner, 2026-12-13: «всі картинки повинні мати description із підкресленим текстом»; bold on a picture description draws attention it does not need. Also from the Zhratva feedback talk, same day: the first picture (the tester's screenshot) carried only the complaint text and he could not tell what the photo was; he asked for a global or at least a plugin rule that every photo has a caption saying what it means and why it is shown. Earlier the same day the text written before the pictures did not reach him at all.
Cheapest test: in the next talk with pictures, check that every SendUserFile caption names what the picture is.

## A process mistake is never answered with a promise: the cause and the rule-edit question come in the same reply

What: in agent-kit's common rules (`plugins/agent-kit/rules.md`, "Process mistakes", which loads for every agent), a process mistake is never answered with a promise for this session ("далі буду..."); the reply carries the cause and the rule-edit question. A plain "why did you do X?" about the agent's output counts as pointing out a mistake, and so does a draft that promises to act differently. When the user points the mistake out, the reviewer's cause and the rule-edit question come in that same reply (`plugins/agent-kit/docs/process-mistakes.md` lines ~7-8 now say "At the end of the task show each rule edit"; only a mistake the agent noticed itself waits). The ban on promises sits only in `docs/process-mistakes.md:23-24`, which loads after the trigger fires, so move or repeat its essence into `rules.md`, where it always loads.
Why: owner, 2026-12-13 (Zhratva session «Discuss: Відгуки 2026-12-13-2», verbatim): «Це має бути глобальне правило, що мені не цікаві твої обіцянки по фіксу в конкретній сесії. Якщо ти таке замічаєш, то ти, відповідно, повинен щось фіксити в правилах. Бо є якась явна проблема, яка змусила тебе зробити цю помилку.» Incident: the owner asked «Чому ти написав це посеред наступного розбору?»; the agent answered with the cause and «Далі записуватиму вибір мовчки», starting no rule fix; the trigger list in `rules.md` ~325-328 names puzzled marks, apologies and "I should have", not a calm "why" or a promise.
Cheapest test: replay that "why" message; the reply must hold the cause and a «Записати: ...?» question, with no "далі буду..." line.
Owner said (2026-12-13): approved as an idea.

## Watcher reports a false `gone` for a Manager started a minute ago

What: on 2026-12-13 23:42 the Watcher sent L: Zhratva `gone: M: Значок скасування дії | f47f1978-... | not in the session list` about one minute after the Lead started and registered it, while `claude agents --json` showed it working with a pid.
Why: a false gone makes a Lead end or restart a healthy Manager (`plugins/dev-kit/skills/project-lead/crashes.md`, "A `gone` line with no done report", asks for this entry).
Cheapest test: start a bg session, register it at once, and run `dev-kit-sessions check` every few seconds for two minutes; see whether the session list misses a brand-new job.

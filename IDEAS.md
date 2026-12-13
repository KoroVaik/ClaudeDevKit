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
Verdict (2026-12-13): keep as an idea; owner: yes (2026-12-11).

## project-lead: the result of the owner's own request opens with «**Готово:**» above the blocks

What: in `plugins/dev-kit/skills/project-lead/SKILL.md`, «Message templates» (near line 72, after the project status section exception), add a second exception: the turn that finishes or fails a request the owner gave in the Lead's chat opens with agent-kit's first line («**Готово:** <result, link>» or «**Не вийшло:** <why>»), an empty line, then the blocks; that result is not repeated as a `- зроблено:` line. In «A request passed by PC Service» (near line 505), after `- зроблено: <what>`, note that a request given in the Lead's own chat uses the «**Готово:**» first line instead. In `plugins/dev-kit/hooks/lead-reply-form.py` (near lines 178-181), skip a first paragraph that starts with «**Готово:**» or «**Не вийшло:**» before looking for the first block title, and accept a reply of only that line. Checked: `docs/features/lead-messages-to-the-owner.md` has no deliberate ban on this first line, only the general rule of no free text before the blocks (it needs the exception too); the hook has no tests, «текст перед блоками» appears only in the hook itself (line 181).
Why: owner, 2026-12-13, L: Zhratva: he asked the Lead to start the local test copy for his phone; the fix of a phone error was told only as a «- зроблено:» status line next to an urgent question, he missed it and asked «Що там із запуском?», then «То чому ти сам мені не написав, а мені довелось тобі писати?». Cause (reviewer): the Lead template has no form for the result of the owner's own request, and the form hook rejects any text before the blocks.
Cheapest test: a Lead turn that finishes an owner request while an urgent question is open; the reply opens with «**Готово:**» and the hook passes it.
Verdict: owner said yes (2026-12-13, L: Zhratva) to «результат твого прохання Lead пише першим рядком «Готово:», над статусами»; start a Manager.

## Message kinds for a talk that agrees builds with Managers

- What: `messages.md` rows for a «Discuss:» talk that asks its Lead to start builds of the owner's picks (now sent as `ДОРУЧЕННЯ` with a profile note), sends `ВКАЗІВКА` to build Managers before a build (now only a review session after one), and gets their how-questions inside `ВІДПОВІДЬ`.
- Why: Zhratva, 2026-12-13, the `feedback-run` skill (talk «Discuss: Відгуки <date>»); the reviewer found these uses outside the kinds table.
- Cheapest test: the next Zhratva feedback run's talk and Managers exchange these messages with no hook refusal and no Lead triage line.

## An open question is re-asked in full after a session move

What: after a session move (a handoff load by the owner's skill `continue-work-in-another-context`, or a custom compact), an open question to the owner is re-asked once in full question form with its context (the owner's own quote, the screenshot), never as prose or a "waiting" status. Places: `plugins/agent-kit/rules.md`, "Questions to the user" (near line 183, "While a question to the user is open and unanswered, a later reply asks nothing and never repeats that question") gets this as a named exception; the owner's global skill `C:/Users/korov/.claude/skills/continue-work-in-another-context/SKILL.md`, Load steps 2 and 6 ("an unanswered «Дослівно» item is answered first") is reworded: an owner message is answered first; an open question to the owner is re-asked as agent-kit says.
Why: owner, 2026-12-13 («Discuss: Відгуки 2026-12-13», Zhratva): after a handoff load the agent retold the open question as a 9-sentence «Чекаю на тебе» paragraph with no question block; the owner: «Можеш нормально питання написать, а не цей спам», then «А контекст до питання де?», then asked for the screenshot and his own quote.
Cheapest test: load a handoff whose «Дослівно» has an open question; the first reply is one «Питання:» block with the quote and the picture.
Verdict: owner approved the idea (2026-12-13, same talk, «Ок»); start a Manager.

## dev-kit-app stop in a worktree must not stop the main checkout's app

What: the Lead's close step `dev-kit-app stop --project <Manager worktree>` (project-lead SKILL.md, «Acceptance and merge») acts only on processes that belong to that worktree: the profile setup step never copies another checkout's process records (`.agent-env/` App.json, Vite.json, ComfyUI.json, Urls.json) into a fresh worktree, and `dev-kit-app stop` refuses a PID or port not started from that worktree.
Why: Zhratva, 2026-12-13 (owner approved the idea in L: Zhratva): that stop killed the main checkout's Vite and ComfyUI, and the owner's phone copy of the app stopped opening; a worktree whose Manager started its own app (own Urls.json) was safe the same day. Likely cause, not checked in code: the setup step copies `.agent-env/` from main, so the worktree holds main's records.
Cheapest test: copy `.agent-env` with main's App.json into a worktree, run `dev-kit-app stop --project` on it, and check that main's Vite still listens.

## Lead answers an owner complaint or question in words before the template

What: in dev-kit project-lead «Message templates», when the owner's message is a complaint or a question (not a bare answer to the window), the Lead's reply opens with a direct answer in plain words (the cause, what changes), then the usual blocks.
Why: owner, 2026-12-13 (L: Zhratva, approved with «Так»): he wrote «Дивись скіки ти смітника мені пишеш, який мені не цікавий»; the Lead only fixed its output silently (agent-kit «after a correction: no apology, do the fix» plus the template's «nothing else» rule), and the owner asked «Я тобі писав про проблему, чому ти мене проігнорував».
Cheapest test: replay that turn and check the reply starts with an answer.

## Lead writes no text on the host's «say what you are doing» nudge when nothing changed for the owner

What: in project-lead «Forced output», the host reminder «The user hasn't heard from you in a while - say in a few words what you're doing, then continue» (fires mid-turn while the Lead works) does not count as the host demanding output; the Lead keeps working and writes nothing, and also never writes step notes between tool calls.
Why: owner, 2026-12-13 (L: Zhratva, approved with «Так»): he showed a phone screenshot of the Lead chat full of «Працює: ...» lines and English step notes («Close the talk session, then start the build Manager.», «Now the worktree and task file.») and called it junk; the current rule names exactly this reminder as one that allows the forced-output state.
Cheapest test: a Lead turn with that reminder mid-turn ends with only the final template message.

## A console step for the user: the agent also closes the window the script left open

What: in agent-kit `rules.md`, "Questions to the user", rule «A console step for the user» (the script ends with `pause` and is deleted after the user confirms): after the user's «Готово» the agent also closes the console window that script left open (stops the cmd.exe whose command line names the script), not only deletes the file.
Why: owner, 2026-12-13 (L: Zhratva, approved with «Так»): the Lead deleted the script after «Готово» but its window stayed open on «Press any key»; the owner asked «Ти закрив за собою консольку?».
Cheapest test: run a script with `pause`, answer «Готово», and check that no cmd.exe naming that script's path remains.

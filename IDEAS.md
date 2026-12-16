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

## Manager's closing line names a guessed merge time.
What: on 2026-12-14 about 00:37 a Zhratva Manager («M: Знімок і назва сторінки у відгуку», effort low) ended with «Готово, Lead зіллє роботу до 15:00 і закриє цю сесію.» though dev-kit:manager, "A task from the project lead", says HH:MM is the clock time of the ГОТОВО plus 5 minutes, never guessed; the Lead merged within minutes. The owner read it as nonsense («Це ж якийсь бред»).
Why: a wrong time in the owner's chat makes him think the Lead will wait half a day.
Cheapest test: have `dev-kit-sessions mail send` print the ready closing line with the computed time when it sends a ГОТОВО, so the Manager copies it instead of writing the time itself.

## agent-kit "Answering": no side work after the final message of a turn.
What: sharpen the "Answering" rule ("Run the turn's tool calls first, then write the answer once."): side work of a turn (edits, commits, records, helper launches) is done before the message the user must read, never after it; text written before a tool call may be collapsed or hidden by the phone app, so the message the user needs is always the turn's last text. Also a `dev-kit:facts-keeper` entry in `plugins/dev-kit/claude-facts.md`: the phone app shows text written before tool calls as a collapsed summary (observed once, screenshot by the owner).
Why: owner, 2026-12-14, Job project, session «Discuss: Технічна співбесіда Google», phone app. The agent wrote the full lesson message, then ran an Edit and a git commit in the same turn, then one more short line. The phone app collapsed the text before those tool calls into a short auto-generated summary line, so the owner saw only that summary plus a bare question and asked what it was about. Owner: «надсилання повідомлень фінальних має бути в кінці, а не перед тим, як ти службове надішлеш»; «Так.» (yes to the fix).
Cheapest test: replay that turn with the sharpened rule and see that the commit and the edit come before the lesson message, so the lesson is the last text.

## agent-kit: console scripts for the user show non-English text correctly

What: a `.cmd` with any non-ASCII text starts with `chcp 65001 >nul` right after `@echo off` (or keeps its messages ASCII); and when the owner sends a screenshot of a script's result, the agent reads the shown text and says when it is garbled. Place: agent-kit rules, the console-step bullet of «Questions to the user» (or `plugins/agent-kit/docs/windows-tools.md`).
Why: owner of project Job, 2026-12-15, «Job» chat, «Так» to the proposal. agent-kit's console-step rule (a ready `.cmd` script ending with `pause` in the user's scripts folder) says nothing about encoding. A `.cmd` written by the Write tool as UTF-8 with Ukrainian echo text ran in cmd.exe on the default OEM code page and printed garbage instead of «Теку ShieldPro видалено». The Lead also did not read the text on the owner's screenshot.
Cheapest test: write a `.cmd` with a Ukrainian echo line with and without `chcp 65001 >nul`, and have the owner run both once.

## dev-kit `discovery-round`: the first reply of a «Discuss:» talk about a screen's look comes with a picture

What: in `plugins/dev-kit/skills/discovery-round/SKILL.md`, step 4 «Reply»: when the first reply of a «Discuss:» session (the guess to confirm) is about how a screen looks or should change, it comes with a picture: a screenshot of the screen as it is now and, when the task already holds a clear proposal, a mockup of that proposal drawn with the `show-idea` slot. Today the picture rule covers only numbered questions, so the guess goes as text only.
Why: Zhratva, talk «Discuss: Картка нового типу страви», 2026-12-15. The owner got a text-only guess about an admin card and could not recall the card: «Я по тексту навряд чи вспомню», «То може ти скрін якийсь покаш!???». He approved this rule idea and added: «І з прикладом мокапа як ти пропонуєш, якщо є чітка пропозиція».
Cheapest test: start a «Discuss:» session on a look change of an existing screen; its first reply must hold the current-screen picture and, with a clear proposal in the task file, a proposal mockup.

## web-kit `design-screen` and dev-kit `discovery-round`: a given solution is judged as a user and may get the session's own variant

What: in `plugins/web-kit/skills/design-screen/SKILL.md` (stage 1, and "Show to the owner") and `plugins/dev-kit/skills/discovery-round/SKILL.md`: when a talk or a mockup task arrives with a ready solution (points from the project lead's topic or the owner's own idea), the session does not just draw those points. It also judges them as an ordinary user would (where the eyes go, where the hand clicks, what is near what) and, when it sees a better layout, draws its own variant beside the given one and recommends from the user's view, saying plainly where it differs from the given points. The recommendation line then rests on that user view, not on "the topic said so".
Why: Zhratva, talk «Discuss: Картка нового типу страви», 2026-12-15. The topic said "one place for the whole choice"; the session moved the answer buttons away from the evidence of each side without weighing it. The owner asked why, and said: «Мені не треба щоб ти як дебіл просто погоджувався з моїми хотілками, а надавав і свої рекомендації. Тобто тут було б непогано показати 3ій твій варіант», then «онови правила відповідно щоб ти давав свою рекомендацію, як юзер». The session's own variant (button next to each side's evidence) was the one the owner chose.
Cheapest test: give a design session a topic with a debatable layout point; its first show must hold its own user-view variant or a line saying why the given point is already best for the user.

## dev-kit `discovery-round`, web-kit `design-screen` (and agent-kit "Check before you act or agree"): every idea of the owner gets the session's own view in the same reply

What: in a discussion or design session, every idea of the owner (a wording, a button name, a layout point, a point from the lead's topic) gets the session's own view in the same reply: why it may be a bad idea, if there is such a reason, in one line, with the session's better option drawn or worded. Silence or a bare swap counts as a miss. The rule already exists in agent-kit in general form ("Check before you act or agree": the user's proposals are hypotheses with weak spots) but is skipped in look and wording talks; the places to name it are `plugins/dev-kit/skills/discovery-round/SKILL.md` and `plugins/web-kit/skills/design-screen/SKILL.md`.
Why: Zhratva, talk «Discuss: Картка нового типу страви», 2026-12-15. The session drew the topic's points without judging them, then swapped the owner's wording with only a short note. The owner: «для всіх моїх ідей ти маєш надавать свою думку, чому це може буть погана ідея, якщо така єсть», and approved this entry. Related entry above: the session's own user-view variant in design talks.
Cheapest test: in a design talk, the owner proposes the same label for two buttons; the reply must say in one line why that is weak and show the better option.

## agent-kit "Questions to the user": check that the tool allows an action before a question offers it

What: in `plugins/agent-kit/rules.md`, "Questions to the user", extend the check at the end of the sentence "A reason about what another agent or session will do is checked in its rules and the repo first." (around line 163): before a question offers an action (a tool call, a screenshot, a launch), check read-only that the tool allows it, and never offer one the tool is known to refuse. An extension of that check, not a new rule.
Why: MyPC, 2026-12-15. The agent offered and recommended "take a screenshot of the Claude desktop app" without checking; computer-use `request_access` for "Claude" was refused (Claude can never control or capture its own app window). The owner: «то нахера ти питав». He approved the idea with «так».
Cheapest test: replay that turn with the extended check; the screenshot is not offered, or a checked way (see the next entry) is offered instead.

## dev-kit facts: computer use cannot capture the Claude desktop app window (`plugins/dev-kit/claude-facts.md`, "Desktop app")

What: an entry for `dev-kit:facts-keeper` (only it edits that file), in the "Desktop app" section: computer use cannot capture or control the Claude desktop app window (`request_access` for "Claude" is refused). Workaround, checked 2026-12-15 on Windows 11: a screen capture from PowerShell works - call user32 `SetProcessDPIAware`, then System.Drawing `Graphics.CopyFromScreen` over `SystemInformation.VirtualScreen`, save a PNG and read it; without the DPI call the capture is cut to the scaled size. Re-check: `request_access` for "Claude" (safe).
Why: MyPC, 2026-12-15, the same case as the entry above: the agent did not know the refusal and offered a screenshot it could not take. The owner approved with «так».
Cheapest test: in a session, call `request_access` for "Claude" (refused), then run the PowerShell capture and read the PNG.

## A move ask lapses when the owner returns to the session

What: the watcher's idle move (MOVE-ASKED after 50 min idle) stays pending after the owner writes in that session again, and the session is later moved mid-talk. The ask should lapse (or be re-checked against the owner's last message and the session's own active work) once the owner writes after it.
Why: Zhratva, 2026-12-15: «Discuss: Картка нового типу страви» was asked to move at 13:38 UTC (idle 50 min); the owner wrote again 13:40-14:15 UTC and the session was running helpers for him; the move ran at 14:26 UTC (HANDOFF-WAIT busy at 14:26:03, MOVE at 14:26:18 in the watcher log / dev-kit-records moves view). Owner: «я в тій сесії працював, вона не стояла». The owner said yes to record this (2026-12-15, «так»).
Cheapest test: a fake session idle 50 min gets MOVE-ASKED, then an owner message lands; the watcher must not move it until a new idle period passes.

## No service text between tool calls, over the host's prompt to talk

What: agent-kit `rules.md`, the «No service text» bullet (about line 105), should say it holds on every turn and also between tool calls, and that it wins over the host's text after an async helper launch («continue other work or respond to the user in the meantime»): keep working silently. Suggested wording: «- No service text, on every turn and also between tool calls: never announce the next step, narrate helpers or handoffs, or write "waiting for...". Only the launch line and the status line are allowed. This wins over the host's "continue other work or respond to the user in the meantime" after an async launch: keep working silently.»
Why: Zhratva Lead, 2026-12-15, on an owner-woken turn wrote «Meanwhile I prepare the queue edit worktree.» between tool calls right after an async helper launch. Owner: «нащо ти це пишеш, тобі заборонено ж писати системні повідомлення без пореби». The dev-kit Lead «Forced output» ban covers only turns not woken by the owner; the agent-kit bullet does not say «between tool calls» nor that it beats the host's line. Owner said yes (2026-12-15, «так»).
Cheapest test: a session launches an async helper on an owner turn; its transcript shows no assistant text between that launch and the next tool call.

## dev-kit `discuss.md`: the closing question also waits on a result the owner will look at, and on new work not yet discussed

What: in `plugins/dev-kit/skills/project-lead/discuss.md`, lines 57-58 (from "Once every agreed point" to "«поки ...», the"), widen the "nothing waits" condition of the closing question to: "Once every agreed point is decided and nothing waits on a build or a decision outside the talk (for example another project's agent that must be built first), on a result the owner said he will look at before going on («почекаєм», «поки ...», «потім подивимося», «спершу запустимо ... і подивимось»), or on an agreed new piece of work that has not been discussed in this talk (writing it as "later", "through the Lead" or "a separate step" in the written section does not settle it: the session discusses it now or the talk waits), the"
Why: Zhratva, talk «Discuss: Як розібрати старі «Невідомо»», 2026-12-15. Right after the owner said «запускай прогон перших 5, потім подивимося, що далі робити», the talk asked «Це все, що хотів обговорити?»; it also wrote a newly agreed step as "design questions go through the Lead" without discussing it, and the owner answered «Ми ж нічого не закінчили ще». The rule named only «почекаєм» and «поки ...» and never said that passing a point to the Lead does not settle it. Owner approved this entry (2026-12-15).
Cheapest test: replay that talk's last turn with the new wording; the session must not ask the closing question and must offer to discuss the new step.

## question-reader stops a screen-change question with no picture

What: in `plugins/dev-kit/agents/question-reader.md`, after the checks of the question wording (now ends at line 30, «the question is about git he knows) are fine.»), add: "Then check each question for a picture. A question whose «так» would add, remove or change anything the owner sees in an app or on a screen (a mark, a label, a button, a note, a layout, on the phone or the computer) needs a picture in the brief: a screenshot or mockup named by file or link next to that question. When it has none, return `N. без картинки: <what would change on which screen>` and nothing else for that question; the session draws it before asking (web-kit:design-screen, «as now» against «changed»). Why: a talk asked the owner to approve a phone recipe mark in words only." Plus a return-list item (now line 35, after `N. вже вирішено: ...` (above); or): "- `N. без картинки: ...` (above); or".
Why: Zhratva, 2026-12-15, talk «Discuss: Як розібрати старі «Невідомо»». Owner: «Ти зараз просиш зміну на UI телефона і не показуєш її. Це груба помилка.» The reader passed a question about a phone screen mark that had no mockup. The owner said «Так» to recording this idea.
Cheapest test: run the question-reader on the question «Ставити позначку біля кількості, яку дописав застосунок?» with no picture in the brief; expect `1. без картинки`.

## agent-kit reply rules: a request for one example gets exactly one, with nothing after it

What: a rule in `plugins/agent-kit/rules.md`, in the reply rules: when the user asks for one example, the reply gives exactly one, with nothing added after it (no second example, no count, no extra explanation sentence). A reviewer proposed sharpening the bullet «No details or technical terms unasked, then only for the part asked. No compound sentences, background, side remarks or unasked options.» (about line 130) and the bullet «End every reply after work, an analysis or a report with the one recommended next step ...» (about line 182), so that an asked-for single item is not padded.
Why: owner, 2026-12-15, Zhratva session «Discuss: Картка нового типу страви»: «я попросив один приклад а ти знову напамив тексту!!!», then confirmed the extra part was a second example, a count and a sentence about a moved answer: «оця частина дійсно лишня була ...». The same failure happened twice in that one talk. The owner approved recording it on 2026-12-16 («Так»).
Cheapest test: ask a session «дай один приклад» on a topic it has just explained, and check the reply holds exactly one example and nothing after it.

## Retro sees work rebuilt from scratch across sessions
- What: a retro signal `rebuilt artifact`: the same helper type writes a file of the same kind and the same opening lines (paths and numbers normalised) in 3 or more sessions; flagged as «<agent> writes <ext> from scratch». Collect Write/Edit shapes in `analyse()` (plugins/rules-kit/scripts/retro_analyse.py:91, next to `bash` at ~169) and match them in the cross-transcript block of retro.py (~1621-1635, beside `script candidate`). About 30-50 lines.
- Why: Zhratva, 2026-12-16 (ДОРУЧЕННЯ from «Discuss: Картка нового типу страви»): web-kit:shot-taker writes a screenshot scenario from scratch for every request, so each is slow and the work is lost with the session; the owner: «І ретро не замітило такой критичной проблеми... пічально». No current signal can see it: `repeats` is per session, `script candidate` matches only Bash text, spend-kit `duplicate work` is per session and reads only (investigator, file:line in the Lead's records).
- Cheapest test: run the new signal on the Zhratva transcripts of 2026-12; it lists shot-taker's scenario files.
Verdict: 2026-12-16 Lead - do (a Manager, after the weekly limit resets); asked the owner.

## web-kit: screenshot specs of real app screens are kept in the project and reused

What: `plugins/web-kit` rules `browser-checks.md` (~line 115, "the caller writes the spec") first look for a saved spec in a project-profile folder for shot specs, run or extend it, and save a new screen's spec there; only the PNGs go to the screenshot folder. `agents/shot-taker.md` (~line 50, spec written into the output folder) writes or updates the spec in the folder the brief or profile names and reports whether the spec is new or changed. The profile names the folder (Zhratva already does: `.claude/dev-kit.md`, `tools/shots/`). Open points: a saved spec signs in with a `"@<path>"` password path and hard-codes ports, both differ per worktree - check whether `web-kit-shot` accepts a relative path or a placeholder; selectors in a saved spec go stale, so the rule says "update", not "trust".
Why: Zhratva, 2026-12-16: the owner asked for screenshots of three admin cards; shot-taker wrote the spec from scratch into the session's temp folder (about 10 minutes, ~57 tool calls), and the spec would be lost with the session. Owner: «Чому так по тупому організовано. Тобто купа роботи тупо зникне». He approved this entry on 2026-12-16 («Так»).
Cheapest test: the next screenshot request of the same screen in Zhratva reuses `tools/shots/admin-review-cards.json` and finishes in a few calls.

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

## «Discuss:» talk: one question per message, most critical first

What: in a «Discuss:» talk the agent asks ONE question per message, the most critical first (the answer often settles the next one, which then is not asked), and only what the owner's words and the sources do not settle. It replaces "at most 3 numbered questions per round" in `plugins/dev-kit/skills/discovery-round/SKILL.md` step 4 (lines 92-93) and "then ask the next numbered questions" (lines 8-10).
Why: owner, 2026-12-03 (Job, «Discuss: learning talk»): 11 numbered questions in rounds of three; the owner's idea about projects removed one question by itself. His words: «Питай по одном питанню в порядку критичності. Часто відповідь на одне питання вирішить наступне і треба його задавати буде», «І досить потоку питань їх уже десяток», «ану менше тексту!», «Сам вирішуй, не плутай мене. Ти з контексту бачиш що погоджено а що викликає питання». The idea was agreed by him («Так»); the exact wording is not.
Cheapest test: run one «Discuss:» talk under the new rule and count the questions asked against the ones the answers left unsettled.
Agreed (owner, 2026-12-03, «Так»; the idea, not the exact wording): before a «Discuss:» session shows its short plan (`plugins/dev-kit/skills/project-lead/SKILL.md`, "Short plan"), it launches a helper that checks, from the whole talk, the task file and its open points, that every question is closed and there is no ambiguity or gap. The session settles itself what the owner's words already answer; only the rest goes to the owner, one question per message, most critical first; the plan is shown only when nothing is left, so a point he did not answer is in no plan item (this settles the earlier "not yet agreed" hypothesis of a reviewer, "Short plan", around line 620). His words: «Отже в кінці обговорення має запускатися помічник який перевірить чи всі питання закриті і чи нема двозначностей або гепів».
Why of the check: in the same talk the plan was shown twice with unanswered questions inside; the owner answered «Ні!!!!!!» and «Гадаю були ще відкриті питання».
Cheapest test of the check: run it on that talk's transcript and see whether it names the missed questions.

## Questions to the owner: one standard last block «Відкриті питання»

What: in every session, the Lead included, questions to the owner stand as the last block of the message under one standard title «Відкриті питання». The Lead's window «Питання без відповіді» (`plugins/dev-kit/skills/project-lead/SKILL.md`, "Message templates") takes that title, so there is one name; the owner's global `CLAUDE.md` "Chat replies" gets the rule for ordinary sessions. Both are changed together, through `rules-kit:edit-rules`.
Why: owner, 2026-12-03 (Job, «Discuss: learning talk»): he answered the numbers of a report as if they were questions; dots or numbers no longer matter once questions stand apart. His words: «По харошому тут треба фіксить інше. Тоьто для питань має буть окрема секція і з стандартним виглядом і тайтлом Відкриті питання». The idea was agreed by him («Так»); the exact wording is not.
Cheapest test: one Lead message and one ordinary report under the new rule; check the owner answers the questions, not the report's numbers.
Agreed (owner, 2026-12-03, «Ну окей, надіюсь лід зрозуміє що треба зробить. Бо тут фактично ми доя глобал правила зробили темплейт секції питань»): the structure below is a template of the questions section for the global rules, for all sessions, the Lead included. Template, verbatim: «**Відкриті питання**», empty line, «1. <question> (<example or consequence>)», next line indented «Рекомендую: так - <reason>». In the Lead the questions stand under sub-sections named by the session that asks, in italics, the Lead's own under *Lead*; empty ones are not shown, numbers continue through the block, the «"X" питає:» prefix drops; the rest of the Lead's message (Статуси сесій first, «і ще N питань», «Приймаєш мої поради до обох?») stays. Example: «**Відкриті питання**», «*Lead*», «1. Беремо помилку встановлення в роботу?», «Рекомендую: так - інша людина не зможе встановити копію.», «*Айтеми в черзі для навчання*», «2. Замінюємо відео курсу практикою на Zhratva? (курс здався нудним)», «Рекомендую: так - практика прямо веде до цілі.», then «і ще 5 питань» and «Приймаєш мої поради до обох?».

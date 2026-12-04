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

## One central API credit balance check before paid calls (spend-kit)

What: one spend-kit command that gives the current API credit balance (from the latest Console read plus the API spend log since then, marked with its age), and a rule that a session checks it before a paid run: over 10 USD it runs without asking; under 10 USD it asks its Lead; spend over 1 USD per task is always reported to the Lead.
Why: owner, 2026-12-03 (Zhratva, «Discuss: Перевірка фото рецептів»): «має буть один централізований апі який видає остачу коштів, скажи це ліду, бо фігня якась з цими перепитуваннями». Today the balance is only in the weekly credits.md line (2026-11-29: 6.23 USD, a credit expiring 2026-12-05), and the spend log shows less than the Console. claude-facts.md says the Anthropic API gives no balance (status doubtful, not re-seen).
Cheapest test: re-check the Anthropic API reference for a balance or usage/cost endpoint (Admin API usage and cost reports); if one exists, read the balance with it once.

## Wait estimates far above the real time

What: review how sessions estimate a wait for the owner (a mockup, a model run, a build), so the stated time is close to the real one: for example measured times per kind of work kept in the records store and used before a rough upper bound.
Why: owner, 2026-12-03 (Zhratva, «Discuss: Перевірка фото рецептів»): «передай ліду щоб додав в беклог розгояд оціночного часу виконання, бо похибка надто велика». The session said a mockup would be ready «до 40 хвилин», it was ready in about 2 minutes; estimates of model runs («до 2,5 години», «до 1,5 години») were several times too high. The owner's rule «Never block the conversation while waiting» asks for an estimate and a rough upper bound when there is no measurement.
Cheapest test: collect the stated estimate and the real time of the last 10 waits from session transcripts and see by how much they differ.
Verdict (2026-12-04): talk with the owner first; owner: yes - «Discuss: Точніші оцінки часу», task file plans/wait-estimates.md.

## A look question in a discussion carries its mockup

What: `dev-kit:discovery-round` step 4 asks each question with "one real example from the project of at most 15 words" and never mentions a picture, so a «Discuss:» session asked the owner a screen-change question in words only. Change: a question about how a screen looks or changes carries its mockup picture, made through the project's show-idea slot (`web-kit:design-screen`) before asking, every time the question is shown. Where: `plugins/dev-kit/skills/discovery-round/SKILL.md`, step 4, the sentence "its example (one real example from the project of at most 15 words, as the owner's global rules ask) and".
Why: owner, 2026-12-04 (Zhratva, «Discuss: Зручність пілоту»): «Що за дебілізм. Це ж питання про дизайн, де приклад?»; «Так» to adding the rule.
Cheapest test: start a «Discuss:» session on a task that changes a screen; pass if the first look question comes with a picture.

## web-kit:design-screen stage 2: graded levels for a "more or less" remark

What: `plugins/web-kit/skills/design-screen/stage2-sandbox.md`, step 1 "Decide the variants": when the owner's remark asks for more or less of one value (more transparent, smaller, lighter, thinner), the variants are graded levels of that one value (for example 3-4 steps of opacity) next to variant 1 (today's look), so the owner picks a level from pictures instead of a single guess.
Why: owner, 2026-12-04 (Zhratva pilot review, the finger icon on the lunch pair photos): «Дай декілька рівнів прозорості я виберу який кращий. Доречі такий підхід треба запровадить, передай дев кіту». Step 1 today says the other variants differ in how the defect is fixed, but does not say to grade a single value.
Cheapest test: give a stage-2 session the remark «зроби іконку прозорішою» and check that its variant list is graded opacity levels plus today's look.

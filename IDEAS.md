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
Owner said (2026-12-24, asked whether he still misses such a page): «Ні, відкладаєм на по ім» (put off).

## A project's own session kind picks its push level

What: a project's profile names its own session kind and which push level it follows (quiet talk, critical talk, or a work session the Lead pushes for); dev-kit runs the pushes the same way.
Why: today only the «Discuss:»/«Interaction:» title prefix (and the Lead's critical mark) picks the self-push; a project with its own session kind could not set its pushes. From «Discuss: Коли слати пуші», [Push fewer times](docs/features/fewer-pushes.md).
Cheapest test: wait until a project adds its own session kind, then map it in its profile by hand.
Verdict (2026-12-13): keep as an idea; owner: yes (2026-12-11: «Поки відкладаємо як ідею, просто не обов'язково до імплементації. Хай воно буде.»).

## Spend expiring API credit evenly up to its expiry date

What: (home: spend-kit) before any session recommends paying for work from the weekly limit or from the API, compare the bonus credit left with an even linear spend up to its expiry date (full sum x days left / days of the term): more left, recommend the API; less, the weekly limit. `spend-kit-api balance` could print the even-spend sum and the side to recommend, so no session computes it by hand.
Why: on 2026-12-24 Zhratva's Lead recommended the weekly limit for a recipe analysis while about 98 of 100 USD would expire on 2027-01-02. The owner approved the rule for all projects («Так.», 2026-12-24): «чим ближче до дати згоряння, тим менше доступних доларів бонусних має бути на рахунку. Якщо їх більше, то має пропонуватися використання API коштів, а не лімітів. І навпаки». Zhratva has it in its recipe-analysis skill, step 2, "Choosing the executor"; once spend-kit has it, that text can become a pointer.
Cheapest test: with the credit log line of 2026-12-23 (98.41 USD left, expires 2027-01-02), `balance` on 2026-12-24 prints about 33 USD as the even-spend sum and recommends the API.

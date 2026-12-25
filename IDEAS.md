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

## The retro report leaves out changes the owner asked for himself

What: `rules-kit report` (and the count in its offer) does not list a change whose cause was the owner's own remark or request and that he said yes to in a session; only what the retro found, or sessions fixed by themselves, stays. With nothing else left there is no offer that week.
Why: Prishch, 2026-12-25: the week's report held one item, the Windows network window (item edit-2026-12-24-5c58e95), which he had raised and approved himself the day before. He asked «А чому це винеслось в ретро, хоча це я сам робив зауваження стосовно цього?» and said «Окей» to leaving such changes out. The feature docs/features/fix-agent-problems-in-the-retro.md, "What you see", now includes them.
Cheapest test: run the report for Prishch over that week: the offer is `none`.

## A «Design:» session offers levels for a look he gave only a direction of

What: in `plugins/dev-kit/skills/project-lead/design.md`, "How a «Design:» session works", after "comes to mind." of the "Small steps" bullet, add: "When his words give a look's direction but not its exact value (a colour, a size, a spacing: «синьоватим», «менше», «може X краще?»), X is one end, not the answer: before any shot the session puts 3-4 levels between X and today's look on the tweak popup, drops each one its look check names a risk for, and sends at most 3 as one set of shots, its pick named with why; the pick goes to the other themes and screens after his choice. An exact value he named gets one shot. A named exception to the one shot of "Two messages per item"."
Why: Zhratva, «Design: Кнопки в телефоні», 2026-12-25: he wrote «Може партнера зробити якийсь синьоватим кольором краще?», the session put one blue into all themes and showed one shot; he answered «Надто синій. Ану, зроби декілька відтінків між синім і зеленим [...] І я хочу, щоб ти сам також думав, а не я тобі все вказував, що робити.» A reviewer found the graded-levels rule only in `plugins/web-kit/skills/design-screen/stage2-sandbox.md:26-30`, which a «Design:» session does not read; dev-kit must not link into web-kit.
Cheapest test: give a «Design:» session «може, зробити це трохи синішим?» and see whether it returns 2-3 shades with its own pick, not one.
Owner said (2026-12-25): approved this idea.

## A rebuilt screen is judged beside its approved neighbour, controls standing together as one group

What: (paths under `plugins/`) (1) `dev-kit/skills/project-lead/design.md`, "Small steps" bullet: after "is first judged over the whole screen" add "(as is every screen it rebuilds, before its shot goes out, beside the approved screen one step earlier in the flow: shared parts keep their place and look)"; in the next bracket add "controls that stand together as one group"; keep the words "comes to mind.", the entry above anchors on them. (2) `web-kit/agents/designer.md:105`: after "than its neighbours," add "controls standing together that differ in alignment, or in kind with no difference in job or rank,". (3) `web-kit/agents/designer.md:134`: replace the last sentence with "With no mockup, check 1 runs against the approved neighbour shot, for the parts both have; with neither, say it was skipped."; in `web-kit/skills/design-screen/SKILL.md:80-81` the brief also gets that shot, labelled "approved neighbour, not a variant".
Why: Zhratva, «Design: Кнопки в телефоні», 2026-12-25: the cooking screen was rebuilt with three stacked controls of three widths and alignments, though the approved screen before it («Обрано») held the same parts in one card and one row; the designer passed it on weight, fit and cut text. The owner: «Мені щось не подобається розміщення кнопок. [...] воно взагалі стрьомно виглядає. Дивно, що це ти вважаєш нормальним.»
Cheapest test: give the designer the three-stacked-controls shot with the approved neighbour shot and see whether it names the mixed alignment.
Owner said (2026-12-25): approved this idea («2 так.»).

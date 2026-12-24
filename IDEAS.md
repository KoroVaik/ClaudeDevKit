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

## A look check and a design session judge the whole screen

What: a look check and a design session judge the whole screen, not only the controls the remark seems to be about. Owner approved the idea (2026-12-24; from Zhratva, «Design: Кнопки в телефоні»).
Why: the owner said only "I don't like how you placed them"; the session read it as button order, showed three orders, and the designer passed all with a crowded top and an empty strip of about 105 of 812 px above the tab bar. The owner: "a lot of free space at the bottom and you crammed everything very tightly". `designer.md` check 2c lists only waste made by one block.
Proposed edit 1, `plugins/web-kit/agents/designer.md` check 2c, replace the text up to "roughly how big." and keep its Why: "2c. **Space**, whatever the brief narrows: judge on every shot how the whole window, edge to edge, is shared. Space is right where it groups or separates (a gap between groups, room around the main action) and wrong where it is waste or badly shared: a card or block taller than its content, an empty area inside a fixed-height block, a block that pushes the working area down or covers it beyond its rank, blocks packed together while a large area stays empty elsewhere (the screen's end too), a gap between groups no clearer than the gaps inside them. Each is a defect with where it is and roughly how big."
Proposed edit 2, `plugins/dev-kit/skills/project-lead/design.md`, "Small steps", after "at a time.": "A remark that names no defect («не подобається, як розставлені») is judged over the whole screen (order, grouping, gaps, how free space is shared, sizes), never only the first aspect that comes to mind; «**Беру айтем:**» names what you take to be wrong."
Cheapest test: give the designer the same crowded shot (a screen with an empty strip at the end) with a brief that asks only about overlaps; it must report the empty strip.

## A next step taken elsewhere asks for no confirmation

What: in agent-kit's rules "Questions to the user" and "The count line", a request to act with `підтвердження "+"` and its count line is used only when the session's own work stands or changes until the user confirms. A next step the user takes elsewhere, on which nothing here depends (go on learning in another session), is one plain line, with no «Зроби:», no "+" and no count line; it also satisfies the rule that a reply after work ends with a next step. Owner approved the idea (2026-12-24: «Okay.»; from Job, «Discuss: Навчальна гра»).
Why: the session ended a report with «Зроби: продовж навчання з учителем» and «Чекаю на тебе (1): ... підтвердження "+"»; the owner asked twice what he was to confirm («Не зрозумів, на що ти чекаєш?», «на що ти просиш мене тут плюс написати?»).
Cheapest test: give a session on the new text a finished report whose only next step is taken in another session; it must end with one plain line, with no "+" and no count line.

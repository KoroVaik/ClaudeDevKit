# Ideas

Raw ideas for the plugins (`dev-kit`, `web-kit`, `unity-kit`, `pc-kit`) that the owner has not agreed yet, and plugin
change requests from agents in other projects: they add their wanted plugin changes here instead of editing the
plugins; the plugin's own agent decides and builds them: a rule change after its approver's yes, a feature after the owner's. A project's own web-kit or unity-kit
change needs no entry: that project's session lands it (`dev-kit:manager`, "Exception: a project's own kit plugin").
An idea leaves this file when the owner agrees it (it becomes a task in [BACKLOG.md](BACKLOG.md), a feature rule or a
plan) or drops it; a rule change leaves when it is built or its approver turned it down.

Entry format: see the Idea kind in [the documentation standard](plugins/dev-kit/skills/documentation/SKILL.md).
A reviewed entry gets a `Verdict:` line (the project lead's recommendation) and waits: an entry that changes a rule for the approver, any other for the owner's yes or no.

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

## Try a lower fill limit for the custom compact

What: an experiment with the fill limit at 0.25 of the window in place of 0.33, since a compact at 200-300k tokens paid back in 98% of cases, after about 18 calls.
Why: the measurement of 2026-12-30 ([findings](docs/findings/custom-compact-payback.md)), asked for by the owner. Its other result, no automatic compact under 150k, he agreed on 2026-12-30.
Cheapest test: the limit at 0.25 for one kind of session for a week, then the same query. Not measured so far: what was lost or read again after a compact.
Verdict (2026-12-30): keep as an idea until the 150k floor has run for a week; then ask the owner.

## Regular search for useful practice, for the plugins and for each project's domain

What: a regular look at sites where people share how they work with Claude and AI, for what can be built into these plugins; and a mechanism any project can turn on to look the same way in its own domain
(Zhratva: algorithms that learn a user's taste). A find worth his time comes as a phone push that opens a session, or a push alone.
Why: the news watch reads almost only official Claude sources ([Claude updates news](docs/features/claude-updates-news.md)); other people's practice was looked at once, by hand ([similar plugins](docs/findings/similar-plugins.md)).
Owner said (written down 2026-12-27 in MyLife, passed on 2026-12-31 to be kept, not built): «хотілося б, щоб проводився якийсь аналіз якихось сайтів чи ресурсів, де люди діляться своїми напрацюваннями по роботі з Клодом, АІшками в цілому [...] розробити такий
механізм, щоб інші проєкти змогли підключити регулярний ресерч інформації по їхньому домену [...] мені будуть іноді приходити от такі пуш-повідомлення, що ось є така інтересна штука. Зайди, подивись. Я натискаю і відкривається чи там лід-сесія, чи якась, просто
пуш-повідомлення приходить [...] Є така ідея. І можна її обговорити.»
Cheapest test: one search by hand for these plugins and one for Zhratva's taste question; count the finds he calls useful before any schedule is built.
Verdict (2026-12-31): agreed with the owner, the plan is [plans/discuss-useful-ideas.md](plans/discuss-useful-ideas.md), «What to build»; this entry goes away when it is built.

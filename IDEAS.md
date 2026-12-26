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

## After a found problem, look for its neighbours before calling it closed

What: (testing calls it defect clustering) when a session finds or is shown a miss, a defect or a gap (code, docs, a plan, a check), it asks before the fix what the cause is and where else the same cause would leave a trace; it does one bounded look there (same file or function, same list or source, sibling cases) and says what it looked at and found, also when nothing. Only when the cause is a wrong source, list, assumption or pattern (likely to repeat), never for a typo or a one-off.
Why: owner, 2026-12-26: «як в тестуванні ... знаходиш дефект, то в цій функціональності дуже вірогідно, що ще поряд буде десь дефект. Тобто, що коренева проблема може бути якась інша. Відповідно, треба після знаходження проблеми пересерчити ще поряд щось. Не знаю, чи це доцільно, подумай і додай». Case (repo Job, 2026-12-26, learning goal for a job interview): three duties named in the job ad (preventive maintenance, installing a new server, end of life with data erasing) were in no lesson, because the coverage table was built only from the recruiter's letter, not from the ad and the role page; adding the three topics alone would have left other gaps of that cause unseen, and the owner had to ask for the wider check.
Already there, in part: `plugins/agent-kit/rules.md:33` (find the cause before a fix, nothing on its other traces); `plugins/agent-kit/rules.md:325` (every case with the same cause, rules only, not work results); `plugins/dev-kit/skills/fix-bug/SKILL.md:33` (compare with similar code that works, to diagnose, not to find further defects).
Worth it (the recording agent's view): yes, with the limit above, as the cost is extra reading on fixes. Open for the lead: where it lives (agent-kit "Verify before you claim", or dev-kit `fix-bug` and the reviewer) and what bounds the look.
Cheapest test: replay the Job case with the rule text and see whether the session checks the ad and the role page unasked and reports the result.

## The cost of work names the subscription and the API apart

What: every session that states what work has cost or will cost gives two figures, each named: the share of the weekly limit (from past records, `spend-kit session`) and the API money (0 when none); one of them alone is not an answer. E.g. «Завершити дослідження: ~1% ліміту підписки, API 0 доларів». Likely places: `plugins/dev-kit/records.md` ("The cost of a proposed step") and `dev-kit:manager` ("Stating the cost of work").
Why: the owner asked what finishing a research would cost; the Lead gave only the API money of its trials, though the research itself runs on the subscription, which he had just asked to spare (L: Zhratva; owner: yes to the idea, 2026-12-26). `records.md` already asks for a share of the weekly limit, but nothing says what to do when the work uses both.
Cheapest test: ask a lead for the cost of a task that has both a session and paid API calls; the reply holds both figures.

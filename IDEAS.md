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

## When a custom compact pays off, by our own records

What: an analysis over the store of records that finds the context size and the moment at which a custom compact costs less than going on with the old context, per session kind (a Lead, a talk, a Manager); then the fill limit (0.33 of the window), the move of an idle session and the idle ask get their values from it.
Why: owner, 2026-12-27: «в мене є підозра, що ми надто рано часто робимо компакт, і вигідніше користуватися контекстом біля 200 тисяч токенів із кешу, чим робити компакт на ньому, щоб заново 100 тисяч завантажувалось в кеш».
A first rough sum, not a measurement (weights of `model_weights`, `plans/retro-coverage-data.md`: cache read 0.1, 1h cache write 2.0): 200k -> 100k costs about 200k units to write the new context and saves about 10k per call, so with a warm cache it pays back after about 20 calls, later with the cost of the notes. With a cold cache the old 200k is written again anyway (about 400k against 200k), so there the compact wins at once.
Measure: the real context right after a compact and what it is made of (rules, skill, handoff); calls per session after a compact until the next one or its end; the cost of writing and loading the notes; how often a session comes back to a cold cache; what was read again or lost after a compact. Whether the weekly limit counts cache reads by the same weights is not known: check it first.
Cheapest test: queries over past compacts, no new runs: for each, its cost against what the calls after it saved; the share that never paid back, by size before the compact.
When: after the reset (2026-12-30 16:00), with the token-saving mode in BACKLOG.md.
Verdict (2026-12-30): build the values from the measurement below; the suspicion does not hold above 200k. Measured on past moves since 2026-11-23 ([findings](docs/findings/custom-compact-payback.md)): of 227 with a warm cache, a compact at 200-300k paid back in 98% of cases, after about 18 calls; at 150-200k in 80%, after about 24; under 150k in 11%. Proposal: no automatic compact under 150k, keep the fill limit as it is, and try a lower one (0.25 of the window) as an experiment. Not measured: what was lost or read again after a compact, and whether the weekly limit counts cache reads by these weights.

## A picture goes under the text it belongs to

What: in a reply with pictures the order is text, then its picture (`SendUserFile`), then the last short text with the question and the count line; today the common rules lead to all pictures first and all text after them. Places in agent-kit's `rules.md`: "Answering" ("the answer is the turn's last text message", "a picture replaces the text written just before it in the phone app", the conclusion under a set of pictures) and "Reply style"; the owner leaves it to this project how to implement it properly. In `plugins/dev-kit/claude-facts.md` two entries say the opposite of what was seen and need a re-check: "Text written between tool calls does not show in the phone app chat of a Remote Control session" and "Text before a tool call may show on the phone as one short auto-generated summary line"; also "A `SendUserFile` caption never shows in the phone app" (the caption showed in italic).
Why: owner, 2026-12-27 (a lesson session of the project Job, background session over Remote Control, Claude Code 2.1.358): «взагалі шикарно», «це в рази зручніше читати», «напиши коло DevKit проєкту цю замітку, щоб він її потім організував, як правильно заімплементити»; earlier in the day a picture sent above the text made the next task seem to begin before the verdict on the last one. Seen once on his Android phone (his screenshot, not stored here: the repository is public): the full text above, a grey line «Передано 09.png», the caption, the picture, the last text. The picture's preview in the chat is a square cut from its middle, so the left and right edges of a wide picture are cut off until it is opened. The Job project's own lesson rules already use the new order (`.claude/skills/learning/SKILL.md` step 3, "Pictures").
Cheapest test: in a session he watches on the phone send a text, a picture, a text, a second picture and a last text in one turn; he says whether every text stands in full. (Two pictures with a text between them are not tested yet.)
Verdict (2026-12-30): build, but only after one live test on his phone. The two sources disagree: the controlled test of 2026-12-16 saw the text before a picture vanish, his screenshot of 2026-12-27 shows it in full. If every text stands, change the order in "Answering" and re-check the three facts entries; if one vanishes, keep today's order, since a lost text costs more than an awkward order.

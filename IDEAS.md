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

## A named cause must explain everything the user reported
What: in `plugins/agent-kit/rules.md`, "Verify before you claim", replace the bullet "A cause of a change or a past result named with no record ..." with: "A cause of a change, a past result or a thing the user saw is stated as fact only when a record of that very thing shows the cause explains every part of what was reported. Otherwise (no record, a record of something else, a part left over) it is called «не перевірено», with the unexplained part named." The owner approved the idea on 2026-12-24 («Так.»).
Why: Prishch, 2026-12-24, «Interaction: Розробка додавання точок»: the owner said the skin's fold does not turn when he brings the fingers together. The session found in the record that the hand still pulled down and told him this four times as the cause; he answered that the finger already moved sideways. Only then was the skin itself looked at in the same record: it was glued to the finger and carried 17 mm down.
Cheapest test: replay that talk with the new bullet: the first answer must either name the skin's own record or say «не перевірено».

## A mix of pictures the owner saw is judged by eye before it goes out
What: in `plugins/web-kit/skills/design-screen/SKILL.md`, after the lines on when a small tuning skips the look loop (about lines 112-116): a request that points at pictures the owner already saw (a mix of two, «like the second but ...») is never a small tuning, also in a «Design:» session. Before the result goes out, `web-kit:designer` gets the shots of the named pictures, the result's shot and the owner's words verbatim, and passes it only when what he asked to keep, change or drop reads so to the eye. A mix is judged by how it looks, never by its values. In `plugins/dev-kit/skills/project-lead/design.md` ("Nothing checks the page while the owner looks", line 48) name this as the exception, since a «Design:» session may not have the skill loaded. The owner approved the idea on 2026-12-24.
Why: Zhratva, 2026-12-24, «Design: Кнопки в телефоні»: asked for something between two palettes, the session averaged the hex values, checked only pixel colours and sent it; the owner: «Я ж попросив щось середнє взяти, а ти взяв коричневе.»
Cheapest test: replay that request on the session part with the new wording: a comparison with both source shots must come before the picture is sent.

## A question with a known answer is not asked, and the rest go on one concrete example
What: the owner said yes (2026-12-24, «Discuss:» session of Zhratva) to this rule for questions to him: (1) a question whose answer is obvious, or already follows from an answer he gave, is not asked: the session records the answer itself; (2) every other question is asked on one concrete example, not on a general case over several. Likely places: `plugins/dev-kit/skills/discovery-round/SKILL.md` step 4 and `plugins/dev-kit/agents/question-reader.md`, which passed all three bad questions as «ok». The rule text names no dishes: the plugin serves all projects.
Why: Zhratva, 2026-12-24: he was asked whether "a ready base is prepared where the dish itself is named" for all dishes at once: «Не зрозумів питання. Варити чи пекти? Що?»; then the same on one dish, though his earlier «Так» already settled it: «Що купили равіолі, то що ще варить? Я не розумію. Якесь дебільне питання.»
Cheapest test: give the question-reader those two questions with the goal text that he already answered «Так»; the first must come back flagged as general, the second as already settled.

## A shot sent to the owner is checked to show the thing its message talks about
What: in `plugins/dev-kit/skills/project-lead/design.md`, "Two messages per item": before a shot goes to the owner («Беру айтем», «Пофіксив» or with a question), a cheap helper confirms that the shot shows the very thing the message talks about (a rating, a card edge), and not an empty or other state. When the owner's data has no such thing, the session first makes an example with the sandbox's mock answers and says the data is made up. The owner approved the idea on 2026-12-24.
Why: Zhratva, 2026-12-24, «Design: Кнопки в телефоні»: the «Беру айтем» shot about ratings in «Історія» showed an empty history; the session had not looked, the designer found it afterwards.
Cheapest test: replay that part of the session with the new wording and see that the empty shot is not sent.

## The next item on another screen waits for the «так» to the one on the table
What: in `plugins/dev-kit/skills/project-lead/design.md`, "Two messages per item", change the sentence "With more items named, it takes the next one without waiting": the next item that is about another screen is shown only after the owner's «так» to the screen on the table, and a message never holds shots of two screens (two states of one screen are fine). Items he named himself on the same screen still go one after another without waiting. A screen counts as closed only on a «так» to a question about that very screen: a bare «так» that answers another open question (a rule edit, for one) does not close it, and the session stays on the screen and asks about it. The owner approved the idea on 2026-12-24.
Why: Zhratva, 2026-12-24, «Design: Кнопки в телефоні»: a «Пофіксив» for one screen came with «Наступний айтем» for another; the owner: «І не треба мені наступний скрін показувати, поки ми з одним розбираємось.» Earlier the same day: «Щось багато ти мені наспамив картинок. Давай по черзі.» Same day, same session: the owner's «Так» answered a rule question, the session took it for the screen too and showed the next one; the owner: «Так, стоп, ми ж тільки що обговорювали, чому не ці, а те інший слайд мені включив.»
Cheapest test: replay that part of the session with the new wording and see that the second screen waits for the «так», and that a «так» to another question leaves the session on the screen.

## A question about a look shows both pictures: as it is now and as proposed
What: in `plugins/agent-kit/rules.md`, "Answering", sharpen "A question or proposal about how something looks carries its picture every time it is shown": a question that proposes a change of a look carries two pictures of the same view, the look as it is now and the proposed one (a mockup or a drawing over the same frame when nothing is built yet, and the caption says so). A picture of the present look alone does not count; until the proposed one exists the question waits. The same check for `plugins/dev-kit/agents/question-reader.md`: with only the present look it returns `без картинки`. The owner approved the idea on 2026-12-24 («Так, запиши.»).
Why: Prishch, 2026-12-24, «Interaction: Розробка додавання точок»: asked whether to draw fine wrinkles on the skin's fold and showed only the fold without them; the owner: «А де тоді з зморшками, з чим мені порівнювати?»
Cheapest test: replay that question with the new wording: it must come with a picture that has the wrinkles, or wait for it.

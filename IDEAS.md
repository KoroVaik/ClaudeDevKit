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

## A Lead writes a session link only from a command's output

What: a session's link in a Lead's message is copied only from command output seen in that session (`dev-kit-sessions list`, or the `bridgeSessionId` of the session's job state); with no such line the name stands alone. Best held by `plugins/dev-kit/hooks/lead-reply-form.py`: a `claude.ai/code/session_...` link that no known session has is sent back. Also let `dev-kit-sessions others` print the link, since a standing session of a `## schedule` section is in no registry.
Why: L: Job, 2026-12-25: naming «Scheduled: Вакансії» (not in the registry), the Lead made up `session_01Scheduled`; the link led nowhere. The Lead found it itself. Owner, 2026-12-25: «Ок» to recording this.
Cheapest test: feed the hook a reply with a made-up session link and one with a real link: only the first is sent back.

## `dev-kit-sessions unchanged` misses an open question after a «Помилка:» message

What: after a Lead message that opens with «**Помилка:**» and ends with the question window, `dev-kit-sessions unchanged` prints the waiting count line, not «**Без змін:** з HH:MM».
Why: L: Job, 2026-12-25 09:28: the message held one open question and its count line, yet at the next event the command printed «**Без змін:** з 09:28», and the Stop hook refused the count line the rules ask for. The cause is not checked.
Cheapest test: run the command on a transcript whose last Lead message opens with «**Помилка:**» and holds a window: it prints the count line.

## A verdict on the owner's proposed look splits measured defects from taste

What: in `plugins/dev-kit/skills/project-lead/design.md`, "Small steps": when the owner proposes a look or asks what the session thinks of it, the reply first says what is measured wrong on the screen (or "nothing"), then what is only taste, with the main minus of his change.
Why: Zhratva «Design:», 2026-12-25: the session agreed to wider side margins as if they were a defect, when only one line was misaligned; the owner asked «Ти погодився бо я так запропонував?». Owner approved recording this.
Cheapest test: replay that question with the shot: the reply must name the misaligned line as the only defect and call the margins taste, with smaller photos as the minus.
Wider version: [An opinion question gets a checked verdict, not agreement](#an-opinion-question-gets-a-checked-verdict-not-agreement).

## An opinion question gets a checked verdict, not agreement

What: the wider version of [A verdict on the owner's proposed look splits measured defects from taste](#a-verdict-on-the-owners-proposed-look-splits-measured-defects-from-taste). Approved by the owner 2026-12-25: «потрібно дуже добре проаналізувати правила, щоб ти критичніше мислив, часто бачу що агенти погоджуються не подумавши добре». Ranked:
1. `plugins/agent-kit/rules.md`, "Check before you act or agree", first bullet, replacing "give the verdict with its weak spots": "An opinion question is not a request to change. Before answering, check what it claims (against the standard, or 2-3 outside examples when it is about what is usual). Open with «так», «ні» or «це смак», never a bare «згоден», and name what gets worse. Against the proposal, ask «Leave it as is?»."
2. `plugins/dev-kit/skills/project-lead/design.md`, "Small steps" (a remark that names no defect): the finding may be that nothing is broken; a «what do you think?» gets the verdict first, a trial follows only if it helps judge. The same exception where `plugins/web-kit/skills/design-screen/SKILL.md` says to draw it at once.
3. `plugins/agent-kit/rules.md`, "Helpers and models": a check's brief never names the wanted answer, it asks which is better, if either; the helper's reservation goes to the user with the advice.
4. `plugins/agent-kit/rules.md`, "Reply style", the caveat sentence of the verdict cap: name what the advised option costs ("nothing is lost" is allowed); other caveats only if they could change the verdict.
Why: existing rules already demand a checked verdict, but others pull towards agreement: "draw it at once", advice always worded as yes, a caveat allowed only when it could make the verdict wrong, and briefs that name the wanted answer ("does it read as narrower and calmer"). About 20 of the notes in `C:/Users/korov/.claude/rules-kit/notes.md` fit (unchecked claims, giving way). No hook on an agreeing opener: a search of transcripts found only 2 such openers, and a model would only rephrase. Downsides: slower answers; one extra turn when the owner wanted the picture at once.
Cheapest test: rerun a designer check neutrally on the same two shots; replay the 2026-12-25 question «Гадаю застосунок не повинен бути таким широким, як гадаєш?» three times with the old and the new text.

## agent-kit: «Чекаю на тебе» only when the work stands without the owner

What: agent-kit, "The count line": the line «**Чекаю на тебе (N):** ...» ends a reply only when the session has nothing left to do until the owner answers. While the session or its helpers still work, an open question or request to act is shown by another last line that says the work goes on, for example «**Працюю далі.** Коли зможеш (1): спробуй нову гру». The number in the session's title and the hook that sends a reply back accept both forms.
Why: «Interaction: Розробка додавання точок» (Prishch), 2026-12-25: every reply ended with «Чекаю на тебе (1): твоя гра» while the session and eight helpers were working and nothing depended on his play. Owner: «Але ж ти не чекаєш на мене, а робиш роботу. Нащо ти брешеш?»; to this change he said «Так» the same day. The rule knows only one line for every open question; the `!` after the number that marks a stop of work does not make the plain line true.
Cheapest test: replay that reply with the old and the new text: with helpers running it ends with the "work goes on" line, with nothing running it ends with «Чекаю на тебе».
- Found while using it (Prishch, 2026-12-25): `count_working` stands in `agent-kit.json` and the global rules, but `COUNT_RE` in `plugins/agent-kit/scripts/question_count.py` knows only the old label, so `hooks/question-line.py` sends every such reply back.

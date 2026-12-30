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

## When a custom compact pays off, by our own records

What: an analysis over the store of records that finds the context size and the moment at which a custom compact costs less than going on with the old context, per session kind (a Lead, a talk, a Manager); then the fill limit (0.33 of the window), the move of an idle session and the idle ask get their values from it.
Why: owner, 2026-12-27: «в мене є підозра, що ми надто рано часто робимо компакт, і вигідніше користуватися контекстом біля 200 тисяч токенів із кешу, чим робити компакт на ньому, щоб заново 100 тисяч завантажувалось в кеш».
A first rough sum, not a measurement (weights of `model_weights`, `plans/retro-coverage-data.md`: cache read 0.1, 1h cache write 2.0): 200k -> 100k costs about 200k units to write the new context and saves about 10k per call, so with a warm cache it pays back after about 20 calls, later with the cost of the notes. With a cold cache the old 200k is written again anyway (about 400k against 200k), so there the compact wins at once.
Measure: the real context right after a compact and what it is made of (rules, skill, handoff); calls per session after a compact until the next one or its end; the cost of writing and loading the notes; how often a session comes back to a cold cache; what was read again or lost after a compact. Whether the weekly limit counts cache reads by the same weights is not known: check it first.
Cheapest test: queries over past compacts, no new runs: for each, its cost against what the calls after it saved; the share that never paid back, by size before the compact.
When: after the reset (2026-12-30 16:00), with the token-saving mode in BACKLOG.md.

## Italic for the system lines of a chat

What: the fixed service lines a session writes (helper launched, session launched, still working, no change, the count line and the like) are written in italic, so they stand apart from the reply's own text. Which lines count as system messages is open: ask the owner when the idea is taken up.
Why: owner, 2026-12-27 (session «Discuss: Технічна співбесіда Google», project Job): «додай ідею в DevKit проект, щоб використовувати курсив для системних повідомлень.» Seen that day in the Claude app on his Android phone: a `SendUserFile` caption written as `*text*` shows in italic above the picture, `<u>text</u>` shows the tags as plain text. He said of the italic caption that it «не відразу кидається в очі, хоча видно його», so italic alone may be too weak for a line he must notice.
Cheapest test: write a few such lines in italic in one chat and let the owner read them on the phone.

## A picture goes under the text it belongs to

What: in a reply with pictures the order is text, then its picture (`SendUserFile`), then the last short text with the question and the count line; today the common rules lead to all pictures first and all text after them. Places in agent-kit's `rules.md`: "Answering" ("the answer is the turn's last text message", "a picture replaces the text written just before it in the phone app", the conclusion under a set of pictures) and "Reply style"; the owner leaves it to this project how to implement it properly. In `plugins/dev-kit/claude-facts.md` two entries say the opposite of what was seen and need a re-check: "Text written between tool calls does not show in the phone app chat of a Remote Control session" and "Text before a tool call may show on the phone as one short auto-generated summary line"; also "A `SendUserFile` caption never shows in the phone app" (the caption showed in italic).
Why: owner, 2026-12-27 (a lesson session of the project Job, background session over Remote Control, Claude Code 2.1.358): «взагалі шикарно», «це в рази зручніше читати», «напиши коло DevKit проєкту цю замітку, щоб він її потім організував, як правильно заімплементити»; earlier in the day a picture sent above the text made the next task seem to begin before the verdict on the last one. Seen once on his Android phone (his screenshot, not stored here: the repository is public): the full text above, a grey line «Передано 09.png», the caption, the picture, the last text. The picture's preview in the chat is a square cut from its middle, so the left and right edges of a wide picture are cut off until it is opened. The Job project's own lesson rules already use the new order (`.claude/skills/learning/SKILL.md` step 3, "Pictures").
Cheapest test: in a session he watches on the phone send a text, a picture, a text, a second picture and a last text in one turn; he says whether every text stands in full. (Two pictures with a text between them are not tested yet.)

## A rule question goes alone, the work question in the next message

What: in agent-kit's `rules.md`, "Rule edits" ("A reply that holds both a topic question and a rule-edit proposal has two sections"), replace the two-section reply: when a session has both a rule-edit proposal and a question on the work itself, the reply holds only the rule question(s). The work question goes out in the next message, after the owner has answered the rule one, and takes that answer into account. A work question that was already open is not repeated or counted under the rule question; it is asked again in full right after the rule is settled. Keep in step every other mention of the two-section form: `rules.md` "Questions to the user" (two places), "The count line" and the "Message forms" table; the hooks that check the form or the count line (`hooks/word-caps.py` reads `templates.topic`); and the tests under `tools/tests/` that hold the text (`test_fixes.py`, `test_self_push.py`, `test_title_count.py` were named; a search for the two-section wording found none there). Known cost: one message more each time a rule is proposed.
Why: owner, 2026-12-28 (session «Discuss: Технічна співбесіда Google», project Job): «Давай, коли є в тебе питання про правила і про те, що ми говоримо, то спочатку ти задаєш питання окремо про правила, я його провалю, а наступним кроком ти задаєш вже питання про бізнес-частину, бо там, ймовірно, будуть якісь апдейти, або в правилі будуть якісь апдейти. Тобто я хочу бути сфокусованим на одному домені. Я гадаю, це має апдейтити в CloudDevKit плагін.» His yes to this entry: «Перше окей» (2026-12-28).
Cheapest test: in one session with an open work question have it propose a rule edit; the reply holds only the rule question, and the next one asks the work question in full, with the rule answer taken into account.

## agent-kit: fill an open site's form yourself before handing the step to the user

What: when an answer sits behind a form or a script-loaded list on an open site (no sign-in, nothing submitted, bought or sent), the agent fills it itself: first the page's own data request, else a clean headless browser with an empty profile or the built-in browser. It gives the user the step only after that was tried and failed, and says what was tried. "I could not open it" after a plain text fetch counts as "not tried". `plugins/agent-kit/docs/browsers.md` should name the clean headless browser as an allowed option: it now lists only WebFetch, the built-in browser and the user's Chrome, and a background session has no built-in browser tools.
Why: on 2026-12-30 L: MyLife told the owner to type a postcode into Samsung's service finder; the owner asked why the agent did not do it, and it then worked in a few calls.
Cheapest test: ask a session for the nearest service point on a site whose list loads by script; it should answer with the address.
Owner said (2026-12-30, asked whether to record this rule for agent-kit): «Ок».

## The owner's order «закрийся» is his «так» to close a «Discuss:» session

What: his direct order to close («закрийся») counts as his «так»: the session finishes what is left and sends `ЗАКРИТО` with his words in the same turn, without asking «Це все, що хотів обговорити?», and the Lead, which looks for that «так» in the transcript before it merges and closes, accepts the order as it. Places: `plugins/dev-kit/skills/project-lead/discuss.md`, "The end of the talk" (now "His own words that the talk is done do not skip this: the session finishes, then asks") and "Merge and close a «Discuss:» session"; the `ЗАКРИТО` row of `plugins/dev-kit/messages.md`.
Why: on 2026-12-30, in «Discuss: Навчальна гра» (project Job), he wrote «Закрийся», the session still asked the question, and he answered «Ти бебіл?».
Cheapest test: in a «Discuss:» session with everything built write «закрийся»; it sends `ЗАКРИТО` with no question, and the Lead merges and closes it.
Owner said (2026-12-30, asked whether to record that on «закрийся» the session closes at once, with no question): «Так».

## agent-kit: make the bans on step notes and on mixed topics hold after a first slip

What: both rules exist ("Reply style": no step notes between tool calls; unrelated topics each under their own heading) but did not hold. (1) `plugins/agent-kit/hooks/step-notes.py` reminds a session only with the message right after a slip; once a session has slipped, repeat the short reminder with every later owner message of that context. (2) When one reply answers two unrelated things (for example the owner's question and a rule question about the session's own mistake), the rule-edit question goes under its own heading; the mistake form of "Process mistakes" says a mistake line has no heading, which pulled the other way: say which wins when the reply also answers another topic. A repeated count line must name the topic in the owner's words.
Why: on 2026-12-30 L: MyLife wrote English step notes in a Ukrainian talk, was reminded by the hook, and did it again within the hour; then it mixed a phone repair answer with a rule question about those notes, and the owner wrote that he did not understand what was about what.
Cheapest test: replay that talk's messages with the new reminder and wording and see whether a second note or a reply with mixed topics appears.
Owner said (2026-12-30, asked whether to record that sessions do not show him working notes and do not mix topics): «Так.»

## Call a chat the owner's only when he types in it

What: before a session names another session to the owner as a chat of his (to merge, close, open or write in), it checks where he types himself (`"origin": {"kind": "human"}` messages in the sessions' transcripts, or a ready command that prints it, for example a mark in `dev-kit-sessions others`). A session he never typed in is named as a system session with the words that he need not write there, or not named at all.
Why: on 2026-12-25, in «Interaction: Розробка додавання точок» (project Prishch), he asked to merge his physics chat with his look chat. The session took the background session «M: Вигляд шкіри й прищів» from the list as the look chat and named his real one, «Discuss: Веб-гра про прищі», as a third chat. He answered: «Ні, стоп, подожди, веб-гру це там про графіку. [...] Який ще чат?».
Cheapest test: replay that talk with the new wording; the reply names two chats of his and calls the rest system sessions.
Owner said (2026-12-30, asked whether to record that only a chat he writes in is called his): «Друге Т.» (read as «Друге - так», a dictated message cut short).

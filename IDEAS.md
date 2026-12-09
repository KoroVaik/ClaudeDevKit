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

## Sessions check an owner's off-flow remark for a repeating rule gap

What: when the owner asks, inside a standard flow (a skill run), for something that differs from the flow's default, the session also checks whether the flow's rules would let the same gap happen on the next run and, if so, proposes the rule edit in the same reply. The Lead decides where it lives: the owner's global rules, `docs/process-mistakes.md` or the retro.
Why: Job, 2026-12-07, session «Щоденний збір вакансій і топ», follow-up flow: the owner said «лінку мені кидай» (give the LinkedIn profile link, not a name to search). The session fixed it on the spot and went on, with no check on whether the flow would repeat the gap, and proposed no rule change until he asked "why did you ignore it"; earlier in the same session a similar correction (show all application documents together) did get a rule proposal, so the behaviour is inconsistent. Owner: «зробив це не задумавшись чи повториться проблема в майбутньому». Evidence: `~/.claude/rules-kit/notes.md`, lines dated 2026-12-07 for Job.
Cheapest test: replay the Job follow-up case (the «лінку мені кидай» remark) with the change and see that the reply carries a rule-edit proposal.

## Sessions handle misheard words in the owner's voice messages

What: a session that gets a voice-dictated owner message reads a word that makes no sense as a likely misheard one (e.g. «Хайко» for Haiku) and goes by the sense, asking only when two readings change the outcome.
Why: owner, 2026-12-07 («Discuss: Ретро розбирає розмови з тобою»): «часто голосові неправильно розпізнаються, це також потрібно хендлить, але це не так важливо».
Cheapest test: one past owner voice message with a misheard word, given to a session; it acts on the meant word.

## Retro reviews every kind of talk, not only talks with the owner

What: after the whole-conversation review of the owner's talks (plans/retro-talk.md), the same scoring and improvement search for the talk between sessions, between a session and its helpers, and for how a Lead starts other sessions (where a new session was not needed, and so on); the owner's own talks stay first.
Why: owner, 2026-12-07 («Discuss: Ретро розбирає розмови з тобою»): «треба буде оформити розгляд проблем при спілкуванні між сесіями, при спілкуванні сесій з помічниками, тобто для всіх видів спілкування. Звісно, що найпріоритетніше це те, як сесії спілкуються зі мною. І також треба, як сесія лід ... створює інші сесії, де це надлишкове ... Поки що це додаємо в беклог». Today the sends batch of `rules-kit messages` already marks needless messages between sessions one by one.
Cheapest test: one past Lead day scored by the agreed criteria; a redundant session start is found.

## Tell the owner at once when a sent message is not delivered

What: in plugins/dev-kit/messages.md, "How it is sent", add: "Read the result of every send: when it says the receiver is offline, held, queued or refused, the message has not been delivered. The sender tells the owner at once, in one line, that the receiver is unreachable and what it does about it (waits for the reconnect, resends, or asks the Lead). It gives no «works / ~N min» status for work that has not started. This holds for every kind, ВКАЗІВКА and ВІДПОВІДЬ included."
Why: owner, 2026-12-08 («Discuss: Відгуки в застосунку»): a review session sent ВКАЗІВКА messages to an offline Manager (the tool said "offline, delivery queued"), showed «робить (~20 хв)», and the owner learned of it only by asking: «І це я тільки зараз дізнаюсь, тобто тобі взагалі пофігу». The owner approved the idea («Так»). No rule covers a send that succeeds into a queue; claude-facts.md covers only failed sends.
Cheapest test: replay that session part with the new rule and check the reply names the offline session at once.

## A rule-edit question names where the rule goes

What: in C:/Users/korov/.claude/docs/process-mistakes.md, first bullet ("show each rule edit as one plain line on what will behave differently"), add: "The line also names, in plain words, where the rule will live (the project's rules, a plugin's rules, or the owner's global rules) and who applies it."
Why: owner, 2026-12-08 (Zhratva, «Discuss: Відгуки в застосунку»): asked «А куди його додати? В яке правило?» after a rule-edit question, then «І ще коли просиш чи додати правило, то вказуй, куди воно буде додане, це правило.»; approved («Так»).
Cheapest test: replay that question with the rule and check it names the file's place.

## Lead honours project push kinds and status sections from the profile

- What: `dev-kit:project-lead` lets a project's `.claude/dev-kit.md` `## project-lead` section add its own push kinds (an exception to "only critical items push") and its own status sections built from a project command, and reads that section on every status and every mailbox letter.
- Why: Job, 2026-12-08 («Discuss: Розклад пише Lead», plans/scheduled-to-lead.md): scheduled job runs send «L: Job» a letter «ВАКАНСІЇ ...» per worthy job; the owner wants a push per job and a status section «Гідні вакансії» from `scripts/reviews.py worthy`. Project-lead SKILL.md "Phone push" says nothing else pushes, so the project rule may be ignored.
- Cheapest test: send L: Job a mailbox letter «ВАКАНСІЇ test 2026-12-08» with one job line; the Lead pushes once and its next status shows «Гідні вакансії».

## Every session knows the custom compact and never asks for the built-in /compact

- What: a line in `plugins/dev-kit/base-rules.md` (the base rules every session loads, so Manager, «Discuss:», «Interaction:» and helpers' callers too), or a short pointer there to `project-lead/SKILL.md`: «Claude Code's built-in `/compact` is not used; never suggest it or ask the owner to type it. When the context grows full, offer or run the custom compact («кастомний компакт»): `continue-work-in-another-context save`, then `/clear` and `load` of that handoff (a background session: the Watcher's move or the Lead's refresh).»
- Why: owner, 2026-12-08, Job session «Discuss: Урок техніка»: it asked him to type the built-in /compact; he said «Скажи ліду, що всі агенти повинні знати кастомну команду зкомпактиться. Встроєну ми не юзаєм». Today the rule and the name live only in `plugins/dev-kit/skills/project-lead/SKILL.md:21-25`, with a pointer in `manager/SKILL.md:15` and `pc-kit/rules/hub.md:40`, so sessions that read none of them do not know it. The owner decided the idea; only the wording and the place are open.
- Cheapest test: in a session with a nearly full context, ask "what do we do about the context?" and check it names the custom compact and never `/compact`.

## Session names as their own links in Lead messages

What: in `dev-kit:project-lead` "Message templates" («Статуси сесій»: the name in «», then its link; «Every other Lead message that names a session ... puts the same link right after its name») and in any hook that checks it (`hooks/lead-reply-form.py`), write the session name as the markdown link `[«M: Назва»](<link>)` instead of the bare address after the name.
Why: Job («L: Job»), owner, 2026-12-10: asked «Чи можна замість силок писати гіперсилки?», then «Так» to recording that a session name is itself its claude.ai link. The owner's global rule (`C:/Users/korov/.claude/CLAUDE.md`, «Chat replies», session links) already says so; the Lead template and its hook still ask for the bare address. Not checked yet: that the name-link opens on Claude on the phone.
Cheapest test: send one Lead status with `[«M: Назва»](<link>)` and open it from Claude on the phone; the hook accepts the form.

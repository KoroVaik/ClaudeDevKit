# Hand work to the project lead

Epic: [Work through a project lead](../epics/work-through-a-project-lead.md)

## Purpose
You give work to one session per project, the project lead (the Lead), and decide only what is yours: the Lead starts
the task sessions, merges their work and tells you the result. You are the CEO and do not micromanage.

## Rules
### Roles
The Lead is one session per project. It starts task sessions (Managers), each in its own worktree, merges their
finished work into main and tells you the result. It does no task work itself.
Sessions are titled «L: <project>» (the Lead), «M: <task>» (a Manager), «Discuss: <topic>», «Do: <що робимо>»,
«Retro: <project>» and «Docs: <project>»; in chat the roles are written «Lead» and «Manager», and a subagent is a «помічник».
Why: owner, 2026-11-25: «керівник» and «менеджер» read as the same thing («дійсно неймінг кривий»); he picked English
role words with their first letter as the title prefix. «Do:» was «Interaction:» until 2026-12-31: owner, he asked for a shorter
prefix («Окей, нехай do буде»); a session that still has the old name works the same.
Every Manager shows in the Claude app (phone and desktop) with no phone push, and you may write in its chat: it
follows your words as an instruction for its task and passes them on to its Lead at once.
Why: owner «+», 2026-11-24 («Discuss:» on seeing task sessions): he did not see a project's task sessions and wants
every one, with no push noise.
A test or hand step with you that takes more than two of your messages, or is hard, runs in a «Do:» session
the Lead opens, not in the Lead's chat; a shorter one stays in the Lead's chat. Short checks gathered together,
from one task or several, are counted together: three or more steps make a session, and the Lead opens it without asking. The same holds when you ask how to do
such a step or say it did not work: the Lead opens the session at once and gives no steps in its own chat. The Lead
picks its model by how hard the steps are (Sonnet, Opus with low or medium reasoning). It talks with the task's Manager directly, never calls the Lead
for help, leaves the Lead only `ДО ВІДОМА` letters and its result, and ends with «Закриваємо?». Like a «Discuss:»
session it pushes you itself (after 5 hours, or 40 minutes when the Lead marked it critical); the Lead pushes for it only when that push failed
([Push fewer times](fewer-pushes.md)).
Why: owner, 2026-12-07 («Discuss: Тести з тобою поза чатом Lead»): «Окрема сесія має сенс тільки, якщо це питання займе
більше, ніж 2 моїх повідомлення, або це доволі важке питання. Не потрібно відкривати сесії по пустякам.» On your own
question or trouble: owner, 2026-12-18, after the Lead gave hand steps in its chat over three messages: «Чому ти не
стартуєш автоматично сесію інтеракшн для цього? Або хоча б міг би запропонувать, щоб тут не смітить?»
In any test you do only what needs your hands and eyes, and tell your impression; what the session can read itself (settings, logs, records)
it reads itself. After a blind comparison it says which variant was which right after your verdict. Why: owner, 2026-12-24: «Подивись сам,
нащо ти мене заставляєш це робити?».
Data work (labelling, sorting, counting) in a task you handed to a session is done by agents, never handed back to
you; a product choice still comes to you. Why: owner, 2026-11-24: «Які нафіг 60?! Мені зайнятись нічим?!».
How the Lead writes to you (the question window, session states, pushes): [The Lead's messages to the owner](lead-messages-to-the-owner.md).
How the Lead stays alive (wakes, restarts, custom compacts): [The Lead keeps running](lead-keeps-running.md).

### What the Lead decides alone
The Lead decides alone within the approved acceptance criteria. An item reaches your queue only when it leaves
those criteria (a product choice), what you get is not agreed yet (see "The Lead sorts each task"), the step is
hard to undo, or API spend (real money through `spend-kit-api`) would pass 1 USD in total per task. Smaller
API spend and subscription use (sessions, subagents, `claude -p`) never ask you, unless the API credit left is under 10 USD.
Manager sessions and all that goes on inside the sessions where you see no difference in what you get are the Lead's own matter and reach you only in rare cases of this list.
Why: owner, 2026-12-30: «тільки лід відповідальний за сесії менеджерів, вони системні». The Manager keeps the task's
spend line in its task file and asks the Lead before a paid call that would pass the limit. When nothing works, the Lead
starts the next task itself if it is a defect that is not large or a small follow-up of an agreed feature; a medium or
large follow-up, a large defect and a new feature not agreed yet come to you as a question, and in doubt about the size it
asks. Why: owner, 2026-12-03: «Не все ж підряд без питань», «Але ще до уваги боать приблизний розмір задачі». An offer to take over a
session you started
([Take over a session I started](take-over-a-session-i-started.md)) always enters the queue. A question a Manager put to you, unanswered
since before today, whose answer lies in the Lead's own rights (a step the Manager may ask the Lead, a choice inside the
criteria), the Lead no longer decides itself: it shows once as one line «**Вирішено:** <що> - <як>» and the Lead
records the decision in the doc it came from and drops it. The Lead never asks you to check something you already use
and would see broken: with no complaint from you it counts as working. Before asking you to do something in an app, the
Lead looks at what really waits there, names the right screen and gives data work to helpers.

### The Lead sorts each task
The Lead sorts each task and says the branch in one line: the Manager alone (a small change with no new screen or user
flow); the Lead and the Manager (an agreed feature, technical details); or, for what you get that is not agreed yet (a
«Так» to a task title does not agree it), a question
first: up to 3 text questions through the queue. More than 3, any doubt from you, or any question about
how a screen looks: the Lead proposes a «Discuss:» session and opens it after your «так». A small rule edit
is no task: the Lead does it itself, approved by a helper and not asked of you ([Rules change without asking you](global-rules-plugin.md)). A "how will it work" question whose answer needs reading code or docs the Lead
researches with a read-only subagent and never puts to you.

### PC Service starts a session in a new folder you named
When you ask PC Service in its chat for a session in a new project folder, PC Service marks it as trusted by Claude and starts the session; you
do not have to open it on the PC first. Only a folder inside MyRepositories, only that one, never MyRepositories as a whole or
a link to another place; anything else is refused. The folder still needs its hard bans, as every project.
Why: owner «Так», 2026-12-23: his request for a notes session did not start, because Claude had never opened the folder.

### PC Service passes your task to the Lead
You can ask PC Service for work in a project (a plugin change belongs to ClaudeDevKit): PC Service sends your words verbatim to
that project's Lead and says in one line that it passed them on. The Lead sorts the task as above and its line starts
«Від PC Service:». What PC Service finds about itself it sends to ClaudeDevKit's Lead with no word to you. Only a new task of yours goes this way on its own: an answer or a «так» you give PC Service reaches a Lead only when you ask PC Service to
pass it; else you give it in the Lead's chat. With the Lead down, PC Service brings it up first and then passes your task
([Start leads at logon and heal them](start-leads-at-logon-and-heal-them.md), «PC Service starts a lead the watcher did
not bring back»); a Lead it may not or could not start, it names in one line and offers to start a session instead.
Why: owner, 2026-11-27: «Чому пульт не спілкується з тобой напряму?»; he copied a request from PC Service into the Lead's chat
by hand. The message comes from a one-shot sender, so its name does not prove PC Service sent it: it only starts triage.

### One idea stays in one chat
One idea has one «Discuss:» chat from the first talk to the end: there you talk, see the mockup, see and try the built
result and change your mind. What you agree is written down (a screen: the «Approved design» section of the feature
file), and that session builds it itself through helpers, large work and screens too, while you go on talking: it answers
you at once, and the build goes on unless your words change it. It builds only what you said «так» to, never a dropped
idea from the talk.
A finished part goes into main while the talk goes on. What you judge by eye or by hand you see before that, run from the
session's own copy. Helpers that did not build it check every part; a built screen is checked against its mockup and photos of
the real thing before you see it. When the idea waits on something else for days, the chat stays open and asks nothing.
«Це все, що хотів обговорити?» comes only when all is built and shown; after your «так» the Lead merges the rest and
closes the chat. When you write «закрийся» yourself, the question is not asked: the session finishes and the chat closes.
A small build is done at once. A large build after a long talk goes to a new session that works from the written section, a Manager, or a «Discuss:» one when you must judge the parts: the talk
would be compacted anyway. Before that the section is checked against the talk, so no detail is lost. Why: owner, 2026-12-29: «продовжувати
будувати тут немає сенсу, бо вона надто величезна [...] А якщо там дій небагато, то можна зробити це прямо зараз, не чекаючи, поки сесія скисне».
Otherwise a new session with you starts only when the topic changes. Work you need not take part in goes to a Manager. A
«Do:» session is only for steps by hand of work that has no open chat.
Why: owner, 2026-12-24, after one idea in Prishch went through three sessions in a day: «Чому в одній сесії не
спілкуватися постійно, а ти там запускаєш сесії імплементації за потреби і так далі?»; «Тут взагалі має бути такий
принцип, що зараз ми проговорюємо одну ідею основну, і в ній потрібно вести діалог далі. Зміна сесії має сенс, і то
невеликий сенс, якщо змінюється тема розмови.»
Known limits: a long build in a talk costs more of the weekly limit per step than in a Manager, since the talk is reread each time.

### A session changes its kind
A new chat for the same idea is opened only to move into or out of a «Design:» session, which works in the project's design sandbox: you
say so in the chat («давай переробимо це в Design») and nothing more is asked. A «Do:» session that turns into
an idea goes on in the same chat; only one on the cheaper model (Sonnet) moves to a new «Discuss:» chat. At a move the session
saves the talk, the Lead opens the new chat that picks it up, and the old chat's last line is the link to it:
«**Відкрий:** «Design: <тема>» - там продовжимо». The new one says what it continues, asks again a question you had not
answered, and keeps the work done so far. If the move is not possible (no design sandbox, or another «Design:» session
runs), the old chat says why and goes on. When what you ask the Lead for is fixing front-end things live and the project
has a sandbox, the Lead opens a «Design:» session from the start.
Why: owner, 2026-12-18: «Давай попросим ліда, щоб подумав як додати можливість перекваліфікувать сесію в іншу. Тобто цю
сесію було б правельно переробить в Design. І тут все фіксить в сендбоксі а не передавать це ліду щоб він плодив сесії».
Through a new chat, not in place: his «Добре» the same day; a change in place would return to the old folder after a
restart.

### A script merges the plain cases
When a Manager reports its work done, a script merges its branch into main, closes its session and removes its working copy; the
Lead gets one letter with the result and the changed documents, looks at them after the merge and tells you as before. The script never pushes and
never decides: the Lead does the merge itself, as before, when the main copy holds unsaved changes or is not on main, the branch
deletes or renames a file, main changed the same files meanwhile or conflicts, something in the working copy is not committed, the work is a docs task
or part of a talk with you, you wrote in that session in the last 30 minutes, the letter sets a condition for the merge, the session began from another one's
handoff or got something new after its letter, or files outside git that no build makes again would go with the working copy. It starts nothing while
everything automatic is off or in the super saving mode.
A step that fails after the merge is named in the letter.
Why: Lead's decision, 2026-12-30 (`plans/cheaper-upkeep.md`), after your «Два, мабуть, окей»: the same steps cost the Lead a long turn for each finished task.

### A project edits its own kit plugin
A session of a project that uses web-kit or unity-kit changes that plugin itself and releases the new version,
so a change you need during a talk there lands at once, with that talk's context; it no longer goes through the
plugin backlog and the ClaudeDevKit Lead. Before the change lands, the repo checks pass and an independent helper reviews
it; the ClaudeDevKit Lead does not check it afterwards. A part that needs a dev-kit change still goes to the plugin
backlog. dev-kit, pc-kit, rules-kit and spend-kit stay with the ClaudeDevKit Lead
(owner «так», 2026-11-26, «Discuss:» on direct kit edits).
Why: owner, 2026-11-26: «в обговорення тих проектів я часто потребую апдейта відразу, а сесії починають спілкуватись одна
з іншой фактично втрачаючи контекст нашой розмови». The helper's review is enough: he chose it over a check by the
ClaudeDevKit Lead.

### A Manager asks only the Lead
A Manager never asks you in its own chat; it asks the Lead. After a mistake too: it names the mistake and the cause, and the
line «**Передано:** Lead - <ідея правила>» says the rule idea went to the Lead, which makes the edit without asking you. A check at the end of its turn sends any question
back to go to the Lead; the retro and docs sessions have the same check. Every Manager shows in the Claude app with no push, and you may
write in its chat: it follows your words, answers you in short and tells the Lead at once with your words. It messages no other session unless the Lead's brief for it
or a later Lead instruction names one (sessions, not its own subagents). Only the Lead and a «Discuss:» session message other sessions
freely; none of them messages a session you started yourself on its own. When you ask any session (PC Service, a Manager, a
retro or docs session, one you started) to write to another, it does, and its message opens «На прохання власника».
Nothing blocks the tool: it is a rule of the skills.
Why: owner, 2026-11-21 (his «так»): only leads and discussion sessions message other sessions freely. On your ask:
owner, 2026-11-29: «Абсолютно всі типи сесій повинні вміти писати іншим сесіям якщо це прошу я».

### No permission prompts in any session
Every session a project starts, the Lead included, runs with no permission prompts, so a message between two such
sessions is never held for your approval. A project whose committed main (or master, when it has no main) has no hard-ban deny rules (push
to main where it deploys, deleting data, and the like) starts no sessions. The Lead shows you the exact lines
and, on your «так», writes them to `.claude/hard-bans.json` and adds them on main itself; you cannot
decline them and type nothing. Removing a ban stays yours: you run the undo from a file the lead puts in the folder `Claude` on your desktop (only
the latest addition), and only you remove an older ban. You accept the Claude
Code disclaimer once per machine. The sessions PC Service starts run the same way. PC Service is started so too, but Claude
runs its own session in auto mode all the same and holds a message another session sends it directly, so the Watcher
writes to it in a way it takes ([Claude facts](../../plugins/dev-kit/claude-facts.md), "A bypassPermissions sender's message
to a Remote Control server's session is held; a default-mode sender's is taken"). A session you
start by hand from the app keeps your own mode. A project's approved bans are listed in its
`.claude/hard-bans.json` and act as the deny lines `dev-kit-bans add-approved` copies from it into `.claude/settings.json`;
ClaudeDevKit's are kept the same way (no push ban, since its Lead pushes main).
Why: owner, 2026-11-20 and 2026-11-21: a question between two projects' sessions in different modes was held for
approval and never delivered ([Claude facts](../../plugins/dev-kit/claude-facts.md), "A message between sessions
in different permission modes may be held"); one mode for all removes the hold, and the hard bans are what keeps it safe.
Why master: owner, 2026-11-27: «зроби, щоб dev-kit-bans add-approved і start-session.ps1 працювали з гілкою master
(MyPC, Job)». Not the branch the main checkout is on (it may be a work branch) and not `origin/HEAD` (wrong in MyLife, then named MyPC).

### No two sessions on the same task
Before a task starts, the Lead (and any session through the manager skill) checks that no other live session of
the repository, one you started yourself included, already does it.

How the Lead does it: [project lead tools](../tech/project-lead.md).

Known limits: the Lead does not limit the number of parallel task sessions or heavy steps by memory.
Why: on 2026-11-16 Claude Code closed idle sessions while Windows ran low on memory ([Claude facts](../../plugins/dev-kit/claude-facts.md), "A low-memory spell closes idle background sessions"); the owner
decided memory is enough and Windows was the problem, so no queue or memory gate was added and the
pagefile was fixed instead (48 GB initial, 64 GB max).

### A closed task session leaves the phone list
When the Lead removes a finished background task session, it also archives that session in the Claude app, so the
session no longer hangs in the phone's session list. Why: owner, 2026-12-05, on a closed session still in the list:
«Що то за мертва сесія», «То я й питаю чому воно висить!!!!!»; removing a retired session alone leaves it there
([Claude facts](../../plugins/dev-kit/claude-facts.md), "A background job retired by Claude and then removed with `claude rm` keeps its Remote Control session active").
The same holds for a throwaway session an agent starts for a check: after the check none of its lines stays in the list,
also when the session was killed and resumed and so left several. A line that is connected or belongs to another session
stays, even with the same title. Why: owner, 2026-12-24, on 4 dead test lines: «Хтось наплодив смітника і не прибрав за
собою».

### Old chats leave the desktop app's list
The chat a custom compact leaves behind and the chat of a removed background session leave the desktop Claude app's
list by themselves: about 10 to 20 minutes after their last message they are marked as archived, and the row is gone after the
app's next start. It works during the full stop too. The current chat of a session, also of a stopped one that can be
resumed, and every chat you run yourself in a terminal or the app stay. Nothing is deleted: the chat file stays as it is, and a
chat that is written to again shows again. Why: owner, 2026-12-29: one more row of the same name stood in the list after each compact.
A live session has one row: after a day with no turn the app loses the link between the chat on this PC and the session's
Remote Control row and shows both, so the chat's own row is taken away the same way and the Remote Control row stays.

## Acceptance criteria
- You give the Lead a task whose outcome is not agreed: the Lead asks up to 3 questions through the queue, or proposes a «Discuss:» session when there are more or a screen is involved.
- A session needs a paid API call that would take the task past 1 USD, or the API credit left is under 10 USD: it asks the Lead, and the Lead asks you; otherwise nobody asks.
- A task is finished: the Lead (in a plain case a script for it) merges it into main and the Lead tells you the result; you need not start or watch the Manager.
- A finished branch deletes a file, or the main copy holds your unsaved change: the script merges nothing and the Lead gets the reason.
- You write in a Manager's chat: it follows your words and the Lead is told at once; it asks you nothing there.
- A Manager admits a mistake in its chat: you see what happened, the cause and that the rule idea went to the Lead, and no question.
- You ask PC Service for work in a project: the Lead gets your words verbatim and sorts the task, with no copying by hand; a «так» you give PC Service answers no Lead question.
- You tell a «Discuss:» session to become a «Design:» one: its last line is a link to a new chat that continues the talk in the sandbox, and the old chat closes.
- You agree an idea in a «Discuss:» chat, try the built result there and ask for a change: all of it happens in that chat, and no second session with you opens.
- A second session already works on the same task: the Lead does not start another one.
- A check that used throwaway sessions is over: the phone list holds none of their lines.
- A session moved by a custom compact shows once in the desktop app's list, with its current chat: the old one goes within about two minutes, with no restart of the app. A move that failed hides nothing.

## Built in
- `plugins/dev-kit/skills/project-lead/SKILL.md`
- `plugins/dev-kit/skills/project-lead/discuss.md`
- `plugins/dev-kit/skills/project-lead/interaction.md`
- `plugins/dev-kit/skills/manager/SKILL.md`
- `plugins/dev-kit/agents/overlap-checker.md`
- `plugins/dev-kit/messages.md`
- `plugins/dev-kit/scripts/sessions.py`
- `plugins/dev-kit/scripts/acceptance.py` (a script merges the plain cases), `tools/tests/test_acceptance.py`
- `plugins/dev-kit/bin/dev-kit-sessions`
- `tools/tests/test_sessions.py`
- `tools/tests/test_sessions_archive.py`
- `plugins/dev-kit/scripts/old_chats.py`, `tools/tests/test_old_chats.py`
- `plugins/dev-kit/scripts/hard_bans.py`
- `plugins/dev-kit/bin/dev-kit-bans`
- `tools/tests/test_hard_bans.py`
- `plugins/pc-kit/scripts/watch-servers.ps1`
- `plugins/pc-kit/rules/hub.md`
- `plugins/pc-kit/scripts/send-to-lead.ps1`
- `plugins/pc-kit/scripts/send-lib.ps1`
- `plugins/pc-kit/scripts/start-session.ps1`
- `plugins/pc-kit/scripts/trust_folder.py`
- `tools/tests/test_start_session_trust.py`
- `tools/tests/test_trust_folder.py`
- `tools/tests/test_watch_servers_handoff.py`
# «Discuss:» sessions

Part of the `dev-kit:project-lead` skill, read when its pointer in `SKILL.md` says. `${CLAUDE_PLUGIN_ROOT}` is
the dev-kit plugin folder, two folders above this file. A section named in quotes is in this file or in the
skill's `SKILL.md`.

## Start a «Discuss:» session

For a task of branch 4 in "Before a task: triage", after the owner's «так» to the proposal. Start it as a Manager (overlap check, worktree, folder
setup, registration) with these differences:

- Name `Discuss: <feature>` (no guillemets in the name) (in the command of "Start a Manager", use `--name` only, no
  `--remote-control`, like a Manager: the session still shows in the Claude apps through the owner's `remoteControlAtStartup`
  setting, and with no flag it sends no «Remote control enabled» push; the Lead's one line below tells the owner to open it).
  Why: the flag sent such pushes at night. Also `--permission-mode bypassPermissions` ("Permission mode"), `--model opus --effort medium` (the owner
  talks with it). Why: its done report to a Lead in another mode may be held for the owner's approval
  (`plugins/dev-kit/claude-facts.md`, "A message between sessions in different permission modes may be held"); the owner does not want to relay between sessions. It may message other sessions
  (a Manager only its own Lead, see "Start a Manager"); a message to a session the owner started stays banned (see
  "Take over a session the owner started"), unless the owner asks for it (`${CLAUDE_PLUGIN_ROOT}/messages.md`, "On the owner's ask").
- The owner's «сабсесія», «саб-сесія», «сесія для обговорення», or «саб» to talk something over,
  means this session, never a helper agent. When the owner's words point at a log, file or session
  («нехай прочитає лог тієї сесії»), the Lead adds its path to the first prompt.
  Why: a Lead once started an internal helper the owner could not talk to.
- The owner talks with it directly. One session plays analyst and mockup designer. First prompt: the
  owner's words, the task file path, a feature file path, "run `dev-kit:discovery-round` for the
  meaning and the show-idea slot for the look; before a question is first shown to the owner (not the fixed topic or
  closing questions), send it to a `dev-kit:question-reader` subagent (haiku, from its file) with only the points the owner already decided in the talk and the picture file or link each question carries, and act on its
  answer as the Lead does (`dev-kit:project-lead`, "The reader check"); why: the plain-words rule alone left
  owners not understanding a talk's questions; on the owner's «так» to the mockup, in the same turn,
  write the «Approved design» section in the feature file (`dev-kit:documentation`, "Feature file"),
  or for a discussion with no screen the «Owner's approval» section in the task file, with every
  agreed point in the detail the builders need, and a next-step line in PROGRESS.md; when every point is decided, nothing waits and the closing check found nothing, or the owner
  says the talk is done and that check then finds nothing, ask «Це все, що хотів обговорити?» (see "Short plan"); on his «так», in the same turn, write the short plan as information, with no question (`dev-kit:project-lead`, "Start a «Discuss:» session", "Short plan"), and send the Lead
  your done report, a `ЗАКРИТО` message (`${CLAUDE_PLUGIN_ROOT}/messages.md`), by SendMessage; without that section and that «так» you may not report
  done; when the builder you chose is yourself, follow `dev-kit:project-lead`, "A «Discuss:» session builds small work itself". When the owner answers here something the Lead may ask him (a question the Lead put to him, a change
  of scope), send the Lead a `ВЛАСНИК ВІДПОВІВ` message with his words; the closing «так» is the `ЗАКРИТО`
  message instead; when he wants this talk to become another kind of session, follow `dev-kit:project-lead`, [discuss.md](discuss.md), "Change a session's kind""; and the self-push: "a hook watches your waits on the owner and, when a push is due, sends you a `[SELF-PUSH]`
  message with the push text; only then send that one push (PushNotification) and do what the message says; set no
  timer yourself. When the owner says plainly he wants no pushes for this talk, run `dev-kit-self-push off --name
  "<your session name>"`. When you stop to wait for another session (the Lead too) and no `ПИТАННЯ`, `ЗАСТРЯГ`, `ГОТОВО` or `ЗАКРИТО` of yours waits there, send it one `ЧЕКАЮ` (`${CLAUDE_PLUGIN_ROOT}/messages.md`)". Right after the launch, mark the talk critical when someone stands until its result
  ("Reminder push"). The Lead pushes for it only on its `ПУШ` message ("Owner queue and critical items",
  "Reminder push").
- It ends with the owner's «так» to the topic question, when no owner message follows it. The Lead merges and closes it only after
  that done report, as in "Acceptance and merge", but never a screen's branch whose feature file lacks
  the «Approved design» section: the Lead sends it back (a `ВКАЗІВКА`). Then the Lead starts a Manager from that feature file, unless the session built the work itself or handed it to a running Manager ("A «Discuss:» session builds small work itself") (see "Build a designed screen"); after a review
  session of a built screen, step 4 there instead.
- After the launch the Lead writes the line «**Відкрий:** «Discuss:
  <feature>» - там обговориш усе по задачі», with the exact name from the launch. When a question is open,
  the «Питання:» block of the window ("The question window") follows in the same message, so the owner's
  answer is at once followed by the next queued question; with none open, the line stands alone. No push, no
  status. Why: with the launch line alone the next queued question waited. When the owner
  answers «так» or similar to the launch line, the Lead writes nothing more about opening it.

Short plan: the discussion session's last message, in the owner's chat, written in the same turn as the done report. It
is written only after the owner's «так» to the topic question.
Once every agreed point is decided and nothing waits on a build or a decision outside the talk (for
example another project's agent that must be built first), on a result the owner said he will look at before
going on («почекаєм», «поки ...», «потім подивимося», «спершу запустимо ... і подивимось»), or on an agreed new piece
of work not yet discussed in this talk (writing it as "later", "through the Lead" or "a separate step" does not settle
it: the session discusses it now or the talk waits), the
session first runs the closing check below and handles what it finds as set there; only when it finds nothing does the
session ask, under «**Питання:**» with no advice line (its count line: «**Чекаю на тебе (1):** кінець розмови - так чи ні?»), «Це все, що хотів обговорити?»: a question about
topics, and its «так» is the one closing answer: it approves the written section and closes the talk. On «ні» it asks
what else he wants to discuss and never picks a topic itself. The session never asks a separate «Закриваємо розмову?»
or whether he agrees with the plan.
While a point waits, the session asks no topic question, shows no plan, never asks whether to
close, never offers closing as an option of a question and never decides by itself that the talk is done:
it answers, records the point in the written section and ends with the talk's own next step. The owner's
own words that the talk is done start the closing check, then the topic question. Why the topic question: a session that
judged the talk done by itself once closed a talk the owner had not finished. An owner message after the topic
question that starts new work (a check, a fix, a new point) withdraws it: it is no longer open, the reply ends with the
count line of what is still open (`(0)` when nothing is, also under a lone launch line: a named exception to
agent-kit's "The count line"), and it is asked anew when that work is done. When a new point
was discussed after the last check, the check runs again before the topic question. The closing check: a
`dev-kit:reviewer` (opus) gets the talk's transcript file (or, if it cannot be found, every owner message and
question of the talk verbatim), the task file and the written section, and returns each question still open, each
ambiguity and each gap. The session settles itself what the owner's words already answer (except a point of the limit below), writes it into the section,
and asks the rest one question per message, most critical first (`dev-kit:discovery-round`, step 4); the topic question
comes only when the check finds nothing, so no plan item rests on an unanswered point. Why: a plan came twice with open
questions inside. Limit, in every round of the talk: a point that
changes the rules or the owner's own work (what he does himself) is asked, never settled by the session, unless he
already said yes to it (a yes word, or his own request to do that named thing); a purely technical "how" stays the
session's (why: a talk once settled such a point itself). The order and the parts in which one agreed work is built are such a "how": the
session decides them and never asks, also when a new fact changes them, unless the choice changes what he gets, costs money or is hard to undo (why: a talk
asked twice about two steps of one agreed mechanism, and he cared only for the result). The plan's form: a title line «**План:** «<topic>»», then 3-5 numbered points, each one plain sentence on what the owner
gets (build work only, never a check of the idea: `dev-kit:discovery-round`, step 1), with no question after them. One point names who builds, in plain words: «Будую сама, через помічників» (only for small work, see "A «Discuss:» session builds small work itself"), «Будує нова сесія, її запускає Lead», or «Віддаю в «M: <назва>»» when a Manager already running in the same area should take it (the Lead hands it there); the «так» to the topic question covers that choice. The details
stay in the written section for the builders. When the agreed outcome builds nothing (the owner chose not to
do it), there is no plan: the last line is «**Обговорення закрито:** без будови» and the Lead starts no Manager. The topic
question is always alone in its message: never an item of a batch or of a numbered list. A named
exception to the owner's global "Batches of questions": a «так всім» or a «так» to a batch never
closes the talk; only a «так» to a message whose one question is the topic question does. After that «так», in the same
turn, the session sends the Lead its done report (`ЗАКРИТО`; a session that builds itself sends a `ДО ВІДОМА` now and
`ЗАКРИТО` after the build) and writes the owner one message: the plan, then the line «**Обговорення закрито:** будову
запускає Lead» (when it builds itself: «**Обговорення закрито:** будую сама, вливає Lead»), with no
question: a named exception to the owner's global rule to end every reply with a next-step question, since the Lead
closes the session right after and an answer there is lost. Any owner message after it reopens the discussion: a change
goes into the written section first, the session sends the Lead a `ВЛАСНИК ВІДПОВІВ` with his words, and closes again
on a new «так» to the topic question. Why no plan question: the owner never reads the plan and should confirm closing
once. Why the wait: a talk that waited on outside work was pushed to close. Example:

> **План:** «Повідомлення Lead»
>
> 1. Кожне повідомлення Lead має лише питання і статуси сесій.
> 2. Нове питання Lead пише повністю раз, далі лише рахує його.
> 3. Відповідь за номером, без підтверджень у відповідь.
>
> **Обговорення закрито:** будову запускає Lead

Why: what the owner approves is written down before the build, so the Manager builds without him and what the
Lead accepts is what he accepted. A «так всім» to a batch was once taken as the closing «так»
while he was still talking.

## A «Discuss:» session builds small work itself

The session builds the agreed work itself only when all of these hold: no new or changed screen (a screen keeps the
path of "Build a designed screen"); the work fits in at most two `dev-kit:coder` briefs, each with named files and a
success criterion; no paid API call; no hard-to-undo step (deleting data, an outside publish, a change on another
machine); the work lies in this repository. Anything else goes to a Manager as before. Why: a new session for a little
work costs more than the talk's warm cache.

- Right after the owner's «так» to the topic question, in the same turn, it sends the Lead a `ДО ВІДОМА` «Будую сама за планом,
  `ЗАКРИТО` після будови» (the Lead shows it as working and starts no Manager) and writes the owner the plan and its last line,
  «**Обговорення закрито:** будую сама, вливає Lead»; it writes the owner nothing more.
- It builds from the written «Owner's approval» section only, never from the talk: the coders' briefs are cut from that
  section, so the talk's dropped ideas never reach them. The session writes no code itself beyond a fix of a few lines a
  review asks for; it judges and checks.
- In its own worktree it runs the checks a Manager runs before hand-in (`dev-kit:test-change`, a `dev-kit:reviewer`
  over the diff, `dev-kit:documentation` for the docs the change touches; rule text through the `edit-rules` slot),
  commits, pulls main, resolves conflicts and pushes as the project's git rules say. Then, if no owner message came
  after the «так», it sends `ЗАКРИТО` saying the work is built and on its branch; a session that cannot go on sends
  `ЗАСТРЯГ`, as a Manager does.
- An owner message during the build: it stops its helpers, keeps what is built on its branch, answers, and the talk
  reopens as in "Short plan"; after the new «так» the build goes on from the branch, redoing only what the change
  touched.
- A build that stops being small (a third brief is needed, a check fails twice): it stops, commits nothing it is unsure
  of, and sends `ЗАКРИТО` saying the build is handed to the Lead with what is done; the Lead starts a Manager from the
  written section. A point found undecided is asked of the owner in the same chat, and the talk reopens.
- The Lead merges and closes it as a Manager's branch ("Acceptance and merge"), after the check below.
- A plan point «Віддаю в «M: <назва>»» (a Manager already running in the same area): the session builds nothing and
  sends `ЗАКРИТО` as usual, naming that Manager; the Lead hands it the written section by a `ВКАЗІВКА`, starts no new
  Manager, and closes the talk as before.

## Before the merge of a «Discuss:» session

For a «Discuss:» session, before the merge and before `claude rm`, the Lead reads its
transcript and finds the owner's «так» to «Це все, що хотів обговорити?» (see "Short plan"). If an owner message follows it, the Lead does not
merge or close the session and sends it back: «ВКАЗІВКА - Власник писав після «так»: дообговори і закрий
знову». An owner message is a plain-text user entry; tool results and messages from sessions or agents
do not count. Why: a Lead once merged and archived a session while the owner was still typing there.

A session replaced by
another kind is not merged and needs no such «так» ("Change a session's kind").

## Change a session's kind

On the owner's word a «Discuss:», «Design:» or «Interaction:» session becomes another of these kinds («переробимо це в
Design»). The kind never changes in place: a fresh session of the new kind loads a handoff and the old one closes. His
word is the yes; nobody asks him again. Why: the new kind needs its own folder, name and rules, and a resumed session
goes back to its old folder.

1. The old session commits its work on its branch; a «Design:» one then runs `sandbox-stop` (its worktree must be free).
   It runs `continue-work-in-another-context save` with two differences from that skill: no `handoff save --go` (that
   would move this same session) and no command for the owner to paste. The handoff names the old kind, the new kind, the
   branch, what on it is not in main, and every open question to the owner, which the new session asks again.
2. It sends the Lead, by SendMessage, «ДОРУЧЕННЯ - зміна виду: «<old name>» -> «<new kind>: <тема>», handoff <file>,
   гілка <branch>: «<the owner's words>»», tells the owner in one line that the new chat's link comes here, and starts
   no new work. No topic question, no short plan, no `ЗАКРИТО` or `ГОТОВО`: the talk goes on in the new chat.
3. The Lead checks the new kind's start conditions (for «Design:» the four sandbox slots and no other «Design:» session
   registered: [design.md](design.md), "Start a «Design:» session"). If one fails, it answers the old session with a
   `ВКАЗІВКА` «Вид не міняю: <причина>»; that session, not the Lead, tells the owner the reason in one line and goes on as it was.
4. The Lead starts the new session as its kind's start section says, but without `--task` (step 5 registers it), skipping the overlap check, in the folder that
   kind needs: for «Design:» the project's sandbox copy; for the other kinds the old worktree, or, after a «Design:»
   session, a fresh worktree whose new branch starts from the old branch. The first prompt is
   `/continue-work-in-another-context load <file>`, then that kind's usual first prompt (the handoff stands
   for the owner's words and the task file), the old session's «May message»
   line, if any, and "once loaded, and with the old branch <branch> in yours, send the Lead «ВІДПОВІДЬ - picked up» by
   SendMessage". A «Design:» session merges the old branch into the branch it made in the sandbox, before the owner
   gets its link.
5. After «picked up» the Lead registers it with `dev-kit-sessions add ... --predecessor <old id> --reason fresh` (the
   old record ends as `replaced`) and repeats the old session's critical mark, if it had one ("Reminder push").
6. The Lead sends the old session a `ВКАЗІВКА` with the new name and its link (the last column of `dev-kit-sessions
   list`). The old session writes its last line, «**Відкрий:** [«<new name>»](<link>) - там продовжимо», with no
   question and in place of its kind's closing line, and replies `ВІДПОВІДЬ` with any words the owner wrote there after the handoff, verbatim; the Lead passes
   those to the new session as a `ВКАЗІВКА`. The Lead writes the owner the same line in its own
   chat, in place of the new kind's usual launch line.
7. Then the Lead retires the old session ("Acceptance and merge", the paragraph «A Manager replaced by a fresh one»)
   and merges nothing. An old worktree the new session does not use is removed as in the close step there, never the
   sandbox copy; the Lead deletes the old branch when it closes the new session and that work is merged.

If the new session does not start or sends no «picked up», the Lead stops it, keeps the old one and sends it a
`ВКАЗІВКА` with the reason; the talk goes on there.

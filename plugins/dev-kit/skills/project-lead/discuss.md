# «Discuss:» sessions

Part of the `dev-kit:project-lead` skill, read when its pointer in `SKILL.md` says. `${CLAUDE_PLUGIN_ROOT}` is
the dev-kit plugin folder, two folders above this file. A section named in quotes is in this file or in the
skill's `SKILL.md`.

One idea has one chat with the owner: in a «Discuss:» session he talks, sees the mockup, the built result and its fixes,
checks it by hand and changes his mind, until the idea is done. The session builds the agreed work itself through
helpers. A new session with him starts only when the topic changes, or for a large build after a long talk ("Build in the talk", «Where»). Why: one idea once went through three sessions in a
day, and his decisions passed between them by letters.

## Start a «Discuss:» session

For a task of branch 4 in "Before a task: triage", after the owner's «так» to the proposal (none needed for an approved screen whose talk is closed: [designed-screen.md](designed-screen.md)). Start it as a Manager (overlap check, worktree, folder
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
- First prompt: the owner's words, the task file path, a feature file path, the Lead's session name, and "read
  `${CLAUDE_PLUGIN_ROOT}/skills/project-lead/discuss.md` and follow it from "The talk" on".
- Right after the launch, mark the talk critical when someone stands until its result
  ("Reminder push"). The Lead pushes for it only on its `ПУШ` message ("Owner queue and critical items",
  "Reminder push").
- After the launch the Lead writes the line «**Відкрий:** «Discuss:
  <feature>» - там обговориш усе по задачі», with the exact name from the launch. When a question is open,
  the window ("The question window") follows in the same message, so the owner's
  answer is at once followed by the next queued question; with none open and no «Зроби» step, the line stands alone (the session title reads a lone line as no open question). No push, no
  status. Why: with the launch line alone the next queued question waited. When the owner
  answers «так» or similar to the launch line, the Lead writes nothing more about opening it.

## The talk

- Run `dev-kit:discovery-round` for the meaning and the show-idea slot for the look.
- Before a question is first shown to the owner (not the fixed topic question), send it to a `dev-kit:question-reader`
  subagent (haiku, from its file) with only the points he already decided in the talk and the picture files or links each
  question carries, each marked as the look now or the proposed one, and act on its answer as the Lead does ("The reader check"). Why: the plain-words rule alone left
  owners not understanding a talk's questions.
- On his «так» to a mockup, in the same turn, write the «Approved design» section in the feature file
  (`dev-kit:documentation`, "Feature file"); every other agreed point goes into the «Owner's approval» section of the task
  file, in the detail the builders need. Below both are "the written section". Keep a next-step line in PROGRESS.md.
- A point that changes the owner's own work (what he does himself) is asked, never settled by the session,
  unless he already said yes to it (a yes word, his own request to do that named thing, or his flat statement of how the agents must work); a change of the agents' rules goes to the approver (agent-kit's "Rule edits"), and a purely technical "how" stays
  the session's (why: a talk once settled such a point itself). The order and the parts in which agreed work is built are
  such a "how": never ask them, also when a new fact changes them, unless the choice changes what he gets, costs money or
  is hard to undo (why: he cares only for the result).
- What a Manager asks its Lead ("Ask-the-Lead list") the session decides itself inside the agreed points, except
  loosening a validation or safety guard (a `ПИТАННЯ` to the Lead: the builder never approves that itself); money over the
  threshold, a hard-to-undo step and a product choice it asks him, in this chat.
- When he answers here something the Lead may ask him (a question the Lead put to him, a change of scope), send the Lead
  a `ВЛАСНИК ВІДПОВІВ` message with his words.
- Hand steps on this idea (a test, a try of the result, a push test) are done here, in the format of "Push test with the
  owner" or agent-kit's request-to-act form, never in a new session; what he does and what you read yourself: [interaction.md](interaction.md), "What the owner does himself".
- Self-push: a hook watches your waits on the owner and, when a push is due, sends you a `[SELF-PUSH]` message with the
  push text; only then send that one push (PushNotification) and do what the message says; set no timer yourself. When he
  says plainly he wants no pushes for this talk, run `dev-kit-self-push off --name "<your session name>"`.
- Before a new look of chat text is shown to him, the session looks, through a helper, at his phone screenshots of the chat (none at hand: ask him for
  one) and checks that each line of it fits that screen. Why: a look chosen without them did not fit. The new look is shown on a recent real reply (the Lead's or another session's), short, as a pair «Було» / «Стало».
  Why: on a made-up sample he cannot see whether it got better.
- When you stand waiting on him, a question to him is open: at a step in the middle «**<Тема>:** <що готове і де подивитися>. Так добре?»,
  at the end the one of "The end of the talk". A reply that asks nothing says that nothing waits on him, and no push comes. So a talk
  that only writes down what he says (a notebook of ideas) asks nothing after a record. Why: owner, 2026-12-27: a number with no
  question behind it cannot be answered away.
- Waiting on something outside the talk (another session or project, a result that comes in days): when no `ПИТАННЯ`,
  `ЗАСТРЯГ`, `ГОТОВО` or `ЗАКРИТО` of yours waits there, send the Lead one `ЧЕКАЮ` that names in «»
  the session it waits for, if any (`${CLAUDE_PLUGIN_ROOT}/messages.md`), and stand still. The talk stays open: no closing, no question about it,
  no second session for the rest.

## Build in the talk

The session builds the agreed work itself, of any size, screens included, through `dev-kit:coder` helpers in the
background; it writes no code itself beyond a fix of a few lines. Why: a second session for the build cost the talk's
context and turned his decisions into letters. The one exception is the next point.

- **Where.** Before the first build and before each later large part run `dev-kit-sessions fill --self`. Small work (a few edits, one helper) is built here at once, never put off:
  the chat's cache goes cold after an hour. Large work (several helpers or parts) in a chat that is OVER the limit, or will be before the build ends, goes to
  a new session, since this chat would be compacted anyway (a `FILL self` line that comes with such a build not started yet: hand it over first, its section check still runs, then move
  only if the talk goes on):
  1. Bring the written section to the state of a handoff: his words, each decision with its reason, what was dropped, the files and facts found, what the
     builder decides. The section check (below) reads it against the talk; nothing may live only in this chat. Commit it and hand it in as a
     part ("Merge of a part"): the new session starts from main.
  2. Hand it to the Lead as a `ДОРУЧЕННЯ` with the section's path: the Lead starts a Manager (`M: <what is built>`), since the talk is over; its rare questions go through the
     Lead. Only when he must judge or try parts himself, name a «Discuss:» session there instead. When the build must wait (the weekly limit), put the item with
     that path and the session's kind in `BACKLOG.md`: the Lead starts it when its time comes, with no new «так».
  3. Tell him in one line where it is built, and go on here with what is left, or to "The end of the talk": work handed over so counts as built and seen,
     the new session shows him what he judges.
- **What.** Only points that have his «так» and stand in the written section; the helpers' briefs are cut from that
  section, never from the talk, so dropped ideas never reach them. His «так» to the points is the yes to build: no
  separate question. A point found undecided is asked first; the rest goes on.
- **The plan** is information, never a question: before the first build one message «**План:** «<topic>»» with 3-5 numbered
  points, each one plain sentence on what he gets.
- **The section check**, before the first build, before each handover to a new session («Where») and again before the topic question when points were added since: a
  `dev-kit:reviewer` (opus) gets the talk's transcript file (or, if it cannot be found, every owner message and question of
  the talk verbatim), the task file and the written section, and returns each question still open, each ambiguity and each
  gap. The session settles what his words already answer (except a point he must be asked, "The talk"), writes it into the section, and asks
  the rest one per message, most critical first (`dev-kit:discovery-round`, step 4). Why: a plan came twice with open
  questions inside.
- **He can talk all the time.** The session answers his message at once while helpers run. The build goes on when his words
  do not change it; when they do, the section is changed first, then only the helper whose work they touch is stopped or
  briefed anew.
- **A part is ready** when the checks a Manager runs before hand-in pass (`dev-kit:test-change`, a `dev-kit:reviewer` over
  the diff, `dev-kit:documentation` for the docs it touches; rule text through the `edit-rules` slot; a screen also as
  [designed-screen.md](designed-screen.md) says). The checkers are helpers that did not build it.
- **What he judges himself** (by eye or by hand) he sees before the merge, run from this session's worktree (the
  `run-app` slot there, or the build made there), so his «так» does not depend on the merge. The message names what to
  open. Only after that «так» is the part merged; a part with nothing for him to judge waits for no word of his.
- **Merge of a part.** Commit, pull main, resolve conflicts, push as the project's git rules say, and send the Lead
  `ДО ВІДОМА` «Частина готова: <що>, гілка <branch>». The Lead merges it and the talk goes on, on the same branch. After
  the letter commit nothing of the next part before main holds this one (`git merge-base --is-ancestor <commit> main`).
- **For the Lead instead.** An independent part he need not take part in, or work in the files of a running Manager, goes
  to the Lead as a `ДОРУЧЕННЯ` with the written section's path; the Lead starts a Manager or hands it to the running one, and names each
  to the other in a «May message» line, so his new words reach the Manager from here (`ВКАЗІВКА`); its questions go to the Lead as always. Once that
  part is merged the Lead sends the talk a `ВКАЗІВКА` «Частина в main: <що>».
- **Near the weekly limit.** Before each long build read the newest `week_pct` and `week_resets_at` of the store's `limits` view
  (`${CLAUDE_PLUGIN_ROOT}/records.md`): from 95% the build waits for the reset, unless he says «запускай»; say it to him in one line. The
  talk itself goes on.
- A session that cannot go on sends `ЗАСТРЯГ`, as a Manager does. The task's spend line is kept as a Manager keeps it.

## The end of the talk

The session asks «`$\color{D9A05B}{\bullet}$ **Кінець розмови:** <що зроблено, кількома словами>. Це все, що хотів обговорити?`» only when every agreed point is built (or he chose not to build it), he saw what
he judges himself, nothing waits ("The talk", waiting; a result he said he will look at first: «почекаєм», «потім подивимося»; new work agreed
but not yet discussed) and the section check found nothing. The question is always alone in its message: a «так» to a batch
or a «так всім» never closes the talk (a named exception to the owner's global "Batches of questions"). His direct order to close («закрийся») is this «так», given ahead: the session finishes the agreed work and closes as below, with
no question; `ЗАКРИТО` names a point he left unanswered as not built, and a built part he has not judged as not seen: its branch is kept and not merged. Other words that the talk is done do not skip the question: the session finishes, then asks.
Before that it asks no topic question, never offers closing and never decides by itself that the talk is done; on «ні» it
asks what else he wants and never picks a topic itself. Why: a session that judged the talk done by itself once closed a
talk the owner had not finished.

An owner message after the question that starts new work (a check, a fix, a new point) withdraws it: the reply shows or counts
what is still open (the count line with `(0)` when nothing is, also beside a lone launch line: a named exception to
agent-kit's "The count line"), and it is asked anew when that work is done.

On his «так», in the same turn, the session sends the Lead its done report, `ЗАКРИТО`, with his words
(`${CLAUDE_PLUGIN_ROOT}/messages.md`), by SendMessage, with what is still to merge, and writes one last line with no question (a named
exception to the rule to end with a next step: the Lead closes the session right after): «**Обговорення закрито:** решту
вливає Lead», or «**Обговорення закрито:** усе вже в main», or «**Обговорення закрито:** без будови». Any owner message after it reopens the talk: the session sends the Lead
a `ВЛАСНИК ВІДПОВІВ` with his words and closes again on a new «так».

## Merge and close a «Discuss:» session

- On `ДО ВІДОМА` «Частина готова» the Lead merges the branch as in "Acceptance and merge", runs none of its closing steps
  and writes only the line «`$\color{5F6875}{\small\textsf{Злито: <що> в main}}$`». A merge it cannot do, or a
  part with a new screen whose feature file has no «Approved design», goes back as a `ВКАЗІВКА` with the reason.
- On `ЗАКРИТО`, before the merge and before `claude rm`, the Lead reads the transcript and finds the owner's «так» to
  «Це все, що хотів обговорити?» or his order to close ("The end of the talk"). If an owner message follows it, the Lead does not
  merge or close the session and sends it back: «ВКАЗІВКА - Власник писав після «так»: дообговори і закрий
  знову». An owner message is a plain-text user entry; tool results and messages from sessions or agents
  do not count. Why: a Lead once merged and archived a session while the owner was still typing there.
- A session replaced by another kind is not merged and needs no such «так» ("Change a session's kind").

## Change a session's kind

Hand steps, a build or a screen are no reason to change the kind: they belong to the talk. An «Interaction:» session that turns into an idea goes on in the
same chat, by "The talk", "Build in the talk" and "The end of the talk": it gives the test's result, as far as it got, to its Manager, if any,
and sends the Lead `ДО ВІДОМА` «Далі розмова про ідею: <тема>»; from then on it holds no Manager's merge, ends with `ЗАКРИТО`, and every rule and message kind for a «Discuss:» session holds for it, whatever its name. A new chat is opened only on the owner's word for a
«Design:» session («переробимо це в Design») or from one to a «Discuss:» or «Interaction:», and, with no word of his, for an «Interaction:» session on Sonnet that turned into an
idea (it becomes a «Discuss:»). Nobody asks him again. The kind then never changes in place: a fresh session loads a handoff and the old one closes. Why: the new
kind needs its own folder, model and rules, and a resumed session goes back to its old folder.

1. The old session commits its work on its branch; a «Design:» one then runs `sandbox-stop` (its worktree must be free).
   It runs `continue-work-in-another-context save` with two differences from that skill: no `handoff save --go` (that
   would move this same session) and no command for the owner to paste. The handoff names the old kind, the new kind, the
   branch, what on it is not in main, and every open question to the owner, which the new session asks again.
2. It sends the Lead, by SendMessage, «ДОРУЧЕННЯ - зміна виду: «<old name>» -> «<new kind>: <тема>», handoff <file>,
   гілка <branch>: «<the owner's words>»», tells the owner in one line that the new chat's link comes here, and starts
   no new work. No topic question, no `ЗАКРИТО` or `ГОТОВО`: the talk goes on in the new chat.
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
   chat, in place of the new kind's usual launch line, with the window under it when a question is open.
7. Then the Lead retires the old session ("Acceptance and merge", the paragraph «A Manager replaced by a fresh one»)
   and merges nothing. An old worktree the new session does not use is removed as in the close step there, never the
   sandbox copy; the Lead deletes the old branch when it closes the new session and that work is merged.

If the new session does not start or sends no «picked up», the Lead stops it, keeps the old one and sends it a
`ВКАЗІВКА` with the reason; the talk goes on there.

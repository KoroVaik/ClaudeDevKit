# Messages between sessions

Every message one session sends another (a Lead, a Manager, a «Discuss:» or «Interaction:» session, a Lead of
another project) starts with one kind word from the table, in capitals, then ` - ` and the text. The
receiver reads the kind first and so knows what the message asks of it. Who may message whom is the
skills' rule (`dev-kit:project-lead`, `dev-kit:manager`), except the owner's ask (below); this file sets the kinds.

| Kind | Sent by | When | Receiver does |
|---|---|---|---|
| `ГОТОВО` | a Manager; a «Retro:» session (the retro slot's skill, its only message but the owner's ask); a «Docs:» session (`dev-kit:maintain-project-docs`); an «Interaction:» session (`dev-kit:project-lead`, "Start an «Interaction:» session") | its task is done and its branch is ready; 3 lines: state, result, what is needed (a «Retro:» one may add `task: <what to build>` lines; an «Interaction:» one gives the test's result after the owner's «так» to «Закриваємо?»); or a finished part, «ГОТОВО - частина: <що>, сесію не закривай» | merges, unless the letter says a script did ("Acceptance and merge"), and closes no session after a part; starts a Manager per `task:` line, with no owner ask (near the weekly limit: `dev-kit:project-lead`, "Wake-up", the `ЛІМІТ` line) |
| `ДО ВІДОМА` | an «Interaction:» session to its Lead; a «Design:» session that merged its light change into main (`dev-kit:project-lead`, "Start a «Design:» session"); a «Discuss:» or «Design:» session with a finished part, «Частина готова: <що>, гілка <branch>» (`dev-kit:project-lead`, `discuss.md`, "Build in the talk"); a session outside the plugin repo to L: ClaudeDevKit; PC Service to L: ClaudeDevKit | an important action it took (a setting changed, a step done by the owner); informational only; or a minor stylistic edit it made in the plugin repo (what changed, the branch; `dev-kit:manager`, "Exception: a minor stylistic edit"); or a finding of PC Service about itself, in its own words | a PC Service finding: decides itself whether to fix, record or drop it, and asks the owner only what is his to decide; an «Interaction:» letter: reads it, answers nothing and acts on nothing, but after «Далі розмова про ідею» treats that session as a «Discuss:» one; «Частина готова»: merges the branch, does not close the session, starts no Manager; a minor-edit letter: merges the branch and decides itself whether to test or note it; a «Design:» letter: on «Злито в main» asks the owner's «так» to the push as after any merge |
| `ЗАКРИТО` | a «Discuss:» session; a «Design:» session when the owner says the work is done | everything agreed is built and shown (after an order to close, what he has not seen is named and not merged), the owner said «так» to «Це все, що хотів обговорити?» or ordered to close («закрийся»), and wrote nothing after it; this is its done report, with what is still to merge | merges what is left and closes it; a «Design:» one: keeps the sandbox worktree (`dev-kit:project-lead`, "Start a «Design:» session") |
| `ПИТАННЯ` | a Manager to its own Lead; a Lead or a «Discuss:» session to a Lead | it needs a decision or a consent; it waits for the answer | answers with `ВІДПОВІДЬ`, or puts it in the owner queue |
| `ЗАСТРЯГ` | a Manager; a «Discuss:» or «Design:» session | it cannot go on, and no choice by the Lead would unblock it (a crash of a tool, a queue timeout) | shows it as `чекає на тебе` or `стоїть, сесія впала` with its own question |
| `ЧЕКАЮ` | a Manager; a «Discuss:», «Design:» or «Interaction:» session, once for the whole wait, to its Lead, only when no `ПИТАННЯ`, `ЗАСТРЯГ`, `ГОТОВО` or `ЗАКРИТО` of its own already waits there (its title and reminders are set from this letter: `docs/features/session-titles-show-state.md` of the plugin repo) | a Manager: it will wait more than 1 minute on something other than the Lead or the owner (low memory, a retry timer, a store cool-off, another session, the app queue), idle itself (not its own build, test run or subagent); the reason in plain words and the time it resumes, if known; a talk session: it stops until another session's result or answer and asks the owner nothing; a wait for a third session names it in «» | a Lead: shows it at once as `чекає` with that reason (`dev-kit:project-lead`, «Статуси сесій»); to a talk it sends the awaited result as a `ВКАЗІВКА` once it learns it |
| `ПУШ` | a «Discuss:» or «Interaction:» session; a «Retro:» session | its own push to the owner (on a `[SELF-PUSH]` wake) returned an error (`dev-kit:project-lead`, "Reminder push"), or the retro found a big Claude update; text: `ПУШ - <session name> <the push text>` | pushes the owner once for it, in the push format ("Reminder push"), answers nothing |
| `ПРОГРЕС` | a Manager | a task past 10 minutes of its own work, then after 30% of the time left it gave (at least 10 minutes) and when its plan changes the time (`dev-kit:manager`, "Progress reports"); text: `ПРОГРЕС - лишилось ~N хв: <що робить>`, on a growth to 1.5 times or more `...; виросло: <чому>`; `--next <minutes>` before a longer background wait | keeps the time left for the `працює` line; a growth goes to the owner at once with its reason (`dev-kit:project-lead`, «Статуси сесій») |
| `ПРОДОВЖУЮ` | a Manager; a talk session that sent a `ЧЕКАЮ` and goes on with no message from the session it waited for | it goes on after a `ЧЕКАЮ` | shows it as `працює` again |
| `ВЛАСНИК ВІДПОВІВ` | a session the owner talks with; a Manager the owner wrote to in its chat (`dev-kit:manager`, "A task from the project lead") | the owner answered or decided there something its lead may ask or show (a question the lead put to the owner, a change of scope; the closing «так» is `ЗАКРИТО` instead); the owner's words verbatim | drops the matching queue item, never asks the owner again |
| `ДОРУЧЕННЯ` | PC Service (the machine service session) to a Lead; any session on the owner's ask (below); a «Discuss:» or «Design:» talk to its Lead, to give an independent part, or a large build after a long talk, to a Manager (`dev-kit:project-lead`, `discuss.md`, "Build in the talk"); a «Discuss:», «Design:» or «Interaction:» session to its Lead, «зміна виду» (`dev-kit:project-lead`, `discuss.md`, "Change a session's kind") | the owner asked PC Service in its chat for work in the Lead's project, or asked a session to write to another; his words verbatim in «» | a Lead takes it as a new owner request (`dev-kit:project-lead`, "A request passed by PC Service"), but on «зміна виду» changes the session's kind; another session as the owner's words in its chat |
| `ВІДПОВІДЬ` | the session that was asked | the answer to a `ПИТАННЯ` (the owner's words verbatim, or the lead's own decision) or a `ВКАЗІВКА`'s reply (a Manager's to the watcher's `FILL save:` order too: its handoff file name); a build Manager's reply to a «Discuss:» talk's `ВКАЗІВКА` | goes on |
| `ВКАЗІВКА` | a Lead to its sessions; a «Discuss:» talk to a Manager its Lead named in «May message» (a part of its idea); an «Interaction:» session to the Manager whose test it runs (its steps) | an order that answers nothing: refresh an overfull context, a branch sent back, stop at a safe point near a usage limit or go on after its reset, «May message», the owner's new words on an idea whose talk is open | does it |

- A letter from «пам'ять ПК» comes from a script (the `pc-memory` slot's), not from a session: nothing is sent back to it. A `ПИТАННЯ` from
  it asks whether a program of the project may be lowered or closed for sessions that wait for memory: any receiver answers itself, with
  the command the letter names, and never asks its Lead or the owner. `yes` only when nothing of its work runs in the program or is unsaved.
  Before a long run in such a program that must not be cut, the session that starts it marks it: `pc-memory critical --program <name>
  --until HH:MM --why "..."` (`--off` when it ends).
- On the owner's ask: every session type (a Lead, a Manager, a «Discuss:», «Interaction:», «Retro:» or «Docs:»
  session, PC Service, a session the owner started) messages the session the owner names when he asks for it in
  its chat, whatever its skill says about whom it messages. The text after the kind word opens with «На прохання
  власника:», since the message may arrive mid-work. The kind is `ВЛАСНИК ВІДПОВІВ` when it carries his answer to a
  question the receiver asked, else `ДОРУЧЕННЯ` with his words verbatim in «» (and, after them, what he asked to pass from this session). The receiver
  takes it as the owner's own words in its chat (a Lead: "A request passed by PC Service"; a Manager: `dev-kit:manager`,
  "A task from the project lead"; a «Discuss:» or «Interaction:» session counts it as an owner message). The send is SendMessage (its kinds go straight, see «How it is sent»); PC Service sends with its script (`hub.md`, "A message
  on the owner's ask"). A send to a session in another permission mode may be held for the owner's approval
  (`claude-facts.md`, "A message between sessions in different permission modes may be held"): say so in one line.
  Why: every session type must be able to pass the owner's ask to another session
  (`docs/features/hand-work-to-the-project-lead.md` of the plugin repo).
- How it is sent: through the receiver's mailbox or straight, by kind. `ГОТОВО`, `ДО ВІДОМА`, `ЧЕКАЮ`, `ПРОДОВЖУЮ` and `ПРОГРЕС` always go
  through the mailbox (a `ПРОГРЕС` whose time left grew is delivered at once, not held by a talk; any other `ПРОГРЕС` wakes nobody and comes with the next other letter): `dev-kit-sessions mail send --to "<name>" --text-file <file>` (or `--text "<text>"`). A
  `ПИТАННЯ` or `ЗАСТРЯГ` goes there too, with how long the sender can wait and why: `--wait <minutes> --why "<reason>"`;
  one that cannot wait at all starts «<KIND> терміново - » and goes by SendMessage (the retro checks the stated wait). The kinds that carry the owner's words or yes (`ВЛАСНИК ВІДПОВІВ`, `ДОРУЧЕННЯ`, `ЗАКРИТО`, `ВІДПОВІДЬ`,
  `ВКАЗІВКА`), and `ПУШ`, which cannot wait, and any message to a session the watcher cannot wake (a session the owner started) go by SendMessage
  as before; the command refuses them with exit code 3 and says so, and refuses the same way a letter whose text
  passes the owner's ask (it opens with «На прохання власника:» or says he asks to pass something): that is a
  `ДОРУЧЕННЯ` (the hook refuses it by SendMessage too). A scheduled task session of the desktop app
  Claude writes to a lead only with `dev-kit-sessions mail send`: SendMessage does not reach background leads from it
  (both SendMessage and send_message failed to reach a Lead from one); its direct kinds (a `ДОРУЧЕННЯ` included), owner's asks and
  «терміново» letters go the same way with `--at-once`, which takes them and brings them at once. The watcher brings a session its letters as one
  message when the owner is not talking with it, a letter whose wait is short or ran out and a `ГОТОВО` at once (a plain one with its result, once the script merged it)
  (`docs/features/session-mailbox.md` of the plugin repo); a session may read its own mailbox at any time with
  `dev-kit-sessions mail read`. The hook `hooks/message-form.py` refuses a SendMessage of a mailbox kind to a session the
  watcher can wake, unless it is marked «терміново», and names the command. Why: direct messages at busy moments kept
  interrupting the receiver's chat; only the ones that cannot wait go straight.
- Read the result of every send, SendMessage or `mail send`, every kind included (`ВКАЗІВКА` and `ВІДПОВІДЬ` too). When
  it says the receiver is offline, not live, held, queued or refused, the message has not reached it: the sender tells the owner (a sender
  with a Lead tells its Lead) at once, in one line, that the receiver is unreachable and what it does about it (waits for it, resends, or asks the
  Lead), and shows no «works / ~N min» status for work that has not started. It never promises the message will arrive
  «later» unless `claude agents --json` lists the receiver: one not listed is not running and never comes back by itself,
  whatever a «queued until that machine reconnects» answer says. A Manager's failed send to its Lead is the
  exception: it retries silently (`dev-kit:manager`, "A task from the project lead").
  Why: a message queued for an offline session sat unseen while the sender showed the work as running.
- During the owner's full stop (`dev-kit-autostart`) a message wakes its receiver only when it carries the owner's ask, or work
  stands on it: a `ВІДПОВІДЬ`, a `ПИТАННЯ терміново`, a `ЗАСТРЯГ терміново` or a `ЗАКРИТО`. Every other letter is shown there with the owner's next
  message; the send says so. The sender sends no `ПРОГРЕС`, `ЧЕКАЮ` or `ПРОДОВЖУЮ`, does not send again and does not wait. Why: owner,
  2026-12-26: talks between leads and their sessions must not wake either side without need. In a saving mode for the weekly limit
  (`docs/features/save-the-weekly-limit.md` of the plugin repo) the hooks and the send say what passes: do what they say.
- One kind per message. A message that needs two kinds (a result and a question) is sent as two.
- No bare ack: a message whose whole text after the kind word is «ок», «прийняв», «зрозумів», «дякую» or the like
  is not sent; the receiver needs nothing from it. The dev-kit hook `hooks/message-form.py` refuses a SendMessage to a
  session (not to a subagent) that does not start with a kind word of the table, or is such an ack; the body stays
  free text. Why: sessions wrote to each other more than needed
  (`docs/features/fix-agent-problems-in-the-retro.md` of the plugin repo).
- In an English project the same capital words are used: they are fixed markers, not chat text.
- The chat language of a session that works alone ("The chat of a session that works alone") does not change its letters.
- A message with no kind word (a session started before this rule) is read as before, by its text.
- Not covered: the watcher's event messages (`gone:`, `finished:`, the usage limit notice `ЛІМІТ:` and the
  rest, `dev-kit:project-lead` "Wake-up"), which are machine lines, PC Service's other messages, and a session's first prompt.

Why: an owner's yes given in a discussion session never reached the Lead, which asked him again; a short fixed list
of kinds tells each session type what to send and the receiver what to expect.

## The chat of a session that works alone

A session that works alone (`M:`, `Retro:`, `Docs:`) writes its own chat in English until the owner types there himself:
status lines, results and notes, the fixed lines of agent-kit's "Message forms" with their English labels («Done», «Problem»,
«No change», «Mistake», «Launched»). A line a rule, script or hook gives in Ukrainian is
written in English with the same meaning. This wins over
agent-kit's reply-language rule and the Ukrainian labels of its "Message forms". From his first own message there on, his chat rules set the language. The
first prompt, words of his quoted in it or in a letter, and messages from sessions, hooks or the host are not his own
message. Every other session (a Lead, `Discuss:`, `Design:`, `Interaction:`, PC Service, one he started himself) follows his chat rules
from its first message. Letters, commits, docs and texts made for him to read keep their own language. Why: such a
session works like a helper; the owner's chat rules are about talking with him.

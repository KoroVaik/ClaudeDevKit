# Restarts and moves of the Lead and its Manager sessions

Part of the `dev-kit:project-lead` skill, read when its pointer in `SKILL.md` says. `${CLAUDE_PLUGIN_ROOT}` is
the dev-kit plugin folder, two folders above this file. A section named in quotes is in this file or in the
skill's `SKILL.md`.

## Restart the Lead

The Lead moves itself by a custom compact when its own context reaches the fill limit (SKILL.md, "Wake-up"), the way a release
restarts it: no question to the owner and no phone push. The owner's view: the feature, section «The Lead moves
itself by a custom compact». State lives in project files and the registry; the queue lives in PROGRESS.md
"Open questions". The move is a resume of the same session: the watcher stops the Lead, resumes it with `/clear`
(the context is emptied, the session and its phone link stay, so no push), then resumes it again with the
handoff prompt of step 4; if any of that fails it starts a fresh Lead with the same prompt instead (one push).

1. The watcher sends the line `FILL self: ...` when the Lead's context passes the fill limit, and again when it grew by 10% of its
   window more with no handoff saved (the Lead's own
   `dev-kit-sessions fill --self` printing OVER starts it too). At the nearest point where a stop breaks nothing (as in
   the handshake of "Restart for a plugin update": a merge and its clean-up finished, an edit committed,
   a subagent waited for), the Lead runs `continue-work-in-another-context save` (its extra items for «Дослівно»: the current window's
   questions exactly as shown, and a pointer that the full queue is PROGRESS.md "Open questions") and then `dev-kit-sessions
   handoff save --file <the file name it printed>`. Until the move the Lead starts no new Manager or merge of its own;
   it still answers the owner and its Manager sessions, and after a turn that changed the state it saves a new
   handoff and runs `handoff save` with the new name before the turn ends.
2. The Lead asks the owner nothing about the move. The watcher moves the Lead silently once the Lead is quiet, as for a
   routine release ("Restart for a plugin update": idle, no working Manager, its last message to the owner is not
   an open question, the owner has written nothing to it for 5 minutes), checked again right before the stop.
3. The Lead not quiet for another reason than a running turn: the watcher sends the event line `handoff
   requested: <file>` once ("Wake-up"). The Lead does the handshake of "Restart for a plugin update" (no new step,
   the running one brought to a safe point, a new handoff saved if the state changed), then runs `dev-kit-sessions handoff line`, writes exactly
   the line it prints («Компакт: 345 тис. токенів (30 с)» in the grey form, with the real figure; the second one in an English chat) as its message, runs `dev-kit-sessions
   handoff go` right after it and ends the turn with no more text; the watcher moves the Lead 30 seconds after
   `go`, once its turn is over and no helper runs. While the owner keeps writing, the Lead's turns keep running and the move waits. The
   owner's «перезапускай» at any time does the same (with no saved handoff, the Lead first does step 1 without
   waiting for OVER). The `go` mark covers only this move.
4. After the move the Lead gets the prompt `/dev-kit:project-lead handoff: <file>`. It runs
   `/continue-work-in-another-context load <file>` with exactly that file name, then the steps of the
   first prompt after a plugin-update restart ("Restart for a plugin update": read this SKILL.md, note the
   version, fill, others, state, the migrations check) and sends the full start status, which ends with the
   question window from PROGRESS.md "Open questions". A clean release moves the Lead the same way ("Restart for a plugin update", "Clean release").
5. A failed move: the watcher logs HANDOFF-FAILED (pushed to the phone only when the Lead may be live with an empty context), tries that handoff file only once and
   brings the old Lead back. At any start whose first prompt has no `handoff:`, a `handoff status` other than
   `none` means that failure: the Lead runs `dev-kit-sessions handoff clear` and does not start step 1 again by
   itself; only the owner's «перезапускай» does (step 1 with a new file, then `handoff go`). A `paused` status is no failure
   ("Move ask"): the marker stays.

Why: leads often missed the moment their own context grew; a bloated lead re-reads its whole context at every wake
(`docs/features/lead-keeps-running.md`, "The Lead moves itself by a custom compact"). The move works like a
release restart, with no question and no push; a resume of the same session with `/clear` keeps the phone link.

## What a compact keeps: Lead

Read at the handoff skill's save, besides its template and the extra items of "Restart the Lead" step 1:

- What is left on, left running or not done on purpose, each with its reason and until when.
- Causes helpers found, each with its proof (`file:line`, a log line), also of a problem not fixed yet.

Why: a Lead after a compact took a thing left on on purpose for a leftover, and looked again for a cause already found.

## Restart the servers

The Lead never runs a plain stop and start of the machine's servers in one go: the stop ends the Lead before the start
runs. It may restart them itself (for example to load a new plugin version into the server sessions), with no
question, only when all hold:

1. `claude agents --json` (no `--cwd`) shows no other session busy;
2. its own handoff is saved (step 1 of "Restart the Lead");
3. it uses the detached restart, `stop-servers.ps1 -Restart` of the PC plugin's scripts (never with `-Force`): it
   refuses while a session is busy and finishes the start after the Lead is stopped.

After it comes back the Lead checks every lead is back and tells the owner in one status line what it restarted and why.
Why: a Lead's in-session stop once kept every lead down for 1.5 hours.

## Restart for a plugin update

The Watcher restarts the leads after a version bump of dev-kit, or of another plugin the Lead loads (the
extension plugins the project enables), so they load the new skills, agents
and hooks (the owner's request of 2026-11-16). It notices the bump itself: it compares the version the Lead's
process started on with `plugin.json` of the main checkout, and reads the release's mark in the plugin's own
`releases.json` (`plugins/<plugin>/releases.json`; critical or routine; `.claude/dev-kit.md` of the plugin repo says who
marks it). A routine release waits: the Lead restarts once on a later day, at its first quiet moment, onto the
newest version. A critical one restarts the Lead the same day. A paused Lead is restarted for neither: its move loads the new version. Quiet means the Lead is idle with no working Manager (a restart
would lose that Manager's reports), its last message to the owner is not an open question and the owner has
written nothing to it for 5 minutes; then the watcher restarts the Lead silently. A critical release when the Lead is not
quiet gets the event line `restart requested: <version>` ("Wake-up"); so does every busy Lead when the owner
has the leads updated (`restart-leads.ps1 -Ask`). In the saving mode no lead restarts before the owner's yes (`dev-kit-autostart leads`; SKILL.md, "Wake-up", `critical release:`). Any restart takes every pending version with it. The restart resumes the
same conversation; only the session process is new, except for a clean release (below). Why: the owner chose on 2026-11-16 to restart a busy Lead
only at a safe point; since the Lead keeps no watcher (2026-11-20, see "Wake-up"), the event message replaces the
watcher's 2-hourly wake that found the version. Owner, 2026-11-23 (`docs/features/start-leads-at-logon-and-heal-them.md` of the plugin
repo): a restart per bump cut into talks with the owner several times an hour.

- Handshake (a `restart requested` line): from then the Lead
  starts no new step (no new Manager, no merge, no new subagent). A step already running is brought
  to a point where a stop breaks nothing: a merge and its clean-up are finished, an edit the Lead began is
  committed, a running subagent is waited for. Manager sessions keep working on their own. Then the Lead writes
  exactly the line (without the backticks) «`$\color{5F6875}{\small\textsf{Перезапуск: оновлення (30 с)}}$`» as its message, runs
  `dev-kit-sessions restart ready --version <the new version>` right after it and ends the turn with no
  more text; the watcher restarts the Lead 30 seconds after `ready`. An owner message that arrives before the restart is answered after it (`plugins/dev-kit/claude-facts.md`, "The owner's message in a lead's chat during a restart is not lost"). The hold ends by itself 10 minutes after `ready` with no restart
  (the Watcher drops an older `ready` too); the Lead then works as usual and says nothing about it.
- Clean release: a pending version marked `"clean": true` in its `releases.json` (it renames or changes
  something the Lead holds in its context; `.claude/dev-kit.md` of the plugin repo) makes the restart a move to a
  clean context, so the Lead forgets the old names. When it is due by its kind, the watcher sends the line
  `restart requested: <version> clean`, also to a quiet Lead. The Lead does the handshake above, but in place of
  `restart ready` it does step 1 of "Restart the Lead" at once (`continue-work-in-another-context save`, then
  `dev-kit-sessions handoff save --file <the file name it printed>`), writes the same «Перезапуск» line, runs `dev-kit-sessions handoff go` right after it and ends the turn
  with no more text. The watcher moves it 30 seconds later as in step 3 of "Restart the Lead"; after the move
  step 4 there applies. A failed move falls back as step 5 there, and the watcher then restarts the Lead the plain
  way above. Why: owner, 2026-11-26 (`docs/features/lead-keeps-running.md` of the plugin repo): a resumed Lead kept the
  session prefixes a release had renamed; small fixes keep the conversation.
- First prompt after the restart: `/dev-kit:project-lead restart: plugin update`. The Lead goes on where it
  stopped: it reads this SKILL.md whole, notes the new version (see
  "Wake-up") and runs `dev-kit-sessions fill`, `dev-kit-sessions others`, `dev-kit-sessions state` and the retro due
  check of "When the Lead starts".
  It arms no watcher (see "Wake-up"). The Lead sends its Manager sessions nothing about the restart.
  An unfinished step from before the stop is finished now. Then the Lead runs the check of "Apply dev-kit
  migrations"; a migration Manager it starts shows in the status. Last, the Lead always sends the full start status:
  the message of "Message templates" that lists every session and ends with the question window (a Manager
  report that waited is in it); no words about the restart itself. Why: an empty turn here made the Lead send a
  filler (`plugins/dev-kit/claude-facts.md`, "The host forces a visible reply on some wake-ups, and an empty turn is not accepted"); the owner chose to see the full state instead.
- A message to a stopped session fails at the sender and is not queued (`plugins/dev-kit/claude-facts.md`,
  "A send to a stopped session fails at the sender and is not queued"). So a Manager report sent during the stop is not lost in silence: the Manager sees the
  error and retries the send by itself (`dev-kit:manager`, "A task from the project lead"). A message that repeats word
  for word the last one the Lead handled from the same session, within 5 minutes of it (the retry window: three
  retries a minute apart), is such a retry: the Lead handles it once and sends no reply to the repeat. An older or
  non-adjacent repeat (a second `ЧЕКАЮ` after a `ПРОДОВЖУЮ`) is a new message. Why: Lead's yes, 2026-12-03 (`docs/features/lead-keeps-running.md`): every failed send seen was
  refused before delivery, yet a send that errors after delivery would otherwise be acted on twice.

## Move ask

Move ask: when the Lead has been idle 50 minutes, also while one of its Manager sessions works, and its conversation
grew since its last move and holds at least 150k tokens, the watcher sends the line `MOVE idle: ...` before the Lead's cache expires (a Lead that did not
grow or holds less is left to go cold, with no ask and no pause: under 150k a move mostly costs more than it saves; why: `docs/features/lead-keeps-running.md` and
`docs/features/catch-wasted-work.md` of the plugin repo). The Lead moves as in "Restart the Lead" step 1 at once (no
OVER needed), with `handoff save --file <file> --pause`, and ends its turn with the text the command prints last; it is then paused
until the owner's message, a letter or an event, which starts the move and is handled right after it (`dev-kit:manager`, "A task from the
project lead"). The Lead refuses only when
the move would lose work or a decision the handoff cannot carry, with `dev-kit-sessions handoff refuse --reason
"<that reason>"`; the refusal is reported to the plugin retro as critical. Its Manager, «Discuss:» and «Interaction:» sessions get the
same ask with their own `--session <id>` and pause the same way; the event line `move failed: <name> | <file>` (the
session stopped and did not come back; one that is live again goes on in its old chat by itself: nothing to do) has the Lead start a fresh one from that handoff as in "Refresh an overfull
Manager" step 2, with no owner ask.

The event line `move waits: <name> | <file> | <N> min, <why>` comes once for a `--go` that has waited 15 minutes: a turn or
a helper still runs in that session (a background server or watcher does not hold a move for long). Look at what it does. At real work:
leave it, the watcher moves it when it ends. The owner talks in it: leave
it too. Stuck: a `ВКАЗІВКА` to stop what hangs, bring the handoff file up to date
and end its turn. When the line names the Lead itself, it does the same with its own helper. No owner ask.

## A full talk session moves itself

A «Discuss:», «Design:» or «Interaction:» session past the fill limit gets the watcher's line `FILL self: ...` itself (again after 10% of its window more with no move), held
while the owner talks in it. It does what the line says, with `--go`: it moves at once, with no pause (`dev-kit:manager`, "A task from the
project lead"), and the watcher moves it once its turn is over and no helper runs. A talk at its end is not moved (same section, the notice of a compact). The Lead gets no line and does nothing, unless the
move fails or waits 15 minutes: then the `move failed:` or `move waits:` line reaches it ("Move ask"). Why: the Lead only passed the notice on, a needless wake and message.

## Refresh an overfull Manager

1. The watcher sends the Manager the order itself (again after 10% of its window more with no handoff), held while the owner talks in it (`FILL save: ...`): at the
   nearest checkpoint between steps run `continue-work-in-another-context save` and send the Lead a `ВІДПОВІДЬ` with the
   handoff file name. The Lead starts here at that answer, with step 2. It sends the same order by hand (a `ВКАЗІВКА`,
   `${CLAUDE_PLUGIN_ROOT}/messages.md`) only to a session a `fill:` line names, or to a Manager still OVER with no file
   name at its next report (SKILL.md, "Wake-up").
2. Start a fresh Manager from inside the SAME worktree folder (no `-w`), same name, model, effort and
   permission mode, with the command of "Start a Manager" without `--task` (step 3 registers it); first prompt: `/continue-work-in-another-context load <file>`, then "once loaded,
   send the Lead «ВІДПОВІДЬ - picked up» by SendMessage".
3. Only after the new Manager's «picked up» reaches the Lead, register it with `dev-kit-sessions add ...
   --predecessor <old id> --reason fresh --estimate <the time left of its last ПРОГРЕС, else a new estimate>` (this ends the old record as `replaced`), then run `claude stop <old id>` and
   retire it ("Acceptance and merge", the paragraph «A Manager replaced by a fresh one»).

The handoff of a fresh bg Manager in an existing worktree goes in its first prompt
(`plugins/dev-kit/claude-facts.md`, "A fresh background Manager in an existing worktree loads a handoff from its first prompt").
If a step fails, the Lead adds its own question (retry or leave the old Manager) and keeps the old Manager running.
During a refresh message the new Manager by its `[ref]` from ListAgents (`plugins/dev-kit/claude-facts.md`, "Two sessions can share one name
during a refresh").
Why: without the «picked up» check the Lead could stop the old Manager before the new one held the work (owner,
2026-11-18).

## A lead from before dev-kit 0.1.78

A lead whose process started on dev-kit before 0.1.78 gets no event messages; it finds this text by the
skill update check of "Wake-up" and is restarted by its handshake. A watcher it still runs from before: the Lead acts on
its exit line as on an event line of "Wake-up" and never arms it again. Why (measured in `docs/findings/idle-wake-cost.md` of the plugin repo): the host kills a background watcher after
a cap (`plugins/dev-kit/claude-facts.md`, "The host kills a background Bash run after 2 hours"), and the Lead was woken
every 2 hours only to arm it again, a paid turn each time.

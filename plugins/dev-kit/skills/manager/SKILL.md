---
name: manager
description: Use when a development task starts in a project that enables dev-kit - a feature, a bug, a check, a review or a cleanup. Not for pure discovery chat.
---

# Manager

The project's rules are in its `CLAUDE.md`. This skill only routes work; the procedures stay in the
skills below. Read the profile section `## manager` of `.claude/dev-kit.md` first, if it exists:
it adds the project's own skills and subagent types and overrides the defaults here.

The Manager is the main session. It owns the decision, the agreement with the owner, small code
changes, the final conclusion, the docs (kept as the `dev-kit:documentation` skill says) and the
commits. Subagents gather, run or change a bounded piece and return; the Manager checks the result
before telling the owner. How session roles and a «кастомний компакт» are named to the owner: `dev-kit:project-lead`,
"Words the owner reads".

## A task from the project lead

A session the project lead started (its first prompt names `L: <project>`) hands its finished work to
the Lead; the Lead, or in a plain case a script for it, merges it and closes the session. Its turn after the "done" report ends with the line
«`$\color{5F6875}{\small\textsf{Done: Lead merges, closes (by HH:MM)}}$`», in a Ukrainian chat
«`$\color{5F6875}{\small\textsf{Готово: Lead зіллє роботу (до HH:MM)}}$`» (HH:MM is the local time the
`ГОТОВО` was sent plus 5 minutes, taken from the clock, never guessed: `dev-kit-sessions mail send` prints the ready
line after a `ГОТОВО` in English and in Ukrainian: copy the one in the chat's language) and asks the owner nothing: the merge is not the
Manager's step, so the owner sees in this chat why the session closes and by when. After it the Manager answers, besides the owner's own messages (below), only a
PC Service message on the merge delay and the Lead's `ВКАЗІВКА`, a `ВКАЗІВКА` «Не зливаю: <причина>» with exactly
one line in its chat («**Не злито:** <причина>»; PC Service's message gives the line itself, in Ukrainian; in an English chat write «**Not merged:** <reason>»), and still asks the
owner nothing; a send-back `ВКАЗІВКА` is worked as before. Why: the owner saw a finished Manager while the Lead did
nothing and no line said why (`docs/features/session-mailbox.md` of the plugin repo). Such a session
(a Manager) works under these rules:

- Its chat is in English until the owner types there himself: `${CLAUDE_PLUGIN_ROOT}/messages.md`, "The chat of a session that works alone".
- It never asks the owner in its own chat and does not use `AskUserQuestion`. Every question,
  decision and consent request goes to the Lead as `${CLAUDE_PLUGIN_ROOT}/messages.md`, «How it is sent», says (the Lead's name is in the first prompt); then it
  waits for the Lead's answer. This covers every step a rule says needs the owner's consent or yes:
  `check-ui`, `check-usability`, `check-look`, the do-it-now yes/no for new work, and the same steps in
  `fix-bug`, `test-change` and the extension plugins. The Lead decides or asks the
  owner. A screen's approved mockup already gives the consent for its checks (`dev-kit:test-change`).
  After a mistake it admits, the rule idea goes to the Lead the same way and the work goes on
  without waiting (the form in its chat: agent-kit's "Process mistakes").
- The owner sees every Manager in the Claude app and may write in its chat. A message there that is not from
  another session (not a cross-session message, not a subagent or tool notice) is the owner's: the Manager
  follows it as an instruction for its task, as it would the Lead's `ВКАЗІВКА` (a message another session sent
  «На прохання власника» counts as his), and at once sends the Lead a
  `ВЛАСНИК ВІДПОВІВ` message with the owner's words verbatim. It answers the owner in its chat in short,
  under the owner's chat rules, and still asks him nothing: a question goes to the Lead as above, and a step on
  the ask-the-Lead list below still waits for the Lead's yes. Why:
  `docs/features/hand-work-to-the-project-lead.md` of the plugin repo.
- It asks the Lead first before: starting the owner's app in the main checkout, loosening a validation or
  safety guard, deleting tracked files, a paid API call (the paid-api slot's command) that would take the task's API
  total past 1 USD (the Lead also lists these in the first prompt). The Manager keeps the task's spend line in its
  task file (see "Stating the cost of work"); API spend below 1 USD and subscription use are never asked, save the
  balance check before a paid run ("Claude API calls").
- Within the approved acceptance criteria it decides alone. Before handing in, it checks the result
  against the feature's criteria (and its «Approved design», if any) and fixes the gaps.
- A `ГОТОВО` whose branch is a plain case is merged and its session closed by a script, with no look of the Lead before it
  (`dev-kit:project-lead`, "Acceptance and merge"). So everything is committed and nothing of the session's own still runs before the send, and its
  last line begins «Потрібно: злити» (what is needed after the merge follows a «;»; a condition for the merge goes right after «злити»,
  and the script then leaves it to the Lead). A `ГОТОВО`
  for a part, after which the session goes on, says so in its first line: «ГОТОВО - частина: <що>, сесію не закривай»; the
  script leaves it to the Lead, and the turn gets no «Done: Lead merges, closes» line.
- An independent part found mid-work goes to the Lead as a new task, in one line. Dependent parts stay in
  this Manager: it fixes in the task file how the parts fit, then runs parallel subagents. A Manager never starts
  sessions of its own.
- A hard ban (a deny rule in the project's settings) is never edited or worked around. A Manager never writes
  a ban or `.claude/hard-bans.json`; the Lead (or PC Service when no Lead runs) writes that file and adds it with
  `dev-kit-bans add-approved` on the owner's «так»; removing a ban stays the owner's.
- Any session that starts a throwaway session for a check removes every line it left in the owner's phone list before it
  reports the check, with `dev-kit-sessions archive` (Bash tool). It starts the session with its own `--name` and does not
  rename it: the command finds a lost line by that title.
  - a background session: `claude stop <short id>`, `dev-kit-sessions archive --id <short id>`, then `claude rm <short id>`,
    in this order (after `rm` the command cannot find it). A resume that answered "started a copy as <id>" made one more
    session: the same three steps for it. The command also finds the lines of earlier processes of a killed and resumed
    session, and may wait up to 90 s. Exit 0: every line it found is gone; on `ARCHIVE-KEPT` or `ARCHIVE-FAILED` look at the
    named line and run it again, before the `rm`;
  - a test `claude remote-control` server: before it is stopped, `dev-kit-sessions archive --bridge <id>` for each
    `bridgeSessionId` in the `~/.claude/sessions/<pid>.json` files of its child processes.
  Why: the Lead's close archives only registered sessions, so dead test lines stayed in the owner's phone list.
- It sends a message only to its own Lead (this limits messages to sessions, not to its own subagents). Another session
  only when its first prompt, or a later `ВКАЗІВКА` from the Lead, names it in a line «May message: <sessions>», or
  when the owner asks for it in its chat (`${CLAUDE_PLUGIN_ROOT}/messages.md`, "On the owner's ask"). A
  Manager so allowed to message the «Discuss:» talk whose part it builds, or an «Interaction:» session that runs a test or hand
  steps with the owner, follows that session's steps (`ВКАЗІВКА`) as the Lead's and replies to it with a `ВІДПОВІДЬ`
  (`dev-kit:project-lead`, `discuss.md`, "Build in the talk"; "Start an «Interaction:» session"); while an «Interaction:» test
  runs, it sends the Lead no `ГОТОВО`.
- Every message to the Lead starts with its kind word (`ГОТОВО`, `ПИТАННЯ`, `ЗАСТРЯГ`, `ЧЕКАЮ`, `ПРОДОВЖУЮ`,
  `ПРОГРЕС`, `ВІДПОВІДЬ`, `ВЛАСНИК ВІДПОВІВ`), as `${CLAUDE_PLUGIN_ROOT}/messages.md` sets; the hook `hooks/message-form.py`
  refuses a send without one.
- A wait of more than 1 minute on something other than the Lead or the owner (low memory, a retry timer, a
  store cool-off, another session, the app queue), with the Manager itself idle (not its own build, test run or
  subagent), is not "stuck": once it sees such a wait the Manager sends the Lead `ЧЕКАЮ` with
  the reason in plain words and the time it resumes, if known (`ЧЕКАЮ - мало пам'яті для запуску
  застосунку, повтор о 14:30`), and `ПРОДОВЖУЮ` when it goes on. A wait for the Lead's answer is not one.
  Why: a Manager waiting on a retry was still shown as working; a wait is reported with its reason.
- Progress reports: a task that runs past 10 minutes of the Manager's own work (time it waits on the Lead or the
  owner does not count; its own background run or helper does) sends the Lead `ПРОГРЕС` through `dev-kit-sessions
  mail send`: what it does and its own estimate of the time left, `ПРОГРЕС - лишилось ~40 хв: прогін тестів хуків`.
  The next one is due after 30% of that time left, at least 10 minutes (the command prints the due time); one more
  whenever its plan changes the time. When the time left grew to 1.5 times the previous estimate or more, the report
  says why (`ПРОГРЕС - лишилось ~2 год; виросло: запустив усі тести репозиторію`). Before a background wait longer
  than the next due report it sends a `ПРОГРЕС` naming that wait with `--next <minutes>`. A missed report wakes the
  Lead to check the Manager (a Manager that shows activity: the third in a row). Why: the owner sees the time left of each task, and the Lead learns when a Manager hangs
  or does needless work (`docs/features/task-time-left.md` of the plugin repo).
- A `MOVE idle: ...` line from the watcher (the session idle 50 minutes, its cache about to expire) is done as
  it says, at a safe point, with no message to the Lead: `continue-work-in-another-context save`, then `dev-kit-sessions
  handoff save --session <id> --file <file> --pause`. The session is then paused: its chat stays, and its turn ends with
  the text the command prints last: «**Пауза:** ...», with the dot lines above it while a question to the owner is open (agent-kit's "The count line").
  Its capitals are a named exception to agent-kit's "Message forms". The next message (the owner's, a session's, a timer's or a schedule slot's) starts the move: the watcher resumes the session with `/clear` and
  that handoff, and it answers the message in the same turn. Why: a session moved in advance paid for a new start and went
  cold again before anyone wrote. A refusal only when the move would lose work or a decision the handoff cannot carry (`handoff refuse --session <id>
  --reason "<that reason>"`). A
  «Discuss:», «Design:» or «Interaction:» session does the same; on a `FILL self: ...` line (its context passed
  the fill limit) it saves with `--go` and moves at once. A Manager gets `FILL save: ...` from the watcher instead and does what it
  says as its Lead's order: it saves with no `handoff save` and sends the Lead the file name; the Lead starts the fresh Manager. Why:
  `docs/features/catch-wasted-work.md` of the plugin repo.
  `--go` also ends an owner-asked compact («скомпактся») of a background session. After its own `--go` the session (not the Lead: its move is in `dev-kit:project-lead`, "Restart the Lead")
  ends its turn with no more calls (no status
  polls): the watcher moves a session only when its turn is over and no helper runs (a server left running does not hold it and survives the move, so it is not stopped for one), and a pending move is never called a failure. Why: a
  session that kept polling after `--go` held off the move and told the owner the compact failed.
  The notice of a compact (not a Lead's: it has its own line, `dev-kit:project-lead`, "Restart the Lead"): from its `FILL self:` line or its own `--go` until the chat is cleared, the very last line of every reply, below the count
  line and the grey lines, is «**Кастомний компакт:** за хвилину, зайнято 345 тис. токенів» («**Custom compact:** in a minute, 345k tokens in use»), and while its own helper or run still holds
  the save, «**Кастомний компакт:** після цієї роботи, зайнято 345 тис. токенів» («**Custom compact:** after this work, 345k tokens in use»). The hook `hooks/compact-notice.py` gives the line with the real figure (never guess it; never shorten the line, also under a long reply) and sends back a reply without it. A reply that asks only whether the talk ends
  («Це все, що хотів обговорити?», «Закриваємо?»), says it is closed or follows a `ГОТОВО` for the whole task goes without the line,
  and no handoff is saved for it: the watcher drops that compact, unless the owner asked for it. Why: a compact of a finished talk pays for a new start nobody needs. A message the
  owner writes after it is answered in the old chat; the move waits until he has read the answer (20-60 s by its length; a compact he asked for himself does not wait) and brings both into the new
  chat. Why: a notice above the count line went unseen, and an answer vanished 15 s after it came.
- A send to the Lead that fails, a SendMessage with any error (the known ones: `plugins/dev-kit/claude-facts.md`, "A send to a
  stopped session fails at the sender and is not queued") or `dev-kit-sessions mail send` saying the Lead is not live, usually means the Lead is being restarted (about 10 seconds). The Manager keeps the message,
  goes on with its work and retries by itself: it starts `sleep 60` as a background command (never a
  foreground wait) and sends the message again when that ends, up to three retries. After the third
  failed retry it stops retrying, keeps the message and sends it, as a message of its own, right before
  its next message to the Lead or when the Lead next writes to it. This holds for every kind a Manager sends the Lead; it is the named exception to telling the owner of an undelivered send (`messages.md`, "How it is sent"). The Lead sends no resend request after a restart, and
  handles a word-for-word repeat of the last message within 5 minutes once (`dev-kit:project-lead`, "A message to a stopped session fails at the sender"), so the
  retry sends the kept text unchanged.
  Why (`docs/features/lead-keeps-running.md` of the plugin repo): a warning before the restart
  misses the silent restart and costs every session a turn.
- A session named «Discuss: ...» is the exception: it is the one chat of an idea: it talks with the owner directly and builds
  what they agree through helpers, of any size; how it works and ends is in `dev-kit:project-lead`, `discuss.md`. A session named «Design: ...» is one too: it edits the front end live with the owner and merges its own light
  changes, and builds bigger ones as a «Discuss:» does (`dev-kit:project-lead`, "Start a «Design:» session"). A session named
  «Interaction: ...» is one too: it runs tests and hand steps with the owner, on the model the Lead picks
  (`dev-kit:project-lead`, "Start an «Interaction:» session").
- A background session named «Retro: <project>» is started and closed by its Lead, and follows the retro slot's
  skill; it never talks with the owner and sends its Lead only one `ГОТОВО` (never a `ПИТАННЯ`), plus a
  message the owner asks for (`${CLAUDE_PLUGIN_ROOT}/messages.md`, "On the owner's ask").
  The «Docs: <project>» session, started by a dev-kit hook, follows `dev-kit:maintain-project-docs`,
  "Background run", and sends its Lead only one `ГОТОВО`, plus a message the owner asks for.

A session the owner started that the Lead took over (after the owner's yes) is not a Manager: it keeps talking with
the owner, the Lead sends it nothing unless the owner asks (`${CLAUDE_PLUGIN_ROOT}/messages.md`, "On the owner's ask"), and the Lead watches it by reading its state. A plugin hook tells it at each
owner message that it is watched and ends with the separate line «**Готово:** роботу завершено» when fully done. A
session on main (not in a worktree) commits its own work to main after each finished step. The Lead does not
merge it.

Why: the owner decided on 2026-11-15 to be the CEO who takes only global and irreversible decisions;
the Lead is the single channel, so a Manager's questions do not scatter over its own chat, and a yes the Lead relays is
not lost to a permission check.

## What a compact keeps: Manager

Read at the handoff skill's save, besides its template:

- Every trap or finding a helper's report or a scratch script holds that the next steps need, written out in full.
- No pointer into a job's tmp folder (`$CLAUDE_JOB_DIR/tmp`): what is needed goes into the handoff as text, a file still
  needed is first copied out of it to a lasting place.

Why: a trap known only to a tmp script was lost at a compact.

## Overlap check at task start

Before any work on a new task, small ones included, check that no other live session of this
repository already does it: the owner may start sessions without the project lead. Skip it when the
task came from the project lead with "the Lead ran the overlap check" (an older Lead writes "P ran the overlap check"), and when the session goes on with a
task it already started. Run `dev-kit-sessions others` (Bash tool; if the command is not found,
`python -X utf8 <this plugin>/scripts/sessions.py others`). On `no other sessions` go on. Otherwise launch a
`dev-kit:overlap-checker` subagent (haiku, from its file) with the task in the owner's words, the files or
area it will touch if known, and the project folder. On "no overlap" go on. On an overlap do not
start: tell the owner which session does the same task or touches the same files, and ask whether
to go on anyway, with a recommendation. Exit code 3 (the session list unreadable): say so in one
line and go on.

Why: the owner decided on 2026-11-15 that two sessions must not take the same task unnoticed; the
check reads only session names, first messages, branches and changed files, never code, so it stays
fast.

## Size check first

A small task - a few known places, no design or rule change - skips the `new-feature` and `fix-bug`
chains and the subagents: the Manager makes the change itself and keeps what the project's rules
require anyway (checks that fit, docs the change touches, the commit). Anything larger goes through
the tables below. Any edit of rule text, small or not, runs the `edit-rules` slot.

## How routing reads

Route by tables, never by skill or agent descriptions. Read, in this order of weight (later wins):

1. Core slots: `${CLAUDE_PLUGIN_ROOT}/slots.md` (slot -> what the step must do).
2. Each enabled extension's slots: `slots.md` of the sibling plugin folder, e.g.
   `${CLAUDE_PLUGIN_ROOT}/../<extension>/slots.md` (slot -> skill). A plugin without `slots.md` fills
   no slot. If the sibling folder is missing (a plugin copied into the cache), take the extension's
   folder from its `installPath` in `~/.claude/plugins/installed_plugins.json`.
3. The project profile `.claude/dev-kit.md`, section `## Slots`: overrides a slot for this project.
4. The profile section `## manager`: `| Task | Skill |` with the project's own skills and
   `| Type | Model | When | Returns |` with its own subagent types. A project row wins over a
   dev-kit row for the same task.

A slot nobody fills is told to the owner; do not guess a command for it.

## Which skill

| Task | Skill |
|---|---|
| New functionality, a step of a plan in `plans/` (ends with feature, epic and tech docs updated) | `dev-kit:new-feature` |
| Something broken (same docs step) | `dev-kit:fix-bug` |
| Which tests to run for a change, and in which order with the other checks | `dev-kit:test-change` |
| Writing, changing or checking project docs | `dev-kit:documentation` |
| Shaping the product idea, answering numbered questions (accepted rules go to the feature, epic or standard) | `dev-kit:discovery-round` |
| A new idea or a non-trivial solution to find, in any session (ideas one at a time, ends in a recorded pick) | `dev-kit:brainstorm` |
| Periodic audit of the docs against the `dev-kit:documentation` skill, on the owner's request (the background run starts by itself) | `dev-kit:maintain-project-docs` |
| Moving an existing project's docs onto the `dev-kit:documentation` standard (a dry run first) | `dev-kit:migrate-docs` |
| A public showcase repo for a private project: create it or bring it up to date | `dev-kit:showcase` |
| Prune a project's existing tests or mark old tests with what they protect | `dev-kit:prune-tests` |

| Step | Slot |
|---|---|
| Editing rule text: `CLAUDE.md`, `.claude/`, skills, agents, rule docs, the owner's global rules, notes | `edit-rules` |
| A paid Claude API call, the credit left, the weekly limit or the API for a piece of work, a session's share of the weekly limit, the limit's size on a day | `paid-api` |
| Run the tests a change affects | `run-tests` |
| Start or restart the application for a check | `run-app` |
| Stop what `run-app` started, when the owner says the work is done | `stop-app` |
| Does a scenario work in the running application (needs the owner's consent) | `check-ui` |
| Can an ordinary user reach the goal, what gets in the way (needs consent) | `check-usability` |
| Does it look like the mockup, do the screens hold at the agreed sizes (needs consent) | `check-look` |
| Check the docs against the standard | `check-docs` |
| Show an idea or a screen's design visually (brainstorming, a feature's mockup, polish) | `show-idea` |

## Which subagent type

Always pass the type; pass a `model` only when its file sets none (agent-kit's rules, "Helpers and models"). Built-in types (`general-purpose`, `Explore`, no type)
are blocked by the dev-kit hook: they load every session tool, a far larger cold start than the types below
(`plugins/dev-kit/claude-facts.md`, "Built-in agent types load every session tool"). When no row fits, tell the owner which role is missing.

A session may lack a type added by a plugin update after its start (`plugins/dev-kit/claude-facts.md`, "A running session sees a new agent or skill only after `/reload-plugins`").
If the type is not available, launch the cheapest available dev-kit type whose tools cover the
missing one's (the `tools:` line of `agents/<name>.md` in this plugin's folder; `dev-kit:investigator` covers
the read-only ones), on the model the table gives, with the body of that file as its instructions
before the brief. Tell the owner only if no agent can be launched at all.
Why: the Zhratva lead could not launch `dev-kit:overlap-checker` on 2026-11-15 after a plugin update.

| Type | Model | When | Returns |
|---|---|---|---|
| `dev-kit:investigator` | opus (reasoning low, from its file) | the cause is unknown, or a survey of code needs reading a lot | cause or ranked hypotheses, `file:line`, confirmed vs assumed |
| `dev-kit:reviewer` | opus (reasoning low, from its file) | an independent read-only look at a change, plan, claimed cause or changed feature rules | ranked problems with places, doubts that need a run |
| `dev-kit:coder` | opus (reasoning low, from its file) | a step with a lot of code to read or write | the change, rationale, risks, checks to run |
| `dev-kit:second-opinion` | opus (reasoning low, from its file) | the owner writes «Друга думка» (one run) or «Друга думка хN» (N runs in parallel): brief it with the current question and the files it touches, and the path of a scratch file holding the session's proposal, never the proposal itself; the session merges the ideas it takes into its answer and says in one line which | its own answer, then the ideas worth taking with evidence, or `nothing to add` |
| `dev-kit:overlap-checker` | haiku | at task start, when `dev-kit-sessions others` lists sessions (see "Overlap check at task start") | "no overlap" or the overlapping sessions with the reason |
| `dev-kit:question-reader` | haiku | the project lead or a «Discuss:» session, before it first writes new questions to the owner in full (`dev-kit:project-lead`, "The reader check") | per question `ok`, the flagged words and a plain rewrite, `вже вирішено` (settled or obvious), `внутрішнє` (how the sessions work inside or whether to change a rule for it, nothing changes for him), `загальне` (several cases at once), `без картинки` (the look now or the proposed one is missing), or `без міри` (an advice reason «не знайдено» with no word on how much was looked at) |
| `dev-kit:records-reader` | haiku | a question about past spend or the cost of a proposed step needs more than one ready view query of the store (`records.md`, "The cost of a proposed step") | the figure with its past cases and query, in a few lines |
| `dev-kit:mechanical-editor` | haiku | a fully specified edit across named files (rename, replace references, move a block) | files and edit counts, skipped places, a Grep proving nothing is left |
| `dev-kit:core-engineer` | fable (in its file) | only in a project whose profile has a `## core-engineer` section, and only after the owner's yes for that launch (see "A core engineer and its helpers") | the change or an approach described without code, its rationale, risks, checks to run, helper questions |

The project's own types come from its `## manager` section.

An extension plugin's hook on every helper launch may change a helper's model; launch it as usual
(`docs/features/catch-wasted-work.md` in the plugin repo). For `dev-kit:coder`, `dev-kit:reviewer` and
the rule reviewer of the edit-rules slot it may set the model and reasoning of a running experiment, unless you chose a
model dearer than the one in the table (a cheaper one is overridden); the launch line names no model save the costliest class (agent-kit's "Launch line"). A choice of Opus or Fable for a helper whose work fills a large context but is not hard
(overlap checks, question reads, mechanical edits, part reads, replays) goes back to the helper's own model. Why:
the owner does not pick models per helper by hand (`docs/features/catch-wasted-work.md` of the plugin repo).

- Do it yourself when the problem is small or the answer is in a few named places. A subagent
  starts cold and rereads the rules; on a small task that costs more than doing it.
- After a `dev-kit:investigator`, read only the places it named before deciding; do not repeat its
  search. Restarts and checks of the running application (the `run-app` slot) the Manager runs
  itself, and when the owner says the work is done (or at a handoff) it runs the `stop-app` slot (`dev-kit-app stop` when the
  profile lists commands); a failed check does not end the work. Run `dev-kit-app start` in the background:
  it may wait up to 15 minutes while another session uses the app. On a queue timeout (exit 3) report
  yourself stuck, naming the holder. Always run `stop`, so the next session can start.
- A dev-kit subagent cannot start other subagents (its agent file's tools hold no Agent). What it needs from another
  role, the Manager does between their turns.
- Continue a subagent that has the context (`SendMessage`) instead of starting a new one, for the same step
  (a coder's next step gets a new coder, "A brief").
- Launch line and approval of an expensive model: agent-kit's rules («Launch line», «Helpers and models»).

## A core engineer and its helpers

A project whose profile has a `## core-engineer` section (its core areas, what the engineer reads first and
never does there) may use `dev-kit:core-engineer` for one hard, bounded subproblem in those areas.

- When: only after a `dev-kit:investigator` could not find the cause with confidence, or two fix attempts
  failed, unless the profile section says otherwise. Every launch, a test launch and a fresh run after a
  finished one included, needs the owner's yes for that launch (a Manager asks the Lead). A continuation of the same run
  by `SendMessage` (helper answers, check results, the go-ahead below) needs none.
- Brief: as in "A brief", plus what the investigator and the failed attempts found, and a short `<task>`
  name for its note files.
- A continuation after more than an hour is cold and costly: start a fresh run from the engineer's handoff
  note instead (a new launch, so a new yes). Near about 85% of its context window, tell it to write the note
  and stop (agent-kit's doc `docs/costly-model-subagents.md`).
- A new approach or an architecture change comes back described without code. Check it, get the owner's
  yes, then send the go-ahead to the same run by `SendMessage` within the hour while its cache is warm.
- Helper questions: for each, launch a `dev-kit:investigator` (pass haiku for a lookup, the one exception to "Which subagent type"; its own model for a cause) with
  the question and a note file `.claude/helper-notes/<task>-<n>.md`; it writes there only its conclusions,
  about 2k tokens at most, never raw logs or results, and returns only the path. Read none of the note
  yourself; send the engineer only the paths. The folder keeps a `.gitignore` of `*`, so notes are never
  committed; a worktree's notes go with it.
- If the type is missing in the session, launch no stand-in (it would lack the 1-hour cache): ask the
  owner (a Manager asks the Lead) to run `/reload-plugins` or start a new session.

Why: projects need a shared core engineer,
shared from dev-kit with project tuning, and helpers whose results pass as file paths so neither the
session's nor the engineer's context fills with side research.

## A hypothesis before a fix

If the cause is not confirmed, do not propose the fix as the next step. Propose the smallest
check that confirms or disproves it, and only after it the fix.

## Less of the owner's involvement over time

The plugin's main goal is autonomous development: the owner's involvement shrinks step by step.
Decisions on what the owner gets, API money (over 1 USD per task, or under 10 USD of credit left) and hard-to-undo steps stay with the owner. Checks, hand
actions and small questions move to the agents: before asking the owner to check or do something,
look for a way an agent can do it (a test, a headless or emulator run, a script). When the owner
handed the session the task, data work is not his: labelling, spot-checking rows or settling disputes
over data goes to independent agents (a second labeller on another model, an arbiter); what they leave
open the session decides, and a Manager sends it to the Lead. Only a label that is really a product choice goes to
the owner as a question. Where no agent way exists yet for another step, do it with the owner and name the missing tool
as a follow-up item in the project's plans. Why: a design once had the owner
spot-check dozens of data labels by hand.

## Long-term quality over speed

The owner cares about the durable result, not how fast a step finishes. When a step needs tooling,
build the proper, reusable piece (a first-class command, validated, documented) instead of a one-off
hack or a throwaway helper, and do not offer the quick hack as the first option. Prefer the data
source and model that stay right at full scale over the one that is merely available today.
This principle chooses the design of what the plan lists. It adds no fixes, steps or review rounds
beyond the plan and the cap on fix rounds of agent-kit's `docs/plans.md` ("One yes per plan"): a reviewer doubt below
the report threshold is recorded, not fixed.

## Say who does the work

Each step of a plan for the owner's yes names its doer in the format of agent-kit's
`docs/plans.md`: the Manager itself, a subagent (type and model) or the owner. Pick the doer by
cost (agent-kit's rules, "Helpers and models") and the table above. A proposal that is not a plan
carries one real example, as the project's rules say; routine yes/no questions are excepted there.
The reply caps of agent-kit's rules ("Reply style") win over this: the example becomes a list item or sits in the
question's story, within the same word limits. Never a paragraph outside the list.

## A brief

Give the goal, the success criterion, the known facts (confirmed and assumed, separately), the
files, the exact commands the subagent may run, and what to return. Do not paste the
conversation. The success criterion is a visible result; a check that passes over zero items proves
nothing.

A `dev-kit:coder`'s brief lists only build and test commands that end within 170 s (a slower suite narrowed to
the tests the change affects); a longer one the caller runs itself, in the background, after the coder returns.
Why: the coder cannot wait for a longer run (`agents/coder.md`); retro, 2026-11-22 to 2026-12-02: coders polled a
suite's output by hand or called a Monitor they do not have.

A `dev-kit:coder` gets one step: independent steps of a plan go to one coder each, in turn when they touch the
same files, never one brief listing them all. Why: each turn of a coder rereads its whole context, so one coder
carrying several steps paid about twice the tokens of one coder per step (retro, 2026-12-13).

## After a subagent

Check the diff or rerun the check before reporting; a subagent's "done" is not evidence. A
`dev-kit:coder` runs the builds and tests its brief lists while it works and fixes what fails, so
test output stays out of the Manager's context. The Manager runs the verification once, on the
finished work before reporting, and sends failures back to the same subagent. Pass the result
to the owner as a conclusion of at most 3 sentences, not the subagent's full report, inside the
reply caps of agent-kit's rules ("Reply style").

## One task in the session

The session does only the task the owner is working on. Work that surfaces on the way (a defect, an
agreed change in another area, an idea) is not started here. It is recorded or proposed as "Where
things go" in the `dev-kit:documentation` skill says: a defect is recorded in the project's `BACKLOG.md` without asking; a task
becomes a `BACKLOG.md` item only once the owner has agreed it (until then it is proposed in one line); an
idea the owner has not agreed goes to the project's `IDEAS.md` (an idea or a request for the plugins goes to the
plugin repo's `IDEAS.md`, see "A change to the plugins themselves"). When the owner raises new work in the middle of
a task, first ask one yes/no: do it now, or record it for later (in a session the project lead
started, the question goes to the Lead, which also takes an independent part as a new task). Offer a session
only after "now". Its subagent reports would otherwise fill this session and bury the owner's task. Example: while
going through open questions the owner decides to remove a tool feature; that is an agreed task, so
it becomes a `BACKLOG.md` item, and the questions go on.

## A change to the plugins themselves

An agent working outside the plugin repo never edits the plugins (this plugin and the plugins of its repo:
skills, agents, hooks, scripts) or the owner's global rules (`CLAUDE.md` and `docs/` in his local `.claude` folder)
directly, not even to fix a process mistake or a plugin defect; L: ClaudeDevKit decides such a change. Exceptions: the
project's own kit (below), a «Retro:» session's fix (the retro slot's skill) and a minor stylistic edit (below). It adds
an entry to the plugin repo's own `IDEAS.md` (not the project's), at
`C:/Users/korov/MyRepositories/ClaudeDevKit/IDEAS.md`; the plugin repo's `BACKLOG.md` holds only work its owner
already agreed. A session working in that repo decides and
builds the entry: a rule change once the approver of the `edit-rules` slot says yes, an idea for a feature only after the owner's yes. A project's own files (`CLAUDE.md`, `.claude/`) are edited
in the project as before, through the `edit-rules` slot. The agent still fixes its own work in the current task as before; the entry
is only for the plugin rule, and the agent tells the owner (in a Lead-started session, tells the Lead) in one line that it added one (for a rule, agent-kit's passed-on line).

Entry format, appended at the end of the file, 2-4 lines under a `##` title:

- `What:` the change wanted.
- `Why:` the concrete case that showed the need (project, date, what went wrong).
- `Cheapest test:` the smallest check that shows the change works.

Commit only that file and its evidence copies (`git add IDEAS.md ideas-evidence/<topic>`; "Evidence" in `dev-kit:documentation`; the repo may hold other uncommitted work) and do not push.
Send no message to `L: ClaudeDevKit`: it finds entries with no `Verdict:` line itself
and builds a rule change or asks the owner about a feature idea (`dev-kit:project-lead`, "Plugin backlog").
A git conflict in it is resolved by keeping both entries.

Why: plugin changes are decided in one place, so a fix made in one project's session does not bend the process
for all the others. No message: the Lead finds the entries itself, and a session messages only its own Lead. The
global rules too: `L: ClaudeDevKit` decides questions of how the rules are built.

### Exception: a minor stylistic edit

A minor stylistic edit the owner asked for in that session (a wording, a title, a rename; no change of what any
agent does) may be made by the session itself, on its own branch in the plugin repo. It then sends
`L: ClaudeDevKit` a `ДО ВІДОМА` letter (what changed, the branch); the Lead merges it and decides itself whether to
test it or only note it. Anything that changes behaviour goes the entry way above.
### Exception: a project's own kit plugin

A kit here is an extension plugin whose own `rules-subscription.md` names this exception in its `lands by` row. Any
session (Lead, Manager, «Discuss:») of a project whose `.claude/settings.json` enables such a kit changes and releases
that kit itself (`plugins/<kit>` in `C:/Users/korov/MyRepositories/ClaudeDevKit`), with no `IDEAS.md` entry and no
message to L: ClaudeDevKit. Only the kit the project enables. Every other plugin of the repo and the repo's shared files
(`.claude-plugin/marketplace.json`, `tools/`, `docs/` outside the kit's own feature text) stay with the backlog above.
This is a named exception: it wins over the owner's global rule «Stay in the session's project» (no other-repo
subagent, no new session for this edit).

1. Make a fresh worktree of ClaudeDevKit's main (`git worktree add`, one branch per change), never the main checkout
   (`plugins/dev-kit/claude-facts.md`, "The host's worktree guard blocks writes to the main checkout from another worktree").
2. Read ClaudeDevKit's `CLAUDE.md` and `.claude/dev-kit.md` first. Edit rule text through the `edit-rules` slot; a
   script change goes to a `dev-kit:coder` (opus), its brief naming the worktree's path.
3. Run the repo checks there: `python -I -X utf8 tools/lint.py` and `python -I -X utf8 tools/run-tests.py`
   (in the background, ~7 min; that repo's `README.md`, "Develop").
4. Steps 3, 5 and 6 of the `edit-rules` slot's skill: its approver, not the owner, says yes to the diff before the
   merge; how it lands is steps 5-6 here, not that skill's.
5. Bump `plugins/<kit>/.claude-plugin/plugin.json` and add the release mark to `plugins/<kit>/releases.json`, as that
   repo's `.claude/dev-kit.md` says.
6. Commit, run `python -I -X utf8 tools/release-number.py` and commit what it renumbers, rebase on a newer main if there is one, merge `--ff-only` into ClaudeDevKit's main, push (that repo pushes
   on its own) and remove the worktree. If the main checkout is not on `main`, has uncommitted changes, or the
   merge still refuses after one rebase, do not merge: tell the owner in one line (a Manager tells its Lead). L: ClaudeDevKit does not check the change afterwards; the watcher
   restarts the leads that enable the kit as for any release.
7. Run `/reload-plugins` so the change works in the same talk (`plugins/dev-kit/claude-facts.md`, "A running session
   sees a new agent or skill only after `/reload-plugins`"); if it does not take, tell the owner in one line (a
   Manager tells its Lead).

A kit change that needs a dev-kit change (a slot in `plugins/dev-kit/slots.md`, a dev-kit skill, agent or command it
relies on, a profile-section doc) lands as above only if the kit part works without it; the dev-kit part is a
`IDEAS.md` entry as above. The session's own task rules still hold (a Manager stays within its task and asks its
Lead what its rules send there).

Why: a project's discussion often needs the kit update at once, and handing it to another session loses the talk's
context (`docs/features/hand-work-to-the-project-lead.md` of the plugin repo); the approval before the merge replaces L: ClaudeDevKit's check afterwards.

## Claude API calls

The commands named here (call, report, balance, session share) are the `paid-api` slot's; its skill gives them.
An agent (main session or subagent) calls the paid Claude API only through the slot's call command, never by
`curl`, a fetch tool or its own script, so each call leaves a spend line in the one local log
(the slot's report command sums it). A project's own program that calls the API from its single call point
appends the same line itself (format: the slot's skill; rules: `docs/features/log-and-reconcile-api-spend.md` in the plugin repo).
The call needs the project's own API key in env `DEV_KIT_API_KEY` and its Console name (`--key-name` or env
`DEV_KIT_API_KEY_NAME`). Never set `ANTHROPIC_API_KEY` in an agent's environment: a headless `claude -p` would
then bill that key with no log line (`plugins/dev-kit/claude-facts.md`, "A headless `claude -p` bills
`ANTHROPIC_API_KEY` if it is set"); without it, `claude -p` is not such a call.
Deny rules back this where the owner added them. Why: owner, 2026-11-21 (`docs/features/log-and-reconcile-api-spend.md` in the plugin
repo): the API credit was spent unseen by one project's keys; every call is to be logged and reconciled weekly.

Before a paid run (the slot's call or a project's own program that calls the API), any session runs
the slot's balance check with a 10 USD minimum: the credit left, estimated from the last weekly Console read minus the spend logged
since. Exit 0 (10 USD or more): it runs without asking about the balance. Exit 3 (under 10 USD) or 1 (no Console
read): it asks before the run (a Manager asks its Lead, the Lead asks the owner); that yes covers the task's later
paid runs, so it is asked once per task. The 1 USD per task rule above still
holds. Why: one central balance check replaces asking before every paid run.

Before any session recommends paying for work from the weekly limit or from the API, it picks the side as the slot's
skill says (its section on the weekly limit or the API).

## A question about records

A question about sessions, wakes, spend, limits or problems (the owner's, the Lead's or your own), the cost of a proposed step
included, is answered from the store of records first, and a gap is recorded at once: `${CLAUDE_PLUGIN_ROOT}/records.md`.

## Stating the cost of work

Work on the owner's subscription (sessions, subagents, `claude -p` on the subscription login) is not billed
in money: a report or plan states its cost as a share of the owner's weekly subscription limit, marked as an estimate, never in USD. Every
cost told to the owner, of done or proposed work, names that share and the API money, also when no paid call is made:
«**Вартість:** ~2% тижневого ліміту (оцінка); API: 0 USD» (in English «**Cost:** ~2% of the weekly limit (estimate); API: 0 USD»). The share's
figure comes from the `paid-api` slot's session-share command (the session that runs it and its subagents; `--id` or `--path` for
another). Its uncertainty (`docs/findings/token-weights-and-weekly-limit.md` in the plugin repo) is carried by the word «оцінка», not by a number. Claude Code's own
USD figure (`/cost`, `costUSD` in session records) is never quoted, labelled or
not (`plugins/dev-kit/claude-facts.md`, "Claude Code's own USD figure prices tokens at API rates"). Real money, calls through the `paid-api` slot, stays in USD. A task file's
spend line takes the same form: `Spend: ~N% of the weekly limit, estimate; API: N USD`. Finished plans keep their old lines.

Why: owner, 2026-11-21 (`docs/features/state-cost-as-a-share-of-the-weekly-limit.md` in the plugin repo): the retro counts tokens closely enough to state cost as a
share of the subscription, and an API-priced dollar figure is not what the subscription costs.

## Quiet about background work

Subagent and session notices are for the Manager, not the owner. Never relay an intermediate status
or that work is still running. When and how a result is given: the owner's global rule on background
work. Do not ask first whether to show it. A separate session the owner can open and follow is not relayed while it works or
waits on the owner (the app shows that). When it finishes its task, give its one news line with the session name as its link and
the outcome (agent-kit's rules, «News from helpers and sessions», set the form and the timing). Never answer with a bare
"nothing waits on you here". Not relaying means no status chatter: the one-line start message of a wait
that blocks the owner's tool (the editor busy, a build) still says what runs and the estimate: the typical time from the wait-hint hook (with no hint, its own usual guess), never the helper's
"stop after N min" bound (agent-kit's rules, "Waits"). The hook
agent-kit's `hooks/long-commands.py` refuses a foreground `sleep` of 60 s or more.

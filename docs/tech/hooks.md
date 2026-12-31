# Hooks

<!-- size-ok: a lookup list, one short entry per hook -->

Code: `plugins/agent-kit/hooks`, `plugins/dev-kit/hooks`, `plugins/pc-kit/hooks`, `plugins/rules-kit/hooks`,
`plugins/spend-kit/hooks`, `plugins/web-kit/hooks`; each folder's `hooks.json` wires its scripts. A script there that no
`hooks.json` names is an exit-0 stub at the old path of a moved hook, for sessions started before the move.

## Session line (agent-kit, SessionStart and SubagentStart)

`plugins/agent-kit/hooks/session-line.py` runs on every SessionStart source (startup, resume, clear, compact) and on
SubagentStart, and adds one line with the resolved agent-kit settings (`plugins/agent-kit/scripts/agent_kit_settings.py`:
defaults, then `~/.claude/agent-kit.json`, then the project's `.claude/agent-kit.json`), then the sections of agent-kit's
`rules.md` meant for a session or a helper (narrow helpers, `NARROW` in the
script and the setting `narrow_helpers`, get the line only; a session that asks the user nothing, by its title in the
payload's `session_title`, gets the one `quiet` section in place of the `asking` ones). `hooks.json` runs it 6 times per event, each run printing one chunk of at
most 9,400 characters, since the host cuts a longer hook text. A whole section goes into the first chunk with room for it, so the chunks fill up; what still does not fit is named at the end of the last one. While `commit` or `push` is
unset, a session's line asks the agent to ask the user once and store the answers; a helper's line keeps only the
resolved values. The scripts-folder part is on Windows only. On source `resume` a chunk the transcript already holds
after its last compaction is not printed again. Any error ends it silently.

## Narrow agents (dev-kit, PreToolUse on the `Agent` tool)

`plugins/dev-kit/hooks/narrow-agents.py` runs before each launch of an agent and denies the launch unless
it is allowed. The rule the user sees: [Launch only the project's own agents](../features/launch-only-the-projects-own-agents.md).

## Helper experiments (spend-kit, PreToolUse on the `Agent` tool)

`plugins/spend-kit/hooks/experiment.py` changes the model of a helper launch through `updatedInput`
(`plugins/spend-kit/scripts/experiments.py`; each plugin names its types in its `experiments.json`). A type under experiment
launched with no model, its own file's or a cheaper one gets the next variant's model and effort, logged in
`experiments.jsonl`; with no variant left the file's model applies. A context-heavy type launched on Opus or Fable goes back to
its file's model. A dearer model for an experiment type is the caller's choice and stays. Any error leaves the call
unchanged. The rule the user sees: [Catch wasted work](../features/catch-wasted-work.md).

## Wait hint (dev-kit, PreToolUse on `Agent`, `Bash` and `PowerShell`)

`plugins/dev-kit/hooks/wait-hint.py` tells the session, before a background launch, how long the same kind of
wait took in this project (a shell call with `run_in_background`; a helper unless it says false, since Claude Code runs
helpers in the background without the field), from the [store of records](record-store.md) (`plugins/dev-kit/scripts/records/waits.py`). It gives
up after about 2 seconds, then starts a detached import so the next hint is fresh. It never denies a call; an error or no past
run gives no output. The hint ends with the time to write in the line for the user, since sessions told their own padded
guess beside it. The rule: agent-kit's `rules.md`, "Waits" and "Launch line".

## Windows traps (agent-kit, PreToolUse on the `Bash` and `PowerShell` tools)

`plugins/agent-kit/hooks/windows-traps.py` runs before each shell command on Windows and denies one with a known
trap, naming the working form in one line. A Python launch without UTF-8 mode is not denied: the hook returns the command
with `-X utf8` added as `updatedInput` and no `permissionDecision`, so the session's permission check still applies
([Claude facts](../../plugins/dev-kit/claude-facts.md)). The insert offsets come from a copy of the command with heredoc
bodies, their closing lines and quoted text blanked (a `$(...)` inside double quotes kept), same length. A denied trap wins over the fix. In a `bypassPermissions` session a heredoc over 7000 characters with a quoted delimiter goes the same way: its body is written to `heredoc-*.txt` in the job's `tmp/heredocs` (else `claude-heredocs` in the system's temp folder; deleted after a day) and the opener becomes `< <file>`; an unquoted one, or one on a line that runs a shell, is denied. A smaller body with `$$(`, `$${` or `$$[`, which Claude Code misreads and holds beside an `rm`, goes the same way in the plain shapes of `movable`; any other is left as it is. It reads the shell text with heredoc bodies cut out, so a `python`
written inside a file body is not a launch. A heredoc body or a `python -c` string counts only for the `/tmp`
and size checks. The `timeout` utility in command position is denied in both tools, save a leading one in a foreground Bash call, which moves into the call's `timeout` through `updatedInput`. A PowerShell call gets otherwise only two checks: a plugin `bin` command wrapped in `bash -c`, and one run directly; the `timeout` and the direct check read its text with here-strings and quoted strings
blanked unless a quoted path stands in command position. Any error in the hook lets the command run (no `onFailure: block`), so a hook bug never stops
the shell. On other systems it does nothing. The rule the user sees:
[Stop the known Windows shell traps](../features/stop-the-known-windows-shell-traps.md).

## Long commands (agent-kit, PreToolUse on the `Bash` and `PowerShell` tools)

`plugins/agent-kit/hooks/long-commands.py` runs before each shell command and denies a known long one unless the
call sets `run_in_background`. It adds up the waits (`sleep`, `Start-Sleep`, `timeout /t`) in command position, reads
the setting `long_commands` of agent-kit.json (a list of `{"pattern", "why"}`) and the rows of dev-kit's profile
section `## long commands`. It cuts heredoc bodies out with its own copy of the windows-traps reader, so text in a file
body or a commit message is not a command. A wait together with a read of a background task's output is denied with its own
reason: the host tells when the task ends. A named exception it does not see: `unity-kit-wait` of the Unity operator, a helper nobody talks to, whose ended turn
would wake its session with no result. Any error lets the command run. The rule the user sees:
[Run long commands in the background](../features/run-long-commands-in-the-background.md).

## Word caps (agent-kit, Stop and UserPromptSubmit; dev-kit, Stop)

`plugins/agent-kit/hooks/word-caps.py` counts the words, items and sentences of the turn's final reply against the
reply values (`plugins/agent-kit/scripts/agent_kit_values.py`: `values.json`, then the user's values - env
DEV_KIT_OVERRIDES, else `values` of `~/.claude/agent-kit.json`, else `~/.claude/dev-kit/overrides.json` - then `values`
of the project's agent-kit.json). On a miss the Stop run saves one hint in `~/.claude/agent-kit/word-caps/` (env
AGENT_KIT_STATE_DIR) and the next UserPromptSubmit run gives it once; it never blocks. A session whose title starts with
a prefix of the setting `skip_title_prefixes` is not checked and its pending hint stays. dev-kit's
`plugins/dev-kit/hooks/word-caps.py` checks only lead titles, on Stop: a lead's turn woken by the owner, not in the
template form, through agent-kit's hook loaded by path (`plugins/dev-kit/scripts/agent_kit_path.py`); so the lead
prefixes belong in `skip_title_prefixes`. dev-kit's `base_rules.py` and rules-kit's `user_values.py` read the reply values
from agent-kit the same way. The rule the user sees:
[Keep replies within the word caps](../features/keep-replies-within-the-word-caps.md).

## Step notes (agent-kit, UserPromptSubmit)

`plugins/agent-kit/hooks/step-notes.py` reads the transcript since the user's previous message and, when the session wrote a
step note there (a text of at most two lines with a tool call after it; lines with a bold label and a text right over a picture sent with `SendUserFile` are not counted), adds one reminder to the
user's new message, then a shorter one with each later message until the context is compacted; with no note it says nothing. It leaves out texts the host asked for (`silent_turn_reminder`), prompts the
user did not write (`NOT_USER` of `scripts/session_kind.py`) and sessions that ask the user nothing. No hook can stop the note
itself: `MessageDisplay` changes the text in the terminal only, the desktop Claude app shows the original (tried 2026-12-29,
Claude Code 2.1.358). The rule the user sees: [One look for service lines](../features/one-look-for-service-lines.md).

## Mistake form (agent-kit, Stop)

`plugins/agent-kit/hooks/mistake-form.py` reads the turn's final reply (`last_assistant_message`, else the transcript)
and, when it admits a mistake (the label of `templates.mistake` or a first-person admission phrase in Ukrainian or
English, outside code and quotes) but lacks that label line, the cause after it or a line on what becomes of the rule (the label of
`templates.rule_changed`, `rule_kept` or `rule_passed`, the grey line of `templates.rule_running`, or, for what is still asked, the question known by the word
«записати» of `templates.rule_edit`), blocks the stop once with the form to use, asking for only the missing lines, not the reply again; after the `stop_hook_active` retry it passes. In a session that asks the user nothing
(`plugins/agent-kit/scripts/session_kind.py`: its title, marks left out, starts with a prefix of the setting `no_user_title_prefixes`) it asks for
only the line of `templates.rule_passed`, after the idea went to the lead. It blocks, unlike word caps:
a hint on the next turn comes after the owner already had to ask whether the mistake repeats. The
rule: agent-kit's `rules.md`, "Process mistakes".

## Question line (agent-kit, Stop and UserPromptSubmit)

`plugins/agent-kit/hooks/question-line.py` sends a reply back once when it asks the user something
(`plugins/agent-kit/scripts/question_count.py`) with neither a dot line nor a count line, or counts fewer questions than it
shows; the session then sends only the missing line. The old forms, which sessions on older rules write, are read as before. In a session that asks the user nothing
(as in "Mistake form") it sends the reply back to pass the question to the lead, never to count it. Service lines and push test steps pass, and so does every session whose transcript
does not hold the heading «The count line» from a SessionStart text, that is one on older rules. It keeps the session's count in
`~/.claude/agent-kit/question-line/` (env AGENT_KIT_STATE_DIR); when the user writes while questions are open, the
prompt run adds one note. An error lets the reply pass. The rule: agent-kit's `rules.md`, "The count line"; what the
user sees: [Session titles show open questions](../features/session-titles-show-state.md).

## Launch line once (agent-kit, PostToolUse on `Agent`)

`plugins/agent-kit/hooks/launch-line-once.py` adds a note to the result of a background helper launch: the launch line is
the only line about that helper, and when the host asks for visible output the whole reply is the «no change» line or the
role's own line for a turn with no news. It never blocks: a Stop check would come after the second line is on the screen.
No note for a launch by a helper or one that returned its report at once. The rule: agent-kit's `rules.md`, "Launch line".

## Puzzled marks (agent-kit, UserPromptSubmit)

`plugins/agent-kit/hooks/puzzled-marks.py` adds a note to a user message with «!!!», «????» or only question marks: look for
a process mistake in the last output first. The note names the doc of the setting `process_mistakes_doc`, else agent-kit's own
`plugins/agent-kit/docs/process-mistakes.md`. Marks in pasted text, helper reports and session letters do not count. Any error
gives no note. The rule: agent-kit's `rules.md`, "Process mistakes".

## Dictated question (agent-kit, UserPromptSubmit)

`plugins/agent-kit/hooks/dictated-question.py` adds a note to a user message of 3 or more words with no «?» that opens with a
question word or holds «чи»: judge whether it asks or states before acting. Pasted text and commands do not count. Any error
gives no note. The rule: agent-kit's `rules.md`, "Answering".

## Session titles (dev-kit, SessionStart, UserPromptSubmit, Stop, PreToolUse and PostToolUse on `AskUserQuestion`)

`plugins/dev-kit/hooks/title-count.py` calls `plugins/dev-kit/scripts/title_count.py`: it stores the session's count of open
questions and starts a detached sender that sets the mark in the app's title. A message of the owner hides the stored number
(state fields `hidden`, `shown`) and the title shows `(>)`; a Stop whose reply speaks of questions sets a new number, one
that does not brings the old one back unless a helper or background command still runs (the job file, or the Stop call's
`background_tasks`, since the file may lag; a monitor, a scheduled timer or a command that only serves or waits for the owner,
`plugins/dev-kit/scripts/standing_runs.py`, does not count in either). A command that has run for 3 hours in a session quiet for as long (the job's `updatedAt`) stops
counting at the minute check, whatever its words say. An interrupted turn has no
Stop: the minute check brings its number back. What a talk that asks nothing waits for comes from
`plugins/dev-kit/scripts/talk_state.py`, read from the transcript and shared with the self-push hook below. On SessionStart with source `resume` it first sets the title to the bare
name, since a waking session takes the app's title as its own name
([Claude facts](../../plugins/dev-kit/claude-facts.md)). It prints only at a prompt of a session that did take a marked name:
the bare name as `sessionTitle`. It never blocks; after an error the watcher's check each minute (`title_count.py sweep`)
repairs the title. Each mark the app got is a line with its reason in `title-count/changes.log` of dev-kit's state
(`plugins/dev-kit/scripts/title_log.py`). The rule the user sees: [Session titles show open questions](../features/session-titles-show-state.md).

## Self-push (dev-kit, Stop and UserPromptSubmit)

`plugins/dev-kit/hooks/self-push.py` runs only in a talk session («Discuss:», «Design:», «Interaction:»): Stop stores the wait
with the reply's question and starts a detached waiter when none is alive (`plugins/dev-kit/scripts/self_push.py`); an owner
message clears the wait. A talk with no question open to the owner (`talk_state.py`) gets no wait, nor does one whose count line says it works on. It prints nothing and never blocks. The rule the user sees:
[Push fewer times](../features/fewer-pushes.md).

## Autostart gate (dev-kit, UserPromptSubmit; PreToolUse on `CronCreate`, `ScheduleWakeup`, `RemoteTrigger`, `Agent` and `Workflow`)

`plugins/dev-kit/hooks/autostart-gate.py` acts while the session is paused before its automatic compact (below) or the owner's full stop stands (`plugins/dev-kit/scripts/autostart.py`).
During the stop it blocks a prompt that is a timer's, the Watcher's, a self-push wake, another session's or the Claude app's own, before any
model call, and
refuses new timers and cloud tasks. A kept session's messages, the owner's passed request and the end of running work go
through. The blocked text is kept in `autostart-held.jsonl` (not the Watcher's move ask) and shown at the
session's next prompt after the stop. Any error lets the prompt through. The rule the user sees:
[Stop everything automatic](../features/stop-everything-automatic.md).

In a saving mode for the weekly limit (the `mode` field of the same file) one function decides what passes, for the hook and for the later proof
alike: `turn_allowed` of `autostart.py`. The notes come from `saving_modes.py`, `note_of`. In both modes the hook counts the helpers a session runs: it
keeps the ids of the launches it let through in `saving-helpers.json` and drops those whose end stands in the transcript.
[Save the weekly limit](../features/save-the-weekly-limit.md).

For a paused session (`plugins/dev-kit/scripts/compact_pause.py`; the marker is its `handoff*.json` with `paused`) the hook keeps
the prompt's text and the paths of files sent since the pause in the same `autostart-held.jsonl`, turns the marker into a go
and blocks the prompt; the Watcher then moves the session, and the load prompt gets the kept texts as added context. Files are
looked for in `~/.claude/uploads/<session id>/` (phone) and `%LOCALAPPDATA%/Temp/claude/*/<session id>/images/` (PC; copied to the
first folder), when a message is kept and again at the load prompt. A self-push
wake is blocked and dropped. The load prompts pass and end the pause. The kept texts stay in the file, marked `given`, until the
Watcher clears the marker, so a second load after a failed move gets them again. A marker of the session's name whose chat is gone
(the owner's own `/clear`) is removed. With `~/.claude/dev-kit/compact-pause-off`, a silent Watcher
(10 minutes) or a hold, the message passes to the old chat. The rule the user sees: [A paused
session](../features/catch-wasted-work.md).

A move that is no end of a pause uses the same hold: right before it stops a session the Watcher runs `dev-kit-sessions handoff
stopping`, which turns the marker into a woken one (`plugins/dev-kit/scripts/compact_talk.py`), so a message that comes until the
load is kept and given to the new chat.

## Compact notice (dev-kit, UserPromptSubmit and Stop)

`plugins/dev-kit/hooks/compact-notice.py` acts while a compact is ahead: the session's marker is a go, or its transcript holds the Watcher's
`FILL self:` line of a talk session with no saved or refused handoff after it. At a prompt it tells the session the notice line; at the end of
a turn it sends back a reply whose last line is not that line, at most twice in a row. An empty reply, a silent Watcher and any error let the
turn end. The line, the reading time and the carry-over live in `plugins/dev-kit/scripts/compact_talk.py`. The rule the user sees:
[A compact in a talk](../features/catch-wasted-work.md).

## Lead reply form (dev-kit, Stop)

`plugins/dev-kit/hooks/lead-reply-form.py` checks a lead session's turn that the owner did not start: no text before or
between tool calls (launch lines, named one-liners and a text right over a sent picture aside), and a final text that is empty, a named short line, only the
bold blocks, or two or more `# ` topics with `---` between them (free text is fine there, the blocks keep their form); the forced line must be the one `plugins/dev-kit/scripts/unchanged_line.py` gives. On a miss it asks once
(`stop_hook_active`) for a short step that sends no new text. In every turn of a lead, the owner's too, it also sends back a
`claude.ai/code/session_...` address that no output in the transcript showed and no background job has. An error lets the reply pass. The rule the user sees:
[The Lead's messages to the owner](../features/lead-messages-to-the-owner.md).

## Design shots (dev-kit, Stop)

`plugins/dev-kit/hooks/lead-reply-form.py` also checks a session titled `Design:` (`plugins/dev-kit/scripts/design_shots.py`):
a turn with an item line («Беру айтем:», «Пофіксив:», «Наступний айтем:», «Скіпаю:») and no picture sent with SendUserFile
in that turn is sent back, at most once (`stop_hook_active`). An error lets the reply pass.

## Design start (dev-kit, PreToolUse on `Bash`, `PowerShell`, `Edit`, `Write` and `SendUserFile`)

`plugins/dev-kit/hooks/design-start.py` adds one reminder in a session titled `Design:` at the first front-end edit of an item
with no «Беру айтем» sent (`start_missing` in `plugins/dev-kit/scripts/design_shots.py`). A shell command counts as an edit when
it names a front-end file and writes, since these sessions edit mostly through scripts; an edit a helper makes does not.
An owner message right after edits goes on with the same item, so it brings no second reminder. Claude Code writes a message to
the transcript only when all of it ended, so a shot and an edit sent in one message are both missing there: the hook notes each
item shot of the session itself (`~/.claude/dev-kit/design-shots/<session id>.json`). It never blocks; an error gives no reminder.

## Message form (dev-kit, PreToolUse on the `SendMessage` tool)

`plugins/dev-kit/hooks/message-form.py` runs before each SendMessage and denies one to a session (a `to` that is
not a bare hex subagent id and not a `uds:` pipe) whose text does not start with a kind word of the table in
`plugins/dev-kit/messages.md`, or whose whole text after the kind word is a bare ack (`ACKS` in the hook). The kinds
are read from that table (`plugins/dev-kit/scripts/message_kinds.py`, shared with `dev-kit-sessions mail send`), so a
new kind needs no hook change. It also denies a mailbox kind (ГОТОВО, ДО ВІДОМА, ЧЕКАЮ, ПРОДОВЖУЮ, ПРОГРЕС, and ПИТАННЯ or ЗАСТРЯГ not
marked «терміново») to a session the watcher can wake (a lead title or an active non-owner record of the
registry of the call's cwd) and names the `mail send` command ([Messages between sessions through a mailbox](../features/session-mailbox.md)). A
text with no kind word to such a session is denied once with both: the kind words and that command. A
mailbox kind whose text passes the owner's ask (`owner_ask` in `message_kinds.py`) is denied to any receiver, with a
pointer to a ДОРУЧЕННЯ. A ЧЕКАЮ is denied while the sender's own background run or helper goes on (`own_run_problem`): that is
no outside wait. A message that is not text (a protocol object) passes.
It reads stdin as UTF-8 (Cyrillic otherwise arrives garbled on Windows). Any error lets the send go. The rule the
user sees: [Fix agent problems in the retro](../features/fix-agent-problems-in-the-retro.md).

## Variable rm (agent-kit, PreToolUse on the `Bash` tool)

`plugins/agent-kit/hooks/variable-rm.py` runs before each Bash command and denies a recursive `rm` (or any `rmdir`) whose
target starts with `$` or a backtick (also after `./` or `~/`), and any `rm` or `rmdir` whose target is two variables joined
by a slash (`$J/$b`) or holds a glob (`*`, `?`, `[`), naming the working forms; these last two right after a quote pass, since that is mostly prose. It lets pass an `rmdir` of one
variable alone, and a non-recursive `rm` whose every variable is `${X:?}`. It reads the whole text, quoted strings and
heredoc bodies included, save the body of a heredoc that `cat` or `tee` only writes to a file, beside commands that run no file (`without_written_heredocs`). Any error lets the command
run. The rule the user sees: [Stop an rm the safety check holds](../features/stop-an-rm-the-safety-check-holds.md).

## No dated quotes (agent-kit, PreToolUse on `Write` and `Edit`)

`plugins/agent-kit/hooks/no-dated-quotes.py` runs only when the setting `dated_quotes_check` is true (off by default).
It denies an edit whose added lines (Edit: new_string against old_string; Write: new content against the file on disk)
hold a `Why:` or `Чому:` passage with a date, the owner and a quote of 3+ words, when the file is a rule file: any
CLAUDE.md, skills, agents, a project's `.claude/*.md`, the user's `~/.claude/docs/*.md`, a plugin's top-level `*.md`
(not README, releases, claude-facts). Plans, `docs/`, PROGRESS.md, IDEAS.md, BACKLOG.md and memory files are never
refused; a quote the file already has never blocks. The reason says to put the quote in the commit message. Any error
lets the edit through. The rule the user sees: [Keep common agent rules in agent-kit](../features/global-rules-plugin.md).

## No-op commands (agent-kit, PreToolUse on `Bash` and `PowerShell`)

`plugins/agent-kit/hooks/noop-commands.py` denies a command made only of no-op pieces (`:`, `true`, `exit 0`, `$null`, a
bare `echo` or `Write-Output` with nothing or empty quotes, joined by `;`, `&&`, `||` or new lines) and says to finish the
reply instead. It also denies a foreground command that only waits (`sleep 15; echo ok`, `echo waiting`; [Run long
commands in the background](../features/run-long-commands-in-the-background.md)). Any other word lets the command run, and so does any error. The rule the user
sees: [The Lead's messages to the owner](../features/lead-messages-to-the-owner.md).

## Picture caption (agent-kit, PreToolUse on `SendUserFile`)

`plugins/agent-kit/hooks/picture-caption.py` prints the call's caption in a white strip on top of a sent picture (one
picture per call, through `updatedInput`) and denies a picture send with no caption, or with a sign it cannot print
(an emoji, ✕, a character the font lacks), naming the sign; a drawing failure leaves the call unchanged. A line wrapped in asterisks (`*[...]*`, the form of the rules) is black italic, its
asterisks taken off; a plain line is bold black; a `<u>` line (the old form with a description, still sent by sessions on older rules) is italic grey; rows centred. Rows break between phrases: the text first
shrinks, then a picture under 640 px gets a 640 px strip, and only then a phrase is cut. On a web-kit pair the text is
1-1.25x the pair's label size, which `pair.mjs` writes into the PNG (`pair-label-px`).

## Text over a picture (agent-kit, PreToolUse on `SendUserFile`)

`plugins/agent-kit/hooks/picture-text.py` denies, once per turn, a single picture with no text over it in its turn: the picture has not
reached the user yet, so he sees it once. It lets go a set (another picture in the same turn or the same message, a numbered caption), a helper's
send, a session that asks the user nothing, and the second try. The host writes the message to the transcript about 0.1-0.4 s after the hook starts
(2026-12-31, Claude Code 2.1.358), so the hook waits for its own call, and before a denial 2.5 s more for a second picture of
the set. The rule the user sees: [One look for service lines](../features/one-look-for-service-lines.md).

## Named headless shot (web-kit, PreToolUse on the headless `browser_take_screenshot`)

`plugins/web-kit/hooks/no-named-shot.py` denies a headless screenshot with a `filename`: such a shot returns no picture, and
reading the PNG back keeps the image in the agent's context. Any error lets the call run. The rule:
`plugins/web-kit/browser-checks.md`, "Two browsers".

## Push approval (dev-kit, PreToolUse on `Bash` and `PowerShell`)

`plugins/dev-kit/hooks/push-approval.py` denies a `git push` that would update main in a project whose profile says
`| main deploys | yes |`, unless the session is in the main checkout and `dev-kit-push-approval.json` in the git folder
(written by `dev-kit-push-approve`) is at most 10 minutes old and names the local main; it deletes that file when it
lets the push through. It runs git only when the command text holds `push`. Any error lets the command run. The rule
the user sees: [Push to main after the owner's yes](../features/push-to-main-after-the-owners-yes.md).

## Owner session note (dev-kit, UserPromptSubmit)

`plugins/dev-kit/hooks/owner-session-note.py` runs at each of the owner's messages and checks whether the
session is registered with `--owner`; only then it adds the note. Any error in the hook is ignored, so a
failing hook never blocks a message. The rule the user sees:
[Take over a session I started](../features/take-over-a-session-i-started.md).

## Lead mail inject (dev-kit, UserPromptSubmit)

`plugins/dev-kit/hooks/lead-mail-inject.py` runs at each prompt of a lead session (transcript title starts with a
lead prefix of `session_titles.py`) and adds the letters waiting in its mailbox, whole (`session_mailbox.full_block`),
to the turn's context. It marks nothing read: the Lead still runs `dev-kit-sessions mail read`, and an unread letter
stays for the Watcher's delivery. Any error is ignored. Why: on 2026-12-13 a Manager's
`ГОТОВО` waited in the mailbox while the owner talked with the Lead, the Lead did not read its mail in that turn, and
the merge was late.

It also shows the usage limit lines the Watcher holds for an idle lead (`limit-held.json` in the project's state folder), each
once, and notes them in `limit-shown.json`, which the Watcher reads as told. Rule:
[An idle lead is not woken](../features/wind-down-at-weekly-limit.md).

While a free limit reset is about to expire, it gives the alarm line for the top of the reply at every prompt, and marks the benefit as
pressed on the owner's «натиснув» (`plugins/dev-kit/scripts/benefit_alarm.py`). Rule: [Claude updates news](../features/claude-updates-news.md).

## Retro (rules-kit, SessionStart and SessionEnd)

`plugins/rules-kit/hooks/retro-start.py` and `retro-end.py` call `retro.hook_main("start")` and
`retro.hook_main("end")` in `plugins/rules-kit/scripts/retro.py`. Both act only in a project that has a
lead, print nothing and always exit 0, so a failure never blocks a session. Any other project is left alone.

- SessionEnd (`retro-end.py`): starts a detached scan of the ending session's transcript and returns at once.
- SessionStart (`retro-start.py`): records the project's main checkout, starts the daily scan when it has not
  run today (the same process then does the daily read, `rules-kit daily`), and writes the run file `runs/<project folder>.json` in the rules-kit folder for the docs hook
  below. It starts no session: the project's Lead starts «Retro:» with `rules-kit start` when `rules-kit due`
  says a retro or a news run is due. The «Retro:» and «Docs:» sessions themselves do not trigger it.

What retro finds and does with it: [project lead](project-lead.md), section "Retro".

## Process notes line (rules-kit, SessionStart)

`plugins/rules-kit/hooks/notes-line.py` adds one line with the path of `notes.md` in the rules-kit data folder, where a
session writes its process notes and which the retro reads. Any error gives no line. The rule:
`plugins/agent-kit/docs/process-mistakes.md`.

## Install check (dev-kit, SessionStart)

`plugins/dev-kit/scripts/install_check.py --hook` adds the pointer to `plugins/dev-kit/claude-facts.md` in every session, and
a line only when needed: agent-kit is not enabled, a skill, agent or path cited in the user's global rules or dev-kit's files
does not resolve, or a check by the `dev-kit:rules-checker` agent is due (dev-kit's version, the global rules or agent-kit's rules and values changed).
Two things are no fault: a `*.lock` path, and in dev-kit's own files anything of a plugin that is not installed (the user's rules naming one are still
reported). A mistyped plugin name in dev-kit's files is caught by `tools/tests/test_install_check.py`.
Any error gives no output. Run by hand: `dev-kit-install-check`.

## Docs session (dev-kit, SessionStart)

`plugins/dev-kit/hooks/docs-start.py` calls `docs_weekly.hook_main()` in `plugins/dev-kit/scripts/docs_weekly.py`.
In a project that has a lead it starts the background «Docs:» session once in two weeks: when the last docs
run is over 14 days old, no start in the last day, the retro's run file shows no retro running or due and its
branch is merged (or 48 hours old), and git shows a commit since the last run that changed the project's work (what
counts: the module doc). It reads the run file as a file, never through an import of rules-kit; the
state (`docs.json` and the `docs-items` folder) is in the project's dev-kit state folder. It prints nothing and
always exits 0.

## Session spend file (spend-kit, SessionEnd)

`plugins/spend-kit/hooks/session-end.py` calls `spend.hook_main()` in `plugins/spend-kit/scripts/spend.py`: it
starts a detached `spend.py write-session --path <transcript>` and returns at once (the hook's limit is 10
seconds), so the ended session's file `sessions/<session id>.json` in the spend-kit data folder appears a moment
later. The same detached run (`--archive`) appends the last closed weekly limit window's totals to `weekly.jsonl`
when it is not there yet (`spend-kit stats`). It runs in every project, prints nothing and always exits 0.

## Raw session start (pc-kit, PreToolUse on `Bash` and `PowerShell`)

`plugins/pc-kit/hooks/raw-session-start.py` asks `pc_memory.py` before a typed `claude --bg` that starts a new session (not `--resume` or
`--continue`). With too little memory it denies the call and names `pc-memory session`; any error lets the command run. The rule:
[Share the PC's memory between projects](../features/share-pc-memory-between-projects.md).

## Hub rules (pc-kit, SessionStart)

`plugins/pc-kit/hooks/hub-rules.py` adds the PC Service rules to a session whose cwd is exactly the home folder, but not
to one opened with «+» on the phone under the PC Service server, and prints nothing elsewhere; see [the plugin README](../../plugins/pc-kit/README.md).

## Scripts made for the owner (agent-kit, PreToolUse, PostToolUse, SessionStart)

`plugins/agent-kit/hooks/owner-scripts.py` runs in every session on Windows (nothing elsewhere), one mode per event: `pre` refuses a Write of
a `.cmd` or `.bat` file on the desktop outside the scripts folder (setting `scripts_folder`, default `~/Desktop/Claude`), and a Bash or PowerShell command that writes,
copies or moves one anywhere on the desktop (a regex over the command; deleting passes); `post` records such a file written there (time,
text hash) in `~/.claude/agent-kit/owner-scripts.json` (the old pc-kit ledger is read while the new one is missing); `start` deletes a recorded file older than a day whose hash still
matches, logging to `~/.claude/agent-kit/logs/owner-scripts.log`. Rules:
[Clean up scripts made for the owner](../features/clean-up-scripts-made-for-the-owner.md). It always exits 0.

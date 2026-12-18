# Hooks

Code: `plugins/dev-kit/hooks`, `plugins/pc-kit/hooks`, `plugins/agent-kit/hooks`.

## Session line (agent-kit, SessionStart and SubagentStart)

`plugins/agent-kit/hooks/session-line.py` runs on every SessionStart source (startup, resume, clear, compact) and on
SubagentStart, and adds one line with the resolved agent-kit settings (`plugins/agent-kit/scripts/agent_kit_settings.py`:
defaults, then `~/.claude/agent-kit.json`, then the project's `.claude/agent-kit.json`). While `commit` or `push` is
unset, a session's line asks the agent to ask the user once and store the answers; a helper's line keeps only the
resolved values. The scripts-folder part is on Windows only. On source `resume` a chunk the transcript already holds
after its last compaction is not printed again. Any error ends it silently.

## Narrow agents (dev-kit, PreToolUse on the `Agent` tool)

`plugins/dev-kit/hooks/narrow-agents.py` runs before each launch of an agent and denies the launch unless
it is allowed. The rule the user sees: [Launch only the project's own agents](../features/launch-only-the-projects-own-agents.md).
A project that had its own copy of this hook removes it.

## Windows traps (agent-kit, PreToolUse on the `Bash` and `PowerShell` tools)

`plugins/agent-kit/hooks/windows-traps.py` runs before each shell command on Windows and denies one with a known
trap, naming the working form in one line. A Python launch without UTF-8 mode is not denied: the hook returns the command
with `-X utf8` added as `updatedInput` and no `permissionDecision`, so the session's permission check still applies
([Claude facts](../../plugins/dev-kit/claude-facts.md)). The insert offsets come from a copy of the command with heredoc
bodies and quoted text blanked (a `$(...)` inside double quotes kept), same length. A denied trap wins over the fix. It reads the shell text with heredoc bodies cut out, so a `python`
written inside a file body is not a launch. A heredoc body or a `python -c` string counts only for the `/tmp`
and size checks. The `timeout` utility in command position is denied in both tools, save a leading one in a foreground Bash call, which moves into the call's `timeout` through `updatedInput`. A PowerShell call gets otherwise only the plugin `bin` command check; both PowerShell checks read its text with here-strings and quoted strings
blanked unless a quoted path stands in command position. Any error in the hook lets the command run (no `onFailure: block`), so a hook bug never stops
the shell. On other systems it does nothing. The rule the user sees:
[Stop the known Windows shell traps](../features/stop-the-known-windows-shell-traps.md).

## Long commands (agent-kit, PreToolUse on the `Bash` and `PowerShell` tools)

`plugins/agent-kit/hooks/long-commands.py` runs before each shell command and denies a known long one unless the
call sets `run_in_background`. It adds up the waits (`sleep`, `Start-Sleep`, `timeout /t`) in command position, reads
the setting `long_commands` of agent-kit.json (a list of `{"pattern", "why"}`) and the rows of dev-kit's profile
section `## long commands`. It cuts heredoc bodies out with its own copy of the windows-traps reader, so text in a file
body or a commit message is not a command. Any error lets the command run. The old path
`plugins/dev-kit/hooks/long-commands.py` is an exit-0 stub for sessions started before dev-kit 0.1.235. The rule the
user sees: [Run long commands in the background](../features/run-long-commands-in-the-background.md).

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

## Mistake form (agent-kit, Stop)

`plugins/agent-kit/hooks/mistake-form.py` reads the turn's final reply (`last_assistant_message`, else the transcript)
and, when it admits a mistake (the label of `templates.mistake` or a first-person admission phrase in Ukrainian or
English, outside code and quotes) but lacks that label line, the cause after it or the rule-edit question (label of
`templates.rule_edit`), blocks the stop once with the form to use, asking for only the missing lines, not the reply again; after the `stop_hook_active` retry it passes. It blocks, unlike word caps:
a hint on the next turn comes after the owner already had to ask whether the mistake repeats. The
rule: agent-kit's `rules.md`, "Process mistakes".

## Question line (agent-kit, Stop and UserPromptSubmit)

`plugins/agent-kit/hooks/question-line.py` sends a reply back once when it asks the user something
(`plugins/agent-kit/scripts/question_count.py`) and does not end with the count line, or counts fewer questions than it
shows; the session then sends only the line. Service lines and push test steps pass, and so does every session whose transcript
does not hold the heading «The count line» from a SessionStart text, that is one on older rules. It keeps the session's count in
`~/.claude/agent-kit/question-line/` (env AGENT_KIT_STATE_DIR); when the user writes while questions are open, the
prompt run adds one note. An error lets the reply pass. The rule: agent-kit's `rules.md`, "The count line"; what the
user sees: [Session titles show open questions](../features/session-titles-show-state.md).

## Design shots (dev-kit, Stop)

`plugins/dev-kit/hooks/lead-reply-form.py` also checks a session titled `Design:` (`plugins/dev-kit/scripts/design_shots.py`):
a turn with an item line («Беру айтем:», «Пофіксив:», «Наступний айтем:», «Скіпаю:») and no picture sent with SendUserFile
in that turn is sent back, at most once (`stop_hook_active`). An error lets the reply pass.

## Message form (dev-kit, PreToolUse on the `SendMessage` tool)

`plugins/dev-kit/hooks/message-form.py` runs before each SendMessage and denies one to a session (a `to` that is
not a bare hex subagent id and not a `uds:` pipe) whose text does not start with a kind word of the table in
`plugins/dev-kit/messages.md`, or whose whole text after the kind word is a bare ack (`ACKS` in the hook). The kinds
are read from that table (`plugins/dev-kit/scripts/message_kinds.py`, shared with `dev-kit-sessions mail send`), so a
new kind needs no hook change. It also denies a mailbox kind (ГОТОВО, ДО ВІДОМА, ЧЕКАЮ, ПРОДОВЖУЮ, ПРОГРЕС, and ПИТАННЯ or ЗАСТРЯГ not
marked «терміново») to a session the watcher can wake (a lead title or an active non-owner record of the
registry of the call's cwd) and names the `mail send` command ([Messages between sessions through a mailbox](../features/session-mailbox.md)). A
mailbox kind whose text passes the owner's ask (`owner_ask` in `message_kinds.py`) is denied to any receiver, with a
pointer to a ДОРУЧЕННЯ. A message that is not text (a protocol object) passes.
It reads stdin as UTF-8 (Cyrillic otherwise arrives garbled on Windows). Any error lets the send go. The rule the
user sees: [Fix agent problems in the retro](../features/fix-agent-problems-in-the-retro.md).

## Variable rm (agent-kit, PreToolUse on the `Bash` tool)

`plugins/agent-kit/hooks/variable-rm.py` runs before each Bash command and denies a recursive `rm` (or any `rmdir`) whose
target starts with `$` or a backtick, naming the working forms. It reads the whole text, quoted strings and heredoc
bodies included, because Claude Code's own check, which it stands in front of, reads it so. Any error lets the command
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
picture per call, through `updatedInput`) and denies a picture send with no caption; a drawing failure leaves the call
unchanged.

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

The hook adds no `retro: N items due` line for the lead any more: the retro asks the owner nothing.

## Lead mail inject (dev-kit, UserPromptSubmit)

`plugins/dev-kit/hooks/lead-mail-inject.py` runs at each prompt of a lead session (transcript title starts with a
lead prefix of `session_titles.py`) and adds the letters waiting in its mailbox, whole (`session_mailbox.full_block`),
to the turn's context. It marks nothing read: the Lead still runs `dev-kit-sessions mail read`, and an unread letter
stays for the Watcher's delivery. Any error is ignored. Why: on 2026-12-13 a Manager's
`ГОТОВО` waited in the mailbox while the owner talked with the Lead, the Lead did not read its mail in that turn, and
the merge was late.

## Retro (rules-kit, SessionStart and SessionEnd)

`plugins/rules-kit/hooks/retro-start.py` and `retro-end.py` call `retro.hook_main("start")` and
`retro.hook_main("end")` in `plugins/rules-kit/scripts/retro.py`. Both act only in a project that has a
lead, print nothing and always exit 0, so a failure never blocks a session. Any other project is left alone.

- SessionEnd (`retro-end.py`): starts a detached scan of the ending session's transcript and returns at once.
- SessionStart (`retro-start.py`): records the project's main checkout, starts the daily scan when it has not
  run today, and writes the run file `runs/<project folder>.json` in the rules-kit folder for the docs hook
  below. It starts no session: the project's Lead starts «Retro:» with `rules-kit start` when `rules-kit due`
  says a retro is due. The «Retro:» and «Docs:» sessions themselves do not trigger it.

What retro finds and does with it: [project lead](project-lead.md), section "Retro".

## Weekly docs session (dev-kit, SessionStart)

`plugins/dev-kit/hooks/docs-start.py` calls `docs_weekly.hook_main()` in `plugins/dev-kit/scripts/docs_weekly.py`.
In a project that has a lead it starts the background «Docs:» session once a week: when the last docs
run is over 7 days old, no start in the last day, the retro's run file shows no retro running or due and its
branch is merged (or 48 hours old). It reads the run file as a file, never through an import of rules-kit; the
state (`docs.json` and the `docs-items` folder) is in the project's dev-kit state folder. It prints nothing and
always exits 0.

## Session spend file (spend-kit, SessionEnd)

`plugins/spend-kit/hooks/session-end.py` calls `spend.hook_main()` in `plugins/spend-kit/scripts/spend.py`: it
starts a detached `spend.py write-session --path <transcript>` and returns at once (the hook's limit is 10
seconds), so the ended session's file `sessions/<session id>.json` in the spend-kit data folder appears a moment
later. The same detached run (`--archive`) appends the last closed weekly limit window's totals to `weekly.jsonl`
when it is not there yet (`spend-kit stats`). It runs in every project, prints nothing and always exits 0.

## Hub rules (pc-kit, SessionStart)

`plugins/pc-kit/hooks/hub-rules.py` adds the PC Service rules to a session whose cwd is exactly the home folder and
prints nothing elsewhere; see [the plugin README](../../plugins/pc-kit/README.md).

## Scripts made for the owner (agent-kit, PreToolUse, PostToolUse, SessionStart)

`plugins/agent-kit/hooks/owner-scripts.py` runs in every session on Windows (nothing elsewhere), one mode per event: `pre` refuses a Write of
a `.cmd` or `.bat` file on the desktop outside the scripts folder (setting `scripts_folder`, default `~/Desktop/Claude`), and a Bash or PowerShell command that writes,
copies or moves one anywhere on the desktop (a regex over the command; deleting passes); `post` records such a file written there (time,
text hash) in `~/.claude/agent-kit/owner-scripts.json` (the old pc-kit ledger is read while the new one is missing); `start` deletes a recorded file older than a day whose hash still
matches, logging to `~/.claude/agent-kit/logs/owner-scripts.log`. Rules:
[Clean up scripts made for the owner](../features/clean-up-scripts-made-for-the-owner.md). It always exits 0.

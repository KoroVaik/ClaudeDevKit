# The session-start line of agent-kit carries two command bans

Handed by the retro, 2026-12-18 (item agent-kit/shell-traps-doc-never-read, file
`~/.claude/rules-kit/sets/agent-kit/items/shell-traps-doc-never-read.md`).

Seen: 32 refusals of large heredocs and 15 of temp paths since 2026-12-16; none of 12 sampled sessions opened
`plugins/agent-kit/docs/windows-tools.md`, so the hook refuses only after the command is written.

## Do

The session-start line of agent-kit (the one with the commit and push settings) also says the two bans in a few words: no
large heredoc (write the file with the Write tool), no `/tmp` path. The limits named there match what the hook really
refuses. Only on Windows, where the hook works. The full rule stays in `windows-tools.md`.

## Success criterion

A test shows the line with the bans on Windows and without them elsewhere; the wording matches the hook's own limits; the
added text is at most about 30 words.

## Result (2026-12-18)

Done in agent-kit 0.2.33: on Windows the line ends with 24 words on the two bans. The wording names what the hook
refuses: a heredoc over 7000 characters, `/tmp` only in Python code. A test ties the number to `HEREDOC_LIMIT` and
checks the line has no bans off Windows. Session line, question line and Windows traps tests and the lint pass; the
full test run was not started. The rule reviewer found no problems. Narrow helpers get the bans too, as part of the line.
The retro record is written (`rules-kit change`, commit c5b0985c).

Spend: ~0.1% of the weekly limit, estimate; API: 0 USD

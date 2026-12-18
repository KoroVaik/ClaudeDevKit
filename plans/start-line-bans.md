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

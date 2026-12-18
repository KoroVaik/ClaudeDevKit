# Three open questions on what Claude Code's own checks stop

Task «M: Що блокує Claude Code», 2026-12-18. Three items of [the backlog](../BACKLOG.md), one kind of test.

## Questions

1. Does a deny rule with a leading `*` (`Bash(*<host>*)`, the same for PowerShell) really block a call? The hard bans use
   a middle `*`. ([Log and reconcile API spend](../docs/features/log-and-reconcile-api-spend.md))
2. Does the safety check also hold a non-recursive `rm "$f"`, or PowerShell `Remove-Item -Recurse $x`? The backlog says
   our hook lets both pass; on 2026-12-18 the hook refused a command whose text only quoted them, so check what it does
   now. ([Stop an rm the safety check holds](../docs/features/stop-an-rm-the-safety-check-holds.md))
3. Does it hold a non-recursive `rmdir "$d"`, or rm text that stands only in a heredoc body or a `grep` pattern? Our hook
   refuses them, which costs a rewrite.

## How

- A throwaway folder in the job's tmp with its own settings and none of our hooks, short `claude -p` runs on haiku, files
  made for the test only. First look in the Claude facts file and the docs for an answer.
- Question 1 with a harmless host (`example.com`), never a real API host and never the repo's own bans.
- Never test on a real file, a home folder or a shared path.

## Wanted

- Each answer, with the Claude Code version and how it was seen, in the Claude facts file (by `dev-kit:facts-keeper`).
- What follows is changed: a form the host holds and our hook lets pass is added to the hook. A form the host lets pass
  and our hook refuses: ask the Lead before it is let through, since that loosens a guard. If a leading `*` does not
  block, tell the Lead first: a change of the bans needs a yes.
- The three items leave BACKLOG.md.

## Success criterion

Each question has a yes or no seen in a run, and each changed hook rule has a test.

## Result

2026-12-18, Claude Code 2.1.352, 97 headless runs in a throwaway folder; details in the
[Claude facts](../plugins/dev-kit/claude-facts.md).

1. Yes: a deny rule with a leading `*` blocks, in Bash and PowerShell. The bans need no change.
2. One variable alone passes, in Bash and PowerShell. Two variables joined by a slash are held in Bash without `-r` too:
   added to the hook. PowerShell refuses only a glob or a root child, at once and with no prompt, so it gets no hook rule.
3. No for `rmdir` of one variable and for text in a heredoc or a `grep` pattern. With the Lead's yes the hook now lets pass
   `rmdir` of one variable, a heredoc only written to a file, and a non-recursive delete whose variables all have `:?`.

Not checked: the same forms in a background session, where the hold is a prompt and not an error.
Still refused though Claude Code lets it run: a recursive delete of one variable, and such text in quotes.

Spend: ~0.3% of the weekly limit, estimate; API: 0 USD

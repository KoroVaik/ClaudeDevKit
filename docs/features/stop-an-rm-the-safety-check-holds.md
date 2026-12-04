# Stop an rm the safety check holds

Epic: [Run a task through the process](../epics/run-a-task.md)

## Purpose
Claude Code's own safety check never lets a recursive `rm` whose path starts with a shell variable run unasked, in any
permission mode, `bypassPermissions` included ([Claude facts](../../plugins/dev-kit/claude-facts.md), "An rm with a
variable path asks for permission even in bypassPermissions"). A background session then shows a permission prompt
nobody answers and stands still until it times out. Now such a command is refused before it runs, in a second, with the
working forms named, so the agent rewrites it and goes on.

## Rules
Why: owner, 2026-12-04 (L: Zhratva): «Чому воно юзає заборонену команду?». A Manager in Zhratva sat about 2 minutes on
the prompt for `rm -rf $J/$b` in a loop; the Manager sent to fix it stopped on the same prompt for that text inside a
quoted `claude -p` prompt. The owner's idea to route such commands through the Lead is not taken: the Lead is also a
Claude Code session, gets the same prompt and would pass the approval on to the owner for a delete an agent can write
safely.

### What is refused
A Bash call with `rm` and a recursive flag (`-r`, `-R`, `-rf`, `--recursive`), or `rmdir`, whose target starts with `$`
or a backtick, alone or after `./` or `~/`: `rm -rf $J/$b`, `rm -rf "$DIR"/*`, `rm -rf "$(pwd)"`, `rm -rf "${J:?}"/x`,
`rm -rf ./$x`. The whole text counts, a quoted
string and a heredoc body included, since Claude Code's check reads it so. The refusal names the working forms: a
literal absolute path, one `rm` per path, or Python `shutil.rmtree` on a path first checked to be inside the expected
folder.

### What passes
A literal path (`rm -rf /c/.../tmp/boards/x`, `rm -rf build`), a non-recursive `rm "$f"`, `git rm -r $old`,
`find ... -exec rm -rf {} +`.

How the hook works: [hooks](../tech/hooks.md).

## Acceptance criteria
- `for b in a b; do rm -rf $J/$b; done` in a Bash call: refused at once; the reason names a literal path and `shutil.rmtree`.
- `claude -p '... rm -rf $J/$b ...'`: refused.
- `rm -rf build` and `rm -f "$tmpfile"`: run.

## Built in
- `plugins/dev-kit/hooks/variable-rm.py`
- `plugins/dev-kit/hooks/hooks.json`
- `tools/tests/test_variable_rm.py`

## Open
- [ ] Whether Claude Code's check also holds a non-recursive `rm "$f"` or a PowerShell `Remove-Item -Recurse $x` is not checked; the hook lets both pass
- [ ] Whether Claude Code's check also holds a non-recursive `rmdir "$d"`, and such rm text only in a heredoc body or a `grep` pattern, is not checked; the hook refuses them, which costs only a rewrite

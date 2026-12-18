# Stop an rm the safety check holds

Epic: [Run a task through the process](../epics/run-a-task.md)

## Purpose
Claude Code's own safety check holds an `rm` whose path is two shell variables joined by a slash, and some with a
glob, until a person agrees, in any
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
In doubt the hook refuses: a needless refusal costs one rewrite, a missed one a hung session.

A Bash call with `rm` and a recursive flag (`-r`, `-R`, `-rf`, `--recursive`), or `rmdir`, whose target starts with `$`
or a backtick, alone or after `./` or `~/`: `rm -rf $J/$b`, `rm -rf "$DIR"/*`, `rm -rf "$(pwd)"`, `rm -rf "${J:?}"/x`,
`rm -rf ./$x`. The whole text counts, a quoted
string and a heredoc body included, save the cases in "What passes".

An `rm` with any flags or none whose target is two variables joined by a slash: `rm -f "$J/$b"`, `rm $J/$b.txt`,
`rm "$J/$(basename $b)"`. Not right after a quote, as for a glob. Claude Code holds these too: both variables empty
leave `/`.

An `rm` or `rmdir` with a glob in its target (`*`, `?`, `[`), with any flags: `rm -f shots/*`. Not right after a quote,
where it is mostly prose (a commit message, a grep pattern). Why: 2026-12-17, a Zhratva Manager's `rm -f shots/*`
brought the owner a permission prompt on his phone mid-work.

The refusal names the working forms: a
literal absolute path, one `rm` per path, `find <absolute dir> -maxdepth 1 -name '<pattern>' -delete` for many files, or
Python `shutil.rmtree` on a path first checked to be inside the expected
folder.

### What passes
A literal path (`rm -rf /c/.../tmp/boards/x`, `rm -rf build`), a non-recursive `rm "$f"` or `rm "$J/x.txt"` with no glob,
`git rm -r $old`, `find ... -exec rm -rf {} +`.

Three forms Claude Code lets run, seen on 2.1.352, each only within its limits:

- `rmdir "$d"`: one variable alone, with no flag. It removes only an empty folder.
- `rm -f "${J:?}"/"${b:?}"`: not recursive, every variable with `:?`, which stops the shell when the variable is empty.
- A heredoc body that `cat` or `tee` only writes to a file. Beside it only commands that run no file may stand
  (`cd`, `echo`, `ls`, `git add`, `git commit` and the like); with any other, or a path of a git hook, it is refused as
  before. Refused too when the delimiter has no quotes and the body holds `$(...)` or a backtick, which the shell runs.

PowerShell has no such hook: Claude Code lets `Remove-Item -Recurse $x` run, and refuses a glob or a child of a drive
root at once with an error, so no session hangs ([Claude facts](../../plugins/dev-kit/claude-facts.md), "PowerShell
`Remove-Item` with a variable path is not held, but a glob or a root child is refused").

How the hook works: [hooks](../tech/hooks.md).

## Acceptance criteria
- `for b in a b; do rm -rf $J/$b; done` in a Bash call: refused at once; the reason names a literal path and `shutil.rmtree`.
- `claude -p '... rm -rf $J/$b ...'`: refused.
- `for b in a b; do rm -f "$J/$b"; done`: refused.
- `rm -f shots/*`: refused; the reason names `find ... -delete`.
- `rmdir "$d"`, `rm -f "${J:?}"/"${b:?}"` and `cat > a.md <<'EOF'` with rm text in its body: run; `rmdir $J/$b`,
  `rm -rf "${J:?}"/"${b:?}"` and `bash <<'EOF'` with the same body: refused.
- `rm -rf build` and `rm -f "$tmpfile"`: run.

## Built in
- `plugins/agent-kit/hooks/variable-rm.py`
- `plugins/agent-kit/hooks/hooks.json`
- `tools/tests/test_variable_rm.py`

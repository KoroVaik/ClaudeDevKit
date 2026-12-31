# Stop the known Windows shell traps

Epic: [Run a task through the process](../epics/run-a-task.md)

## Purpose
On Windows a shell command with one of five known traps fails after it runs and costs the agent a turn or more.
The command is stopped before it runs, with the working form named, so the next call works; a Python launch without UTF-8 mode and a large quoted heredoc are fixed and run instead. The rule itself
lives in agent-kit's [Python and files on Windows](../../plugins/agent-kit/docs/windows-tools.md); the hook enforces the narrower forms below, the ones the
2026-11-20/21 sessions showed to fail.

## Rules
### Python without UTF-8 mode
A command that launches `python`, `python3` or `py` without `-X utf8` is not refused: the hook adds `-X utf8` right after
each such launcher (after `py`'s version argument, such as `-3.13`, which must stay first) and the command runs ([Claude facts](../../plugins/dev-kit/claude-facts.md), "Python on Windows crashes printing Cyrillic, and `-I`
ignores the UTF-8 variables"). The changed command still goes through the session's permission rules and prompts, the same
as the agent's own. `PYTHONUTF8=1` counts only without `-I` or `-E`, which ignore it.
`PYTHONIOENCODING` does not count: it fixes printing, not reading files.
Why: retro of 2026-12-03 (item python-utf8-refusal): the refusal cost the agent a retry each time; a live check with
Claude Code 2.1.335 showed the changed command is run and the permission prompt is kept.
Every launch without `-X utf8` is changed, not only the failing ones: that stops 129 of the 130 encoding failures of
the 2026-11-20/21 sessions. This check is on Bash only: PowerShell had 0 encoding failures in 302 calls.
Nothing inside a heredoc is changed, neither its body nor its closing line, whatever the delimiter (`<<'PY'`, `<<PY`,
`<<-PY`, `<<\PY`); a launch before or after it in the same command is. Why: 2026-12-18, the closing line `PY` was taken
for the `py` launcher and became `PY -X utf8`, so the heredoc never closed and the commands after it did not run.

### A large heredoc
A heredoc body over 7000 characters with a quoted delimiter (`<<'EOF'`) is not refused: the hook writes the body to a
temporary file and the command reads that file instead. The file is deleted after a day. Only in a session that asks no
permission (`bypassPermissions`): elsewhere a prompt would show the file's name in place of the code. Refused, with "quote the delimiter, or write the file with the Write tool" (in
smaller parts for a helper that has no Write tool): an unquoted delimiter, whose body the shell would expand; a line that
runs a shell or goes on after a backslash (`bash <<'EOF'`, `| sh`), whose commands the permission rules must see; two heredocs on one line.
Why: retro of 2026-12-24 (item shell-traps-doc-never-read): 35 commands a day were refused and written again, also after
the ban was named at the session start; that line is gone.
The failure itself: ([Claude facts](../../plugins/dev-kit/claude-facts.md), "A large heredoc
in the shell fails with "unexpected EOF while looking for matching quote""). The size, not non-ASCII text, decides: in the
2026-11-20/21 sessions every such failure was over that size, while hundreds of small heredocs and `python -c`
strings with Cyrillic worked.

### A heredoc Claude Code misreads
A smaller body with a quoted delimiter that holds `$$(`, `$${` or `$$[` (JavaScript: `$$('.seg')`) goes to a file the same way, with the same
limits, in a plain command only: `cat` or `tee` writes the body to a file, or `python` or `node` reads it, or it is the message of a `git commit` (`-F -`, or `-m "$(cat <<'EOF'`). Claude Code misreads the command and, beside an `rm`, asks for permission in any mode ([Claude facts](../../plugins/dev-kit/claude-facts.md),
"A heredoc body with `$$(` beside an rm is held for permission"). Only the body leaves the command; the `rm` and everything else in it is still checked, so
a dangerous `rm` is held as before. Left as it is, and so still held: a body that names `rm` or `rmdir` itself (save a commit message, which git only stores), and a command whose `rm` takes its
targets from a variable, `$(...)`, a glob, a file or `xargs`.
Why: owner, 2026-12-31, on such a prompt on his phone: «Перевір чого вилізло це». A helper's command had stood on it for 8 hours in the night.

### /tmp inside Python code
`/tmp` inside Python code (a heredoc fed to `python` or written to a `.py` file, or a `python -c` string) is refused ([Claude facts](../../plugins/dev-kit/claude-facts.md), "Git Bash's `/tmp` and Python's `/tmp` are different folders"). `/tmp` as a plain shell argument passes, since the shell maps it for every program.
The job folder variable plus a suffix (`os.environ['CLAUDE_JOB_DIR'] + '/tmp/x'`) passes too: it is the job's own folder.

### A plugin command in the PowerShell tool
A PowerShell tool call that runs a plugin `bin` command (`dev-kit-app`, `dev-kit-sessions`, `rules-kit`, `spend-kit-api`
and the other extensionless files in `plugins/*/bin`) is refused with "run it in the Bash tool" ([Claude facts](../../plugins/dev-kit/claude-facts.md),
"Plugin `bin` commands run only in the Bash tool"). Windows cannot run such a file and opens its «Pick an app» window
instead, and `2>$null` hides the error from the agent. A name in quoted text or as an argument (a commit message, a path
to read) passes. The same command inside a `bash -c` script (also nested in `Invoke-Expression`) is refused too:
PowerShell may find WSL's `bash.exe` before Git Bash, and the call then prints a WSL error and runs nothing (L: Zhratva,
2026-12, a session archive that silently did not run). Why: owner, 2026-11-26: «у мене постійно це вилазить, чому?»; L: Prishch ran
`dev-kit-app stop` in PowerShell during a merge clean-up. The other three checks stay on the Bash tool only.

### The timeout utility
A Bash or PowerShell call that runs the `timeout` utility as a command (`timeout 170 npm test`, `timeout.exe /t 5`, also
after `&&`, `;`, `|`, `$(`, `env` or `VAR=x`) is refused with "give the tool its own timeout parameter, or run a long
command in the background" ([Claude facts](../../plugins/dev-kit/claude-facts.md), "The `timeout` utility's expiry may
kill every Claude session on Windows"). The word in a flag (`--timeout 30`, `-TimeoutSec`), a variable or hashtable key,
quoted text or a heredoc body passes. In PowerShell a quoted string counts only after the call operator `&`
(`& "timeout" 5`), since only `&` runs a quoted name; a bare `"TIMEOUT"` output line passes (Job, 2026-12-10: a wait
loop that printed "TIMEOUT" was refused). Why: 2026-12-07, a coder helper's `timeout 170 ... unittest discover` expired and
within 10 s the Claude background service and every session on the PC died; the cause is likely, not proven, and is not
reproduced on the live PC.

A leading `timeout` in a foreground Bash call (only `cd` before it) that limits the whole rest of the command is not
refused: the hook takes it out and sets the call's own timeout parameter to its time (a shorter one already given
stays), and the changed command goes through the usual permission rules. Still refused: a command after it (`;`, `&&`,
`||`, a new line), since the parameter would limit that too; a time of 0, over 10 minutes or in a variable; a background
call, where the parameter limits nothing. Why: retro of 2026-12-18 (item timeout-hook-refusal): each refusal cost a retry.

### What passes
Read-only inline Python with `-X utf8`, any command on other systems, and `python` written inside text (a heredoc
body, a commit message).

How the hook works: [hooks](../tech/hooks.md).

## Acceptance criteria
- `python x.py` in a Bash call on Windows: runs as `python -X utf8 x.py`, with no refusal and the usual permission prompt.
- `py -3.13 x.py`: runs as `py -3.13 -X utf8 x.py`.
- `cat > run.py <<'PY'` closed by a line `PY`, then `python run.py`: only the last line changes, to `python -X utf8 run.py`.
- `python -I -X utf8 - <<'EOF'` with Cyrillic in a short body: runs.
- A `cat > gen.py <<'EOF'` body over 7000 characters in a `bypassPermissions` session: runs, and `gen.py` holds the body unchanged.
- `cat > e.mjs <<'EOF'` with `$$('.seg')` in a short body, then `node e.mjs && rm C:/x/e.mjs`, in a `bypassPermissions` session: runs with no permission
  prompt; with `rm $J/$b` in a loop instead: held or refused as before.
- The same body over 7000 characters after `<<EOF` or `bash <<'EOF'`: refused, the reason names the Write tool.
- `open(os.environ['CLAUDE_JOB_DIR'] + '/tmp/x.json')` in a Python heredoc body: runs.
- `open('/tmp/x.json')` in a Python heredoc body: refused; `npm ci > /tmp/npm.log`: runs.
- `bash -c "cd /tmp && ls"` and `git commit -F - <<'EOF'` mentioning `/tmp`: run.
- `dev-kit-app stop --project x` in a PowerShell call: refused, the reason names the Bash tool; the same in Bash: runs.
- `cd x && timeout 300 npm test 2>&1 | tail -5` in a Bash call: runs without `timeout`, the call's timeout is 300 s.
- `timeout 5 python -c 1; ls` in a Bash call: refused, the reason names the tool's own timeout parameter;
  `python run.py --timeout 5`: runs. `timeout /t 5` in PowerShell: refused; `-TimeoutSec 30`: runs.

## Built in
- `plugins/agent-kit/hooks/windows-traps.py`
- `plugins/agent-kit/hooks/hooks.json`
- `tools/tests/test_windows_traps.py`

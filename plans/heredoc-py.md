# The Windows hook leaves a heredoc's closing line alone

Task «M: Хук псує вставлений скрипт», 2026-12-18. From the defect in [the backlog](../BACKLOG.md).

## Now

agent-kit's hook (`plugins/agent-kit/hooks/windows-traps.py`) takes the line `PY` that closes a heredoc
(`cat > run.py <<'PY'`) for the py launcher and adds `-X utf8` to it. The heredoc never closes: the file gets the rest of
the command, and the commands after it do not run.

## Wanted

The hook changes nothing inside a heredoc: neither the body nor the closing line. A real `py` or `python` call before or
after the heredoc in the same command is still changed as today. Look whether the hook's other rewrites and refusals
touch heredoc bodies the same way; `plugins/agent-kit/hooks/variable-rm.py` now has code that finds heredocs: share it
rather than write it twice, if it fits.

## Success criterion

A test with the real command form: the text passes unchanged (it fails before the change). Tests for a quoted and an
unquoted delimiter, `<<-`, two heredocs in one command, and a real `python` call next to one.

## Also

Remove the defect from BACKLOG.md.

## Result

Done in agent-kit 0.2.32. The hook blanks a heredoc's closing line together with its body before it looks for launches,
and for adding `-X utf8` it knows every delimiter bash takes (`<<\PY`, `<<'END OF FILE'`). The refusals still read only
the narrow delimiter form, so none got looser, save that a closing line `timeout` is no longer taken for a run of it.

- Other rewrites: the moved leading `timeout` never reaches a heredoc (a command with a new line after it is refused).
- The heredoc code of `variable-rm.py` is not shared: it finds only heredocs written to a file beside harmless commands
  and refuses in doubt, while this hook needs every heredoc.
- Checked: the new tests fail before the change and pass after; the hook's output for the real command form, run in Git
  Bash, writes the file and runs what follows; all 90 test files and the lint pass. Not checked: a live session on
  the new version (sessions load the hook from the main checkout).

Spend: <0.1% of the weekly limit, estimate; API: 0 USD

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

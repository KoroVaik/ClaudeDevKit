# The windows-traps hook adds -X utf8 itself

Source: retro of ClaudeDevKit, 2026-12-03 (item python-utf8-refusal), task line:
«windows-traps.py сам додає -X utf8 (allow + updatedInput) замість відмови; спершу перевірити updatedInput у claude 2.1.334».

## Goal
When a shell command runs Python without `-X utf8`, `plugins/dev-kit/hooks/windows-traps.py` rewrites the command
(PreToolUse `updatedInput`) and allows it, instead of refusing and costing the agent a retry.

## Success criterion
1. A live check shows that the installed Claude Code honours `updatedInput` from a PreToolUse hook for Bash and PowerShell.
2. With that confirmed: a python call without `-X utf8` runs with it added, no refusal; the hook's tests cover it.
3. If `updatedInput` is not honoured: no change to the hook; record the finding (facts file through dev-kit:facts-keeper) and report.

## Status
not started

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
done (dev-kit 0.1.170)

## Result
- Live check, Claude Code 2.1.335 (the plan named 2.1.334; the installed one is 2.1.335), `claude -p --model haiku` with a test
  hook that rewrote `MARKAAA` to `MARKBBB`: `updatedInput` is applied in Bash and PowerShell, with `permissionDecision:
  "allow"` and with none. With none, `mkdir MARKAAA` (no `--allowedTools`) was still refused, so the permission check runs
  on the rewritten call; with `allow` it ran with no prompt.
- So the hook returns `updatedInput` with no `permissionDecision`, not "allow + updatedInput" as the task line said:
  `allow` would skip the owner's permission prompts for every python command, a loosened guard.
- The real hook, live: `python -c "import sys; print(sys.flags.utf8_mode)"` printed 1.
- Facts recorded in `plugins/dev-kit/claude-facts.md` (dev-kit:facts-keeper); feature and tech docs updated.

Spend: ~0.2% of the weekly limit, estimate; API: 0 USD

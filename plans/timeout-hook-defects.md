# Two defects around the timeout ban

BACKLOG items (defects, picked by the Lead; no owner words):
1. «`long-commands.py:34` still asks for a time limit «inside the command», which leads to the refused `timeout` utility; `plugins/dev-kit/hooks/long-commands.py`.» Feature: docs/features/run-long-commands-in-the-background.md
2. «the `timeout` ban also refuses the word inside a quoted string (Job a102517b); `plugins/agent-kit/hooks/windows-traps.py` (`powershell_trap`).» Feature: docs/features/stop-the-known-windows-shell-traps.md

Success criterion: the long-commands hint no longer points to a limit inside the command (it matches agent-kit's «Background commands» rule: the limit is kept by the agent, not the `timeout` utility); the PowerShell trap passes `timeout` inside a quoted string and still refuses the utility call; tests for both; both BACKLOG items ticked.

## Spend

Spend: ~1% of the weekly limit, estimate; API: 0 USD

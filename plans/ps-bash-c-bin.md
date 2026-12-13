# A plugin bin command wrapped in bash -c from PowerShell

BACKLOG item (defect, picked by the Lead; no owner words): «the PowerShell hook refuses a plugin bin command but passes the same command wrapped in `bash -c` (L: Zhratva bd877e7f L205-L206).» Feature: docs/features/stop-the-known-windows-shell-traps.md

First find out what that wrapped call really does on this PC (which `bash` PowerShell finds, whether the plugin command runs, what L205-L206 of that Zhratva session show). If it fails or misleads, the hook refuses it too and points to the Bash tool, with a test. If it works, the item is not a defect: close it with that fact in BACKLOG and the feature file.

Success criterion: the item is closed one way or the other with the checked fact; tests green.

## Spend

Spend: ~1% of the weekly limit, estimate; API: 0 USD

Result: defect confirmed. In L: Zhratva bd877e7f L205 `Invoke-Expression 'bash -c "dev-kit-sessions archive ..."'` ran WSL bash (`execvpe(/bin/bash) failed`) and archived nothing, with no visible error to the agent. On this PC Git Bash comes first, so it worked here; PATH order varies. The hook now refuses a plugin bin command inside `bash -c` (agent-kit 0.2.5), with tests.

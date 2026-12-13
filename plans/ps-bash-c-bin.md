# A plugin bin command wrapped in bash -c from PowerShell

BACKLOG item (defect, picked by the Lead; no owner words): «the PowerShell hook refuses a plugin bin command but passes the same command wrapped in `bash -c` (L: Zhratva bd877e7f L205-L206).» Feature: docs/features/stop-the-known-windows-shell-traps.md

First find out what that wrapped call really does on this PC (which `bash` PowerShell finds, whether the plugin command runs, what L205-L206 of that Zhratva session show). If it fails or misleads, the hook refuses it too and points to the Bash tool, with a test. If it works, the item is not a defect: close it with that fact in BACKLOG and the feature file.

Success criterion: the item is closed one way or the other with the checked fact; tests green.

## Spend

(Manager keeps the spend line here.)

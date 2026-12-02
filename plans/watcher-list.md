# The watcher sees a new project lead without a restart

Owner's words: «ініціюй все що треба, мені всерівно» (2026-12-02, on enabling dev-kit and a Lead in the project Job).

Defect: `plugins/pult/scripts/watch-servers.ps1` reads `servers.psd1` once at its start (line 421) and `$CodeFiles` (line 364) does not hold it, so a new row (`L: Job`, e2a039d) is not watched (no HEAL, no wake, no move) until the watcher restarts for another reason. `plugins/pult/rules/hub.md`, "Projects in scope" says «add one row there and nothing else».

Success: a changed `servers.psd1` (that parses) reaches the running watcher by itself, checked by a test; a broken file leaves the old copy running; after the merge the watcher takes `L: Job` (checked in servers.log by the Lead).

Built: the watcher takes `servers.psd1` into its own-code check (`watch-servers.ps1`, `Test-CodeParses`), pult 0.1.49. Left: after the merge the Lead checks servers.log for WATCH-RESTART and `L: Job`, then deletes this file. The running old copy takes the new script through its own-code restart.

Spend: <1% of the weekly limit, estimate; API: 0 USD

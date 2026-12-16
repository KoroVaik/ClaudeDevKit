# test_watch_servers_heal fails only in the parallel run

Status: started 2026-12-16 by the Lead (defect seen twice on 2026-12-16).

Facts: «M: Помічник для пошуку витрат» (plans/spend-search-helper.md) and «M: Дизайнер бачить головне і додаткове» (plans/designer-entities.md): `test_watch_servers_heal` failed in the parallel run of tools/run-tests.py and passed alone. «M: Тести вартового падають» (plans/watch-tests-parallel.md) got three green parallel runs and saved no output of the failures.

Success criterion: the failure is caught with its output (run the parallel suite repeatedly in the background, save the output of a failing run), its cause found (shared files, ports, temp folders, timing), and fixed so the file is safe beside the others (or tools/run-tests.py runs it apart); ten parallel runs in a row green.

## Result

Caught (run 5 of 6, 2026-12-16): `test_hold_whose_pid_is_now_another_process_is_removed` (hold file left), plus `test_watch_servers_handoff` (2.58 s < 3 s). A three-file run (`run-tests.py heal handoff`) then failed `test_hung_heal_is_stopped_logged_and_the_loop_goes_on` every time (one HEAL-TIMEOUT, not two); alone it passed.

Cause (checked): watch-servers.ps1 set `$starting` when any powershell.exe on the PC ran `start-servers.ps1` without `-Only`. Another test's temp copy (test_start_servers_handoff and others) made the heal test's watcher think a full start runs: it reset the down count (no second heal) and skipped Clear-StaleHold. Fix: only a run of the watcher's own folder's start-servers.ps1 counts (every real launch - the Startup shortcut, restart-leads.ps1, stop-servers.ps1 - names that full path). The handoff test started its clock after `handoff go`, so a slow `go` ate into the warning time: the clock now starts before it.

Check: the three-file run green after the fix; three full parallel runs green (the Lead cut ten to three).

Spend: subscription only, no API calls.

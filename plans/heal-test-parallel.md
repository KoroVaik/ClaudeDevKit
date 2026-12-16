# test_watch_servers_heal fails only in the parallel run

Status: started 2026-12-16 by the Lead (defect seen twice on 2026-12-16).

Facts: «M: Помічник для пошуку витрат» (plans/spend-search-helper.md) and «M: Дизайнер бачить головне і додаткове» (plans/designer-entities.md): `test_watch_servers_heal` failed in the parallel run of tools/run-tests.py and passed alone. «M: Тести вартового падають» (plans/watch-tests-parallel.md) got three green parallel runs and saved no output of the failures.

Success criterion: the failure is caught with its output (run the parallel suite repeatedly in the background, save the output of a failing run), its cause found (shared files, ports, temp folders, timing), and fixed so the file is safe beside the others (or tools/run-tests.py runs it apart); ten parallel runs in a row green.

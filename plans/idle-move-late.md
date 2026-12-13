# The idle-move ask reaches a session after its cache expired

BACKLOG item (defect, picked by the Lead; no owner words), verbatim:

- [ ] Defect: the idle-move ask reaches a session after its cache expired (L: Prishch be4b4984 L374-L381), cause unknown; `plugins/pc-kit/scripts/watch-servers.ps1`.

Related fact: all 6 real idle moves in servers.log ended 52-57 min after the last turn (plans/idle-move-timing.md). Find the cause read-only first (servers.log, the watcher code, the Prishch transcript lines named). Do not stop, move or resume any live session to test.

Success criterion: the cause is found and fixed with a test, or, if it cannot be found from records, the item is left open with what was ruled out and one cheap logging line added that will show it next time.

## Spend

(Manager keeps the spend line here.)

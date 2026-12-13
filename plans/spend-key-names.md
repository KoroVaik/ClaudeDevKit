# Two API key defects in the spend reconcile

BACKLOG items (defects, picked by the Lead; no owner words), verbatim:

- [ ] Defect: the Console names the Zhratva key «Zhratva test Expired» while the log names it «Zhratva test», so reconcile shows «not logged» and «not in Console» for one key (30d to 2026-12-06: Console $95.08, log $64.14, about $31 not logged); `plugins/spend-kit/scripts/api_client.py` reconcile and the key name the Zhratva client logs.
- [ ] Defect: the Console key «Factorio» spent $0.95 in 30d to 2026-12-12 with no line in the spend log; find which project calls the API with it around the logging client (`plugins/spend-kit/scripts/api_client.py`).
  [Log and reconcile API spend](docs/features/log-and-reconcile-api-spend.md)

For the second item, finding the project is read-only work on this PC (other repositories are read, never edited or run); if the fix belongs to another project, write its entry there through the other-repo-editor helper or name it in the report.

Success criterion: reconcile matches a Console key whose name gained a suffix such as «Expired» to its log name, with a test; the Factorio spend source is named with the file that calls the API and the fix is done or handed over; both items ticked or left with the checked fact. No paid API call is needed.

## Spend

(Manager keeps the spend line here.)

Spend: ~1% of the weekly limit, estimate; API: 0 USD

## Result

- Zhratva: fixed in `reconcile` (status suffix stripped), test `test_reconcile_status_suffix`; item ticked.
- Factorio: no repository calls the API with that key; the only match is the Factorio mod ai-player-v3
  (anthropic provider via an outside bridge, likely on the TEXAS server; не перевірено). Item left open with the
  checked fact; the owner decides whether to revoke the key.

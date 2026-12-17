# test_pair fails after the readable screenshots build

Status: started 2026-12-17 by the Lead (defect seen by «M: Дві ідеї для правил відповідей», plans/ideas-1217.md).

Facts: on main after the merge of «M: Читабельні скріншоти» (plans/discuss-readable-shots.md, «Build»: the web-kit pair picture lost its title, labels centred and bold), test_pair fails in 2 cases about the arguments of the pair-picture tool. Not checked: whether the tests or the tool are wrong.

Success criterion: the cause found; the tests match the agreed behaviour of the owner (plans/discuss-readable-shots.md, «Owner's approval») or the tool is fixed to it; tools/run-tests.py green; web-kit version bumped if the plugin changes.

## Result (2026-12-17)

Cause: the tests were stale, not the tool. The approved build (discuss-readable-shots.md, «Owner's approval» item 2) dropped the pair's title, and pair.mjs now accepts and ignores --title; two tests still expected a missing or long --title to be refused. Replaced them with usage checks on a missing --out and a missing --right. No plugin change, so no version bump.

Spend: subscription only, API 0 USD.

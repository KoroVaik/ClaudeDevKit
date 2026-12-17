# Leftovers of the rules split into add-on plugins

Status: started 2026-12-17 by the Lead; owner: «Так» to «Запустити нову сесію «M: Залишки поділу плагінів»?».

BACKLOG item (remove it there when done):
- [ ] Rules organisation leftovers (code, not rule text): dev-kit scripts still call rules-kit, spend-kit and pc-kit by name (`sessions.py`, `records/`); add-on to add-on links (rules-kit <-> spend-kit, pc-kit -> web-kit/unity-kit); the web-kit entry of `migrations.md`; add-on pointers inside `claude-facts.md` entries.
  [plans/rules-org-talk.md](plans/rules-org-talk.md)

Success criterion: each named link is removed or goes through a slot or a check that the add-on is there, so dev-kit works with an add-on missing; full tests green; touched plugins bumped with release marks. A link that must stay is listed with its reason here.

## Result (M: Залишки поділу плагінів, 2026-12-17)

Spend: ~1% of the weekly limit, estimate; API: 0 USD

Most of the item was already built by M: rules-org-leftovers (2026-12-13, `scripts/slot_plugin.py`): every dev-kit,
rules-kit, spend-kit and pc-kit call to another plugin goes through a slot and degrades when it is missing (investigator
read every call site). Done here:
- pc-kit watcher: limit notices are skipped quietly when no paid-api plugin is installed (was a WARN each start).
- dev-kit records `schema.sql` / `views.sql` comments, spend-kit `limit_notices.py` doc: neutral slot words.
- `claude-facts.md`: the one add-on pointer (a pc-kit version) is neutral (facts-keeper).
- `migrations.md`: its web-kit entry already names no plugin ("the web design plugin"); left as is.
Links that stay, with reason:
- `slot_plugin.py` `OLD_ENV` (all copies): old env names kept for running setups (spec of rules-org-leftovers).
- `record_events.py` THROWAWAY env names, watcher parameters `-SpendKitDir/-RulesKitDir`: names of env/params, no load.
- `tools/lint.py` loads rules-kit's `subscriptions.py`: repo tooling, not a plugin; guarded when missing.
- release history text in `releases.json`.
Not covered: no test runs dev-kit with an add-on folder missing (each call site's None path was read, not run).

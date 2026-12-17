# Leftovers of the rules split into add-on plugins

Status: started 2026-12-17 by the Lead; owner: «Так» to «Запустити нову сесію «M: Залишки поділу плагінів»?».

BACKLOG item (remove it there when done):
- [ ] Rules organisation leftovers (code, not rule text): dev-kit scripts still call rules-kit, spend-kit and pc-kit by name (`sessions.py`, `records/`); add-on to add-on links (rules-kit <-> spend-kit, pc-kit -> web-kit/unity-kit); the web-kit entry of `migrations.md`; add-on pointers inside `claude-facts.md` entries.
  [plans/rules-org-talk.md](plans/rules-org-talk.md)

Success criterion: each named link is removed or goes through a slot or a check that the add-on is there, so dev-kit works with an add-on missing; full tests green; touched plugins bumped with release marks. A link that must stay is listed with its reason here.

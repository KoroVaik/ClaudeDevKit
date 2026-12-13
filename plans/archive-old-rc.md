# Old phone entries left after a session respawn

BACKLOG item (defect, picked by the Lead; no owner words), verbatim:

- [ ] Defect: `dev-kit-sessions archive` archives only the stored Remote Control id; a session whose id changed (respawn) leaves an old entry on the phone, and a `claude remote-control` test server a Manager starts is never archived (2026-12-11: «Interaction: Проба PC Service з телефона», «Проба PC Service» stayed in the phone list; archived by hand; «Проба PC Service» was still active after that hand archive, and the Lead's own move at 00:58 left its old «L: ClaudeDevKit» entry active beside the new one, both archived by the Lead at 01:00). `plugins/dev-kit/scripts/sessions.py` cmd_archive.


Success criterion: archiving a session also archives every earlier Remote Control id it had (respawn, move), and a test Remote Control server a Manager starts is archived at its close; tests cover both; the BACKLOG item is ticked. A live check on the phone is not needed (BACKLOG has its own live-check item).

## Spend

Spend: ~1% of the weekly limit, estimate; API: 0 USD

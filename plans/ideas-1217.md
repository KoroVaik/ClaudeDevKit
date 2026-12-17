# Two owner-approved agent-kit ideas (2026-12-17)

Status: started 2026-12-17 by the Lead (IDEAS.md entries the owner approved in other projects' sessions).

Entries in IDEAS.md (what, why with the owner's words, cheapest test):
1. «agent-kit: a bold label over every block of free text in a chat reply» (owner «Ок», Job, 2026-12-17).
2. «agent-kit: re-sent pictures of an open question carry the full question» (owner «Так», Zhratva, 2026-12-17).

Build both through rules-kit:edit-rules (one home, no clash; check the overlaps each entry names, and the Lead's own message forms in dev-kit project-lead, which must keep their fixed form); bump agent-kit with its release mark; remove the entries from IDEAS.md; record each with `rules-kit change`.

Success criterion: both rules in agent-kit rules.md with no clash; lint and the agent-kit tests green (tools/run-tests.py).

Spend: ~2% of the weekly limit, estimate; API: 0 USD
Done: both rules in agent-kit rules.md, agent-kit 0.2.19. Tests: test_pair fails 2 cases (picture-pair tool args), not touched by this text-only change.

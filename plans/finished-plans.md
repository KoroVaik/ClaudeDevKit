# Clean up finished plans

Status: started 2026-11-29 by L: ClaudeDevKit.

Owner's words: «так» to «Запустити нову сесію «M: Чистка завершених планів»? (зникнуть старі плани, а причини рішень перейдуть у документацію)».

Source: docs item C:/Users/korov/.claude/dev-kit/claudedevkit-ff941a2990/docs-items/finished-plans.md (read it).
About 50 finished plans stay in plans/, and about a hundred references (skills, plugins/dev-kit/claude-facts.md,
sessions.py, features) point at them.

Work: for each finished plan, move its Why into the feature it belongs to and rewrite every reference to point
there; move the two open points of limit-spend (around lines 210-215) into the Open list of the feature
catch-wasted-work; then delete the finished plans. Keep plans still in progress (check each status) and this file.

Success criterion: plans/ holds only work in progress; a grep over the repo finds no reference to a deleted plan;
lint, docs check and unit tests pass; the docs item's status is fixed.

## Result (2026-12-02)

- Every finished plan's reason is in its feature; references rewritten (pointers only, no rule changed); 55 plan files deleted.
  Kept: logging-and-wakes (point 5 not built) and this file. weekly-retro-owner is built (3e2465a), so it went too.
- Open points of limit-spend: the Pult move is in Open of catch-wasted-work; the investigator point is already decided in
  the owner's global rules (2026-11-29), so it is not listed.
- Not done: the owner's global `CLAUDE.md` still names plans/role-names.md; its home is now
  `docs/features/hand-work-to-the-project-lead.md`, "Roles". No version bump: pointers and comments only.
- Stale, not touched: `tools/tests/test_retro.py` about line 1247 docstring (critical line starts a retro out of turn).

Items found in the deleted plans and not in any feature's Open (git keeps the plans; not checked against BACKLOG):
- Defects: a Lead move cut after `/clear` may leave an empty-context Lead with the marker kept; an errored but delivered send
  may reach the Lead twice; `test_clear_turn_that_does_not_end_in_time...` may be flaky under load; a `.cmd` written by a
  shell command is neither guarded nor recorded; `restart-leads.ps1 -Ask` does not ask a busy Lead for an extension-only
  change; `fixes.py` assumes `main`.
- Not tested live: credit helper sign-in cycle, the owner's look at the app list, a PC reboot heal, a limit stop, a real Pult
  relay, message delivery to a default-mode owner session or the hub, the Prishch screen-review replay, the move's turn under 60 min.
- For the owner later: the all-projects report's 7-day default.

Spend: ~1.3% of the weekly limit, estimate; API: 0 USD

# Clean up finished plans

Status: started 2026-11-29 by L: ClaudeDevKit.

Owner's words: «так» to «Запустити нову сесію «M: Чистка завершених планів»? (зникнуть старі плани, а причини рішень перейдуть у документацію)».

Source: docs item C:/Users/korov/.claude/dev-kit/claudedevkit-ff941a2990/docs-items/finished-plans.md (read it).
About 50 finished plans stay in plans/, and about a hundred references (skills, plugins/dev-kit/claude-facts.md,
sessions.py, features) point at them.

Work: for each finished plan, move its Why into the feature it belongs to and rewrite every reference to point
there; move the two open points of plans/limit-spend.md (around lines 210-215) into the Open list of the feature
catch-wasted-work; then delete the finished plans. Keep plans still in progress (check each status) and this file.

Success criterion: plans/ holds only work in progress; a grep over the repo finds no reference to a deleted plan;
lint, docs check and unit tests pass; the docs item's status is fixed.

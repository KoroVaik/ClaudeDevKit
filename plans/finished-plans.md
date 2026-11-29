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

## Paused 2026-11-29 (weekly limit, resumes Wed 16:00)

Where it stopped: a sonnet coder was in step 2 - adding each finished plan's Why into features (lead-messages-to-the-owner was next) and rewriting references; edits so far are in the WIP commit (features, claude-facts.md, manager and project-lead skills, .claude/dev-kit.md). No plan file deleted yet; the classification table was not saved.

To continue:
1. Classify plans/*.md: keep "started"/"discussion"/not-yet-built plans and any whose origin/c/<name> branch has commits not in main; the rest are finished.
2. Review the WIP diff, then finish moving Why into features and rewriting every reference to a finished plan.
3. Move the two open points of plans/limit-spend.md (lines ~210-215) into the Open list of catch-wasted-work (check whether the WIP already did).
4. git rm finished plans; grep for their names finds nothing; lint, unit tests, docs check pass; set the docs item status to fixed.

Spend: ~1% of the weekly limit, estimate; API: 0 USD

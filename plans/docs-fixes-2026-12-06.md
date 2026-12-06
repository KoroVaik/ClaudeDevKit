# Docs fixes from the weekly docs run of 2026-12-06

Status: done 2026-12-06 («M: Docs 2026-12-06»), waits for the Lead's merge.
Spend: ~0.6% of the weekly limit, estimate; API: 0 USD

Source: the weekly session «Docs: ClaudeDevKit» (merged 2026-12-06). Item files: C:/Users/korov/.claude/dev-kit/claudedevkit-ff941a2990/docs-items/ (list them with `dev-kit-docs items`).

Fix each item and set its `status:` to `fixed`:
- open: backlog-word-caps-block, catch-wasted-work-stale, check-the-look-builder-notes, finished-plans, glossary-new-features, hand-work-known-limits, idle-wake-cost-old-names, lead-templates-two-homes, progress-in-flight-stale, word-caps-feature-gaps.
- owner (the Lead decided: bring the feature text in line with what the code does, no product choice): take-over-feature-stale, test-marks-feature-gaps.

An item whose fix would change behaviour or a product rule (not only the text): ask the Lead, do not fix it.
Success: every listed item is `fixed`, `dev-kit-check-docs` passes.

## Result (2026-12-06)

All 12 items `fixed`; `dev-kit-check-docs` 0 errors; lint 0 errors. 32 finished plans deleted (reasons moved into feature
docs, links retargeted); kept: wait-estimates, mailbox (trimmed), pc-service-title, retro-report-talk. The backlog
item was fixed by the Lead on main (2bede6f). New BACKLOG entries: «Tests with fixed dates that expire», «new-feature
still asks up to 3 numbered questions at once». dev-kit 0.1.191 (routine). Not run: test_watch_servers_wake after the
comment-only edits of the plan cleanup (the full suite ran on the earlier commits).

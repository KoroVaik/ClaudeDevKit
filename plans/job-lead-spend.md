# Critical retro item: L: Job token spend

Status: started 2026-12-11 by L: ClaudeDevKit on «retro due: critical».

Item (rules-kit items, «Priority: token problems», set spend-kit): «L: Job (66c46395) | token spend | 2026-12-10: spent 2.0% of the weekly limit (12.3M units); critical».

Task: find where that session's spend went (transcript of L: Job 66c46395 in C:/Users/korov/.claude/projects/C--Users-korov-MyRepositories-Job/, the store of records, plugins/dev-kit/records.md), name the cause in a dev-kit, spend-kit or rules-kit rule or tool, and fix it as a retro fix: same approver (rules-kit:approver, opus), replay (rules-kit:replayer) and spend cap (rules-kit budget) as the retro skill's step 4 and «Spend cap». A cause in Job's own rules is not fixed here: write it to Job's lead as a ДО ВІДОМА letter. Record the outcome on the item (rules-kit mark).

Success criterion: the cause named with transcript lines; a fix approved and replayed, or the item marked with why no fix.

## Outcome (2026-12-11)

- Cause: Opus Lead 66c46395 ran 254k-445k context all day (95.9M cache reads, 98% of the day); `fill --self` ran only at L1111 and L3336 (OVER 44%), never while crossing 0.33 at ~L2821. Wakes: tool chains 58M, ~40 session messages 12.9M, hourly alert-push cron 6.0M.
- Kind: ignored rule (project-lead/SKILL.md:1146), so no wording fix: dev-kit item `lead-fill-self-skipped` handed with task: watcher sends `handoff requested` itself when a Lead's SIZE line passes 0.33.
- spend-kit item `job-lead-token-spend` marked handed.
- Job's own cron (`.claude/dev-kit.md:41`, hourly incl. night): ДО ВІДОМА letter sent to L: Job.
- Spend: subscription only, no API calls.

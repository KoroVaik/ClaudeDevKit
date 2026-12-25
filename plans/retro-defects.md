# Defects and tasks the retro of 2026-12-25 handed over

Status: started 2026-12-25 by the Lead.

Goal: build the four items the retro handed over and the five defects it filed in [BACKLOG.md](../BACKLOG.md) on 2026-12-25 (the ones marked
`(retro)`). They are defects and small rule fixes; the owner is not asked about them.

Handed items (each commit of an item carries the trailer `Retro-Item: <set>/<key>`; a rule edit is also recorded with
`rules-kit change --item <key> --set <set>`):

1. `rules-kit/reader-flags-ordered-ack`: `plugins/rules-kit/agents/message-reader.md`, `bare ack`: do not count a «picked up» answer that the
   start order itself requires. The retro's approver approved it; no replay case exists.
2. `dev-kit/manager-cost-uncertainty`: drop «about a third» in `plugins/dev-kit/skills/manager/SKILL.md` (about line 481) and
   `docs/features/state-cost-as-a-share-of-the-weekly-limit.md` (about line 13): it is now ~20%, see
   `docs/findings/token-weights-and-weekly-limit.md`; the link from the skill is marked "in the plugin repo".
3. `rules-kit/replay-empty-part` (handed 2026-12-17, never tied to a build): the replay picks an empty root part.
4. `rules-kit/talk-status-line-as-reply` (handed 2026-12-17, never tied to a build): the talk scan takes a status line as the reply.

For 3 and 4 BACKLOG.md holds no defect any more: first check in the code and git history whether they were already fixed. Fixed:
tie that commit to the item with `rules-kit link`, build nothing. Not fixed: fix it.

Backlog defects: the coder subagent that gets all agent-kit rules again after a compaction; the mistake-form hook on plain agreement;
the check verdict «not better» on a shared cost and on 0 of 20 against 0 of 20; the talk scan's «на що» and «що це за»; two notices in one second.

## Success criterion

- Each script or hook defect: its cause is confirmed on the real case first, a test fails before the fix and passes after.
- The mistake-form hook still catches a real admission («моя помилка», "I missed").
- Built items leave BACKLOG.md; an item that cannot be proven or fixed stays there with what was found.
- The repository's checks and tests pass; plugin versions and release marks are set as the profile says.

## Spend

None yet.

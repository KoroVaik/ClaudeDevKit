# A «Design:» session says what it takes before it fixes it

Task «M: Беру айтем приходить вчасно», 2026-12-18. From the defect in [the backlog](../BACKLOG.md); the evidence:
[live-checks.md](live-checks.md), row 1.

## Now

The rule (`plugins/dev-kit/skills/project-lead/design.md`, "Two messages per item") asks for two messages per item: «Беру
айтем» with a shot at the start, «Пофіксив» with a shot after the fix. In Zhratva on 2026-12-18 the first one came on time
for 1 item of 5: twice it was missing, twice it came after the fix.

## Wanted

- Find the cause first: did those sessions load the rule (its version against the session's start), and what stood
  between the owner's message and the fix. A session that never had the rule is no failure of the rule.
- If the rule alone is not followed: the smallest help that works. First idea, to be judged: at the first edit of a
  front-end file after an owner message with no «Беру айтем» picture sent since, the hook of a «Design:» session gives one
  reminder, without blocking the edit. The wording of the rule may also be the cause (the order of the steps is only
  implied).
- No new sign for the owner, no extra messages, and no reminder for a small follow-up of the item already taken.

## Success criterion

A replay over the three transcripts: the reminder would have come for the items with no start message or a late one, and
not for the item done right. Tests for both. With a rule-only fix: the reason why it is enough.

## Also

Remove the defect from BACKLOG.md, or leave a live check there in its place.

## Result (2026-12-18)

- Cause: all three sessions had read the full rule before the edits (design.md in the tool results at 16:11, 17:15 and 19:00
  local), so it was not a missing rule. The text did not say "before the first edit"; the skipped items were mostly
  taken on the owner's «так» or «роби» to a question, the late ones batched with the fix at the end of the turn.
- Change (dev-kit 0.1.296): the rule names the moment and those items; the hook `design-start.py` reminds once at an item's
  first front-end edit and never blocks. Nearly all edits there run through shell scripts, so it reads commands too.
- Replay (UTC): a reminder at 15:13 and 17:41 (late), 15:21, 16:59 and 18:04 (missing); none for the item done right (17:47)
  and none in the variant tuning 17:11-17:32. Four more came for new remarks after a «Пофіксив» with no start message
  (17:07, 18:13, 18:17, 18:26, all real misses the earlier count left out).
- Limits: the reminder arrives with the first edit's result, so the shot is the last one from before it. If he moves to
  another item while one is open, with no «Пофіксив» between, no reminder comes. Not tested in a live session.

Checks: lint and docs check pass; the whole suite passed but for `test_no_addon.py`, whose table of sample calls lacked
the new hook's tools; added, and it passes; rule review: no confident problem, one doubt fixed (two edits sent at once).

Spend: ~0.2% of the weekly limit, estimate; API: 0 USD

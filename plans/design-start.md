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

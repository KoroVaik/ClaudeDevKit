# The app's «waits for you» dot on a lead that asks nothing

Task of «M: Крапка «чекає на тебе»», from [BACKLOG.md](../BACKLOG.md) (the item that starts «Check from 2026-12-31 (leads on dev-kit 0.1.348 or later)»).
Feature: [The Lead's messages to the owner](../docs/features/lead-messages-to-the-owner.md).

## What to find out

Of the leads' messages with no question and no request to act, how many got the dot (`blocked` in `~/.claude/jobs/*/timeline.jsonl`). Before, 2026-12-18 to 24: 45 of 102 with
a «Чекає на тебе» line on a talk, 8 of 158 with other statuses. Count by the date inside each record, only leads on dev-kit 0.1.348 or later, only messages that reached the owner.
A useful extra cut: which words stand in the messages that still got the dot («Чекає:», «Можна зробити:», «Відкриті розмови»).

## What to do with it

- The dot is rare now (about the 5% of the other statuses, or less): write the figure into the feature or `plugins/dev-kit/claude-facts.md`, remove the backlog item.
- Still often: name the words behind it, propose the smallest wording change; a rule goes through the approver of the edit-rules slot. A change of what the owner reads in a fixed line goes to the Lead first.

## Success criterion

A figure with its number of cases and period, compared with the one before, and the backlog item closed or replaced by a concrete change.

## Result (2026-12-31)

Done: the dot is rare now, no rule change. The figure stands in the feature; the backlog item is removed.

| Replies of the leads | 2026-12-18 to 24 | From each lead's first start on the new rule (2026-12-24, 20:51 to 2026-12-25, 02:45) to 2026-12-31, 00:35 |
|---|---|---|
| status messages with no question or request | 44 of 240 (18%) | 5 of 133 (4%) |
| other replies with no question | 9 of 89 | 3 of 128 (one asks for a screenshot, one is a pause line, one the host's limit notice) |
| «Без змін» | 9 of 272 | 4 of 170, each after a reply that already had the dot |
| with a question or a request | 190 of 213 | 165 of 196 |

- Words: «Відкриті розмови» 5 of 80, all five also with a «Чекає:» line that calls the owner («твоє слово» or «на твоє «запускай»»);
  «Можна зробити:» 0 of 35, «Стан проєкту» 0 of 19 (both over replies with no question).
- Counted by the date in each timeline record; a repeated record of one reply counts once; every reply was found in the lead's transcript.
- Limits: `blocked` is taken for the dot, a link that is inferred (`plugins/dev-kit/claude-facts.md`); the kinds were told apart by a script, by their fixed words.

Spend: <0.1% of the weekly limit, estimate; API: 0 USD

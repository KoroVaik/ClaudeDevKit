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

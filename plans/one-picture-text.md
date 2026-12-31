# A single picture stands under its text

Task of «M: Текст над однією картинкою», the backlog defect «a reply with one picture often has no text over it». Rules: agent-kit's «Answering», «Order with pictures»
(`plugins/agent-kit/rules.md`). Feature: [One look for service lines](../docs/features/one-look-for-service-lines.md). The owner asked for this order himself (2026-12-27).

1. Count: replies with one picture sent to the owner in sessions started on agent-kit 0.2.76 or later: how many had the picture before its text, and what stood there instead.
   Two known cases: `4c1050c9`, `8fff4eb6`. Name the number of replies looked at.
2. The cause for each: the picture was sent as the last tool call before the text, the text was longer than the app shows after a tool call, or the rule was not clear.
   The line over a picture must fit 90 characters, so the check must not ask for more.
3. Rare or harmless: say so with the figure and close the item. Else the smallest fix that can be proved on these replies: a script (an existing hook such as `lead-reply-form.py`
   or the caption hook, with a hint at the moment of sending) before more rule text. No hook that sends a finished reply back for this alone: it would show him the picture twice.
4. A rule edit goes through the approver of the edit-rules slot.

Success: the count, the cause, and either a fix that a replay on the same replies shows to work, or the item closed with its figure.

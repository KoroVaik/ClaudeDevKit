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

## Result

- Count (agent-kit 0.2.76 or later, sends of 2026-12-30): 17 replies with pictures in 5 sessions, 5 of them with one picture (`4c1050c9`: 4, `8fff4eb6`: 1). In all 5 the picture came before its text. The 12 others held sets.
- What stood in its place: nothing. In 3 the picture was the turn's very first output, in 2 only silent tool calls came before it. No narration block, so no text was lost by the app. All 5 turns were
  opened by a helper's notice (the check of the picture), and the answer was written whole after the picture.
- Cause: not the 90 characters and not the app. The sessions sent the picture as the last tool call and wrote the answer once after it. Why they passed over the rule: not proved.
- The owner did not remark on the order in these talks; he asked for it himself on 2026-12-27, so the item is not closed as harmless.
- Fix: `plugins/agent-kit/hooks/picture-text.py` refuses such a picture once, before it is sent, and asks for one line of at most 90 characters. No rule text changed.
- Replay on the same replies: 5 of 5 single pictures refused, 30 of 30 pictures of the sets go. Live (3 throwaway background sessions, Opus): the refused picture came once, under a line of 60 characters; a set of
  two went with no refusal; a session that wrote its line by itself was not stopped.
- Not tested: the look on the phone; the effect in the owner's own talks (backlog, "Check live").

Spend: ~0.1% of the weekly limit, estimate; API: 0 USD

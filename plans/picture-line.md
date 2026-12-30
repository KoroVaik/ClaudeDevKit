# The line of text over a set of pictures

Task of «M: Рядок над картинками», the backlog defect «a set of pictures goes to the owner with no line of text over it» (1 of 11 replies had it).
Rules: agent-kit's «Answering», «Order with pictures» (`plugins/agent-kit/`). Feature: [One look for service lines](../docs/features/one-look-for-service-lines.md).

1. First settle whether the line is needed now that each picture carries its caption and the last text holds the conclusion: why the rule was made (the owner's words in the feature and git log), what he
   loses without it, whether he remarked on it in the replies that lacked it. Take no answer as given: the defect may be the rule itself.
2. Not needed: make the rule smaller, so it asks only for what helps him. Needed: find why sessions skip it (rule text, or the app dropping text after a tool call) and mend that; a check by script
   before more rule text.
3. A rule edit goes through the approver of the edit-rules slot. A change that removes what the owner himself asked for comes to the Lead first, with his words.

Success: one verdict with its records, the rule and the feature say the same, and a check on past replies shows the new rule is met or can be checked. The backlog item is closed or replaced.

## Verdict

The defect was the rule: a set of pictures needs no line of text over it.

- Case: the backlog defect; no complaint of the owner's. Records read: all 41 replies with pictures sent 2026-12-29 to 2026-12-30. In the sessions on agent-kit 0.2.76 or later 12 replies held two or more
  pictures, 11 with no line over them. His next message after them is about the content of the pictures, never about a missing explanation (some have no next message of his, so silence is weak proof).
- His words behind the order are about a lesson, where a picture explains a text: «було б круто, щоб ти в кінець додала малюнок, бо він відноситься до кінця тексту, а не до початку», «я просив ще з самого початку, що малюнок після тексту краще надавати» (2026-12-27),
  «це в рази зручніше читати». That part stays. The line over a set was added by the session that wrote the rule; he never asked for it. On text beside pictures: «я хочу, щоб ти писав менше тексту в описах до фото
  [...] Це все дуже розмиває мій фокус» (2026-12-24).
- Against: once (session `fbdbd111`, 2026-12-30, five food photos on older rules) he wrote «а в чому питання? Ти накидав мені якогось смітника. А що я тут маю робити?». The captions there did not name the
  dish and the question was unclear; a caption must name the subject already. A line over the set could have helped there; not proved either way.
- Idea: only pictures compared as one set need no text over them. A single picture stays under its text, as before (the first version freed it too; the approver rejected that by his words above).
- Same topic elsewhere: `plugins/web-kit/browser-checks.md`, "More than two items" (a line per separate item: agrees), `dev-kit:project-lead` SKILL.md and `design.md` (a text over a picture is allowed: agrees),
  hooks `step-notes.py`, `lead-reply-form.py` (they only allow such a text: no change). No duplicate, no conflict.
- Check on past replies: the 12 sets all fit the new wording. Not tested: separate items in one reply, none was sent in that time.
- Seen beside it, not changed: replies with one picture often lack a text over it too (`4c1050c9`, `8fff4eb6`), which the rule still asks for.

Spend: ~0.1% of the weekly limit, estimate; API: 0 USD

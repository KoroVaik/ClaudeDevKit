# The line of text over a set of pictures

Task of «M: Рядок над картинками», the backlog defect «a set of pictures goes to the owner with no line of text over it» (1 of 11 replies had it).
Rules: agent-kit's «Answering», «Order with pictures» (`plugins/agent-kit/`). Feature: [One look for service lines](../docs/features/one-look-for-service-lines.md).

1. First settle whether the line is needed now that each picture carries its caption and the last text holds the conclusion: why the rule was made (the owner's words in the feature and git log), what he
   loses without it, whether he remarked on it in the replies that lacked it. Take no answer as given: the defect may be the rule itself.
2. Not needed: make the rule smaller, so it asks only for what helps him. Needed: find why sessions skip it (rule text, or the app dropping text after a tool call) and mend that; a check by script
   before more rule text.
3. A rule edit goes through the approver of the edit-rules slot. A change that removes what the owner himself asked for comes to the Lead first, with his words.

Success: one verdict with its records, the rule and the feature say the same, and a check on past replies shows the new rule is met or can be checked. The backlog item is closed or replaced.

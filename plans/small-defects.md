# Four small items of the backlog

Status: not started. Started by the Lead, 2026-12-24, from [BACKLOG.md](../BACKLOG.md), whose entries hold the details and the feature links:

1. Defect: the stored active time of a task counts a continued helper from its launch to its last message, idle hours included
   (view `active_spans`, `plugins/dev-kit/scripts/records/views.sql`).
2. Defect: the weekly API credit check records the known key «Factorio» as a defect each time
   (`plugins/spend-kit/skills/spend/SKILL.md`, the weekly check).
3. Defect: the word cap hook counts each sentence of a list item apart (`plugins/agent-kit/hooks/word-caps.py`).
4. Rule: a recommendation between approaches is weighed on every quality the project's goal names
   (`plugins/agent-kit/rules.md`, "Check before you act or agree"). The owner approved the idea on 2026-12-24 («3 так», session
   «Discuss: Підхід до фізики шкіри» of Prishch). His words: «Тобто для тебе показником якості є те чи це гальмує гру? Дивний
   куоліті гейт». The entry's open doubt is decided by the Lead: do not add "an approach is not closed while a main quality is not
   compared"; "not compared" in the reply is enough.

Success:

- 1: a helper continued hours later adds only its active stretches; the Manager of the 14 hours gets a plausible time; a test covers it.
- 2: the check skips the known key and still reports an unknown `not logged` key.
- 3: a list item of two 15-word sentences is reported, an item of one is not; a test covers both.
- 4: the bullet is in the rules, reviewed as the edit-rules skill says, with no clash with the rules on reply length.

When done: remove the four entries from BACKLOG.md and this file.

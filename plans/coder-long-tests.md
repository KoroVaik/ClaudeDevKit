# A coder cannot wait for a long test

Spend: ~0.2% of the weekly limit, estimate; API: 0 USD.

Status: built 2026-12-02 (dev-kit 0.1.157), reviewed by rule-reviewer, waits for the merge.

Task line of the retro (Retro: ClaudeDevKit, 2026-12-02), verbatim: «кодер не може чекати довгий тест (немає Monitor, sleep заблоковано): у брифі кодера давати тести до 170 с або запускати довгий тест викликачу.»

Retro's note: an approver rejected a rule line for the coder to wait out long tests, because the system moves a run to the background by itself after 180 s, so that line does not remove the cause. Records: the retro report of 2026-12-02 and `rules-kit list`.

Success criterion: what a coder is told to run ends within its limit, and a longer test is run by the caller; the rule edits pass `rules-kit:edit-rules`.

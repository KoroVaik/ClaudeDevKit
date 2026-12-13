# A check that reminds to decide whether a dictated message without «?» is a question or an answer

Source: the retro of ClaudeDevKit, 2026-12-13, `task:` line: «перевірка, що на диктованому повідомленні без «?» нагадує вирішити, питання це чи відповідь (item dev-kit/dictated-question-as-decision)». Pass `--item dev-kit/dictated-question-as-decision` to `rules-kit change`.

Background: the rule is already in agent-kit's rules («Answering»: a dictated message may lose its punctuation, its "?" most of all; judge from meaning whether it asks or states; when unsure, ask a reading check). The case: 2026-12-13, «Discuss: Кнопка відгуків у Симуляторі» (Zhratva), a dictated question with no "?" was recorded as an accepted decision.

Success criterion: a hook (or extension of an existing one) gives the session a short reminder when the owner's message looks like a dictated question without «?» (decide question or statement; when unsure, ask a reading check), with few false reminders on plain answers like «так»; tests cover both kinds.

## Spend

Spend: ~1% of the weekly limit, estimate; API: 0 USD

## Done

Hook `plugins/agent-kit/hooks/dictated-question.py` (UserPromptSubmit): no «?», 3+ words, a question word at a sentence start or «чи» anywhere -> reminder to judge question or statement, reading check when unsure. Tests: `tools/tests/test_dictated_question.py`. agent-kit 0.2.6. Full suite and lint pass (one earlier flaky failure, clean on rerun).

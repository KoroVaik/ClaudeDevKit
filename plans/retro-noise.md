# Noise in the retro's checks

Status: started 2026-12-16 by the Lead (three BACKLOG defects found by «Retro: ClaudeDevKit», 2026-12-16).

BACKLOG items:
1. The talk yes-no check flags good replies: the «Відповідь:» label hides the yes or no, «яких», «скіки» and «як же» are not read as questions (`plugins/rules-kit/scripts/talk.py:96-100,200`).
2. Duplicate work counts daily runs and reads of shared rule docs as repeats (`plugins/spend-kit/scripts/signals.py:483-489`).
3. The retro check output lists the same sessions under every item, about 2000 lines for 48 sessions (`plugins/rules-kit/scripts/retro_items.py:476`).

Success criterion: each has a test that fails on the old code and passes on the new; the three BACKLOG items are closed; plugin versions bumped with release marks; tests green (tools/run-tests.py).

Done 2026-12-16: rules-kit 0.1.39 (talk.py: «Відповідь:»/«Answer:» label stripped before the yes-no test; «яких», «скіки», «скіко» are question words, «як/що же» asks; retro_items.py check: a session list repeated by a later item prints «the same sessions as <item>»), spend-kit 0.1.22 (signals.py: a same-task launch 12 h or more after the earlier one is a new run, not a repeat; a `.md` in a `docs` folder under `plugins/` or `.claude/` is a shared rule doc). Each fix has a test that fails on the old code (test_parts, test_spend_signals, test_fixes). BACKLOG items closed. Full run green except the release-mark test, then fixed and rerun green.
Spend: subscription only, no API calls.

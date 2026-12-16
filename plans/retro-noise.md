# Noise in the retro's checks

Status: started 2026-12-16 by the Lead (three BACKLOG defects found by «Retro: ClaudeDevKit», 2026-12-16).

BACKLOG items:
1. The talk yes-no check flags good replies: the «Відповідь:» label hides the yes or no, «яких», «скіки» and «як же» are not read as questions (`plugins/rules-kit/scripts/talk.py:96-100,200`).
2. Duplicate work counts daily runs and reads of shared rule docs as repeats (`plugins/spend-kit/scripts/signals.py:483-489`).
3. The retro check output lists the same sessions under every item, about 2000 lines for 48 sessions (`plugins/rules-kit/scripts/retro_items.py:476`).

Success criterion: each has a test that fails on the old code and passes on the new; the three BACKLOG items are closed; plugin versions bumped with release marks; tests green (tools/run-tests.py).

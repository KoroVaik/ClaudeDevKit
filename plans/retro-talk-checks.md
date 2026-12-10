# Retro tasks: talk checks

Status: started 2026-12-10 by L: ClaudeDevKit from the ГОТОВО of Retro: ClaudeDevKit (2026-12-10).

1. The talk check flags a reply to a «чому» that has a question block and no cause.
2. A check in Discuss sessions: after the owner says he does not understand, the next answer must be one worked example.

Both live in rules-kit's talk scoring (plugins/rules-kit/scripts/). Success criterion: each check flags a real past case from transcripts and passes a good one, shown by a test; release marked routine.
- Spend: ~1% of the weekly limit, estimate; API: 0 USD
- Done: checks `why no cause` and `no example` (Discuss only) in plugins/rules-kit/scripts/talk.py, filter in retro.py; tests from real cases in tools/tests/test_parts.py; rules-kit 0.1.23 routine.

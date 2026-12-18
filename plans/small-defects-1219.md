# Four small defects of the retro, the spend scan and the self-push

Task of the Lead, 2026-12-19, from four items of BACKLOG.md (the owner's words: none, the items came from retro runs and
sessions). They touch different files; fix each from its cause.

1. The retro counts every problem at a tool-only place (any Bash refusal) as a return of a fixed item, so working fixes
   read "not better" (`plugins/rules-kit/scripts/fixes.py`, `returned_count`).
   [Fix agent problems in the retro](../docs/features/fix-agent-problems-in-the-retro.md)
2. Repeated headless browser steps of testers are logged as "repeated call" problems (`plugins/rules-kit/scripts/packets.py`,
   next to the background exclusion). [Same feature](../docs/features/fix-agent-problems-in-the-retro.md)
3. Helper runs that differ only by a number word ("batch one", "batch two") are counted as redone work
   (`plugins/spend-kit/scripts/signals.py` compares digits only). [Catch wasted work](../docs/features/catch-wasted-work.md)
4. `dev-kit-self-push mark` with a Cyrillic session name ends with a UnicodeEncodeError after it set the mark
   (`plugins/dev-kit/scripts/self_push.py`, the print in `main`; the plugin's other commands set UTF-8 output).
   [Push fewer times](../docs/features/fewer-pushes.md)

## Success criterion

For each defect a test that fails on the old code and passes on the new one; a real repeat is still counted in 1-3; the
tests of the touched scripts pass; the four items leave BACKLOG.md.

## Out of scope

The split of `test_watch_servers_wake.py`, and any new retro or spend rule.

## Result

Spend: ~0.3% of the weekly limit, estimate; API: 0 USD.

1. A problem at a tool counts as a return (and in the `figure:` line) only with the cause of a linked one: the start of
   its error text, or the program of a shell call (`cause_of`, `is_return` in `fixes.py`). On the real store:
   `time-limit-vs-timeout-ban` 83 -> 13 returns, `profile-python-without-utf8` 372 -> 48, `recipe-rules-timeout-utility`
   128 -> 21; items whose place is not a tool are unchanged.
2. Headless browser steps (`headless__browser_` in the tool name) count neither in the packets nor in the scan
   (`retro_analyse.py`, which writes the problem records).
3. Number words from one to twelve, English and Ukrainian, count as numbers (`numbers` in `signals.py`).
4. `self_push.py` sets UTF-8 output in `main`.

Each new test failed on the old code and passes on the new one.

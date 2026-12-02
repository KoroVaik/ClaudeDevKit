# The retro scan flags experiment arms as "opus coder"

Status: built 2026-12-02 (spend-kit 0.1.11, routine), waits for the merge.

Spend: ~0.1% of the weekly limit, estimate; API: 0 USD

Task line of the retro (Retro: ClaudeDevKit, 2026-12-02), verbatim: «сканер ретро позначає "opus coder" для рук експерименту opus-low хибно: пропускати виклики з experiments.jsonl.»

Success criterion: a launch listed in experiments.jsonl gives no "opus coder" sign; a launch not listed still does (tests for both).

Result: `plugins/spend-kit/scripts/spend.py` leaves an Opus coder run out of `opus coder` when its `toolUseId` is in
`experiments.jsonl` (`signals.read_experiments`, the list the model-mismatch check reads); the spend tables still count
it. The logged coder launches were matched to their `meta.json` on the real data (read-only): 19 of 19. The test covers a
listed and an unlisted launch in one session.

Checks: after merging main, all 44 test modules pass one by one (1064 tests); lint 0 errors, docs check 0 errors. One
earlier `unittest discover` run, before that merge, hit its 600 s limit and had shown one error, whose test and cause are
unknown (the run was killed before printing it); it did not come back in the module runs.

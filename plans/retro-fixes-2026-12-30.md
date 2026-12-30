# Tasks the retro of 2026-12-30 handed over

Task of «M: Правки після ретро». Each point is a commit of its own with the trailer line `Retro-Item: <set>/<key>` where a key is named. The item files, with the
cause and the places: `~/.claude/rules-kit/sets/<set>/items/<key>.md`.

1. (item ClaudeDevKit/foreground-slow-tests) a long commands section in `.claude/dev-kit.md`, so the long-command hook knows the slow tests (`tools/run-tests.py`, `tools/tests/test_watch_servers*`).
2. (item agent-kit/asks-nobody-loads-question-rules) `plugins/agent-kit/hooks/session-line.py` leaves out the sections on questions, the count line, news and the
   launch line for a session that asks nobody. Check first what such a session still needs from them.
3. (item rules-kit/repeated-call-browser-noise) headless browser steps are not repeated calls (`packets.py`).
4. (item rules-kit/returns-count-generic-place) unrelated problems at a generic place are not counted as returns (`fixes.py`).
5. (item spend-kit/dup-launch-same-description) two launches are the same only when their tasks are alike too (`signals.py`).
6. The three rules-kit defects at the end of [BACKLOG.md](../BACKLOG.md) marked (retro): the spend table's hook context, the re-ask sign, the «чому б» question.

Found: points 3-5 were built before the retro named them, with tests, only without the trailer line, so the retro saw no build: 3 in b90dac5d and
b52c7a8c (`test_parts.py`, `test_retro.py`), 4 in b90dac5d (`test_fix_impact.py`), 5 in 951609b6
(`test_spend_signals.py`). The commit of this note carries their trailers.

Not here: the context-fill ask (with «M: Режими економії») and `unity-kit/operator-background-waits`.

Success: each point has a test that failed before and passes now (point 1: the hook refuses the command in the foreground); the BACKLOG items of points 3-6 are gone.

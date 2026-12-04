# Word cap hook: one hint, not a blocked turn

Source: retro of ClaudeDevKit, 2026-12-04, task line: «word-caps.py:160 - один непереривний натяк замість блокування ходу (no-op цикл у d73edf34)».

Problem: the word-cap Stop hook (word-caps.py around line 160) blocks the turn; in session d73edf34 this made a no-op loop.
Success criterion: the hook gives one hint that does not block the turn again for the same text; a test shows no loop.
Details: the retro's item files (rules-kit list) name the session part.

Status: done. Word-cap tests and the hook-related suites pass; the full suite hit the 400 s limit with no failure printed. Reviewer: no confident problems; its stale-hint doubt is fixed (a later Stop with no miss deletes the hint).
Spend: ~1% of the weekly limit, estimate; API: 0 USD.

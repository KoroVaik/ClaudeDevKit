# Six small defects of the backlog

Status: done 2026-12-23. Source: the items of BACKLOG.md that open with "Defect:" and the words below; their text there is the task.

1. the dev-kit cap hint is lost (`word-caps.py`; the cause is assumed: check it first)
2. the talk checks flag replies that are fine (`talk.py`)
3. the shell-trap hook refuses a correct scratch path, and tells a helper with no Write tool to use it (`windows-traps.py`).
   Only the false refusal goes away; the traps the hook stops stay stopped (each has a test).
4. `rules-kit check` prints the same session lines under many items (`retro_items.py`)
5. the weak code spot sign counts any commit whose subject has the word "fix" (`record_signs.py`)
6. a session's stored Remote Control id is never refreshed (`fill_bridges`, `sessions.py`)

Not here: the phone push seen once on 2026-12-05 (it waits for the owner's own report).

Success: each defect has a test that fails on the old code, or is closed with a checked reason; its item leaves BACKLOG.md
in the same commit. One commit per defect.

## Result

- All six fixed, one commit each with its backlog item removed; each new test fails on the old code.
- Defect 1, cause checked in past sessions: the same fix in agent-kit (0.2.15) raised the hints given after an over-cap
  reply from about 1% to 96%; leads, still on the transcript, got 9 of 63. In headless `claude -p` (4 runs) the
  transcript already held the reply at Stop, so the lag was not reproduced there.
- Defect 5: in this repo's last 30 days 3 commits count instead of 17, and no file reaches the sign's limit of 3. Known
  gap: a fix named only after a comma or at the end of a subject ("..., missed limit stop fix") is not counted.
- Defect 6: not seen live (a respawn with a new id); checked by a test.
- An independent review found no problem; the one hole it named in defect 3 is closed.
- Releases: agent-kit 0.2.44, dev-kit 0.1.318, rules-kit 0.1.61 (all routine).
- Spend: ~0.3% of the weekly limit, estimate; API: 0 USD

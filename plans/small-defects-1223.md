# Six small defects of the backlog

Status: open. Source: the items of BACKLOG.md that open with "Defect:" and the words below; their text there is the task.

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

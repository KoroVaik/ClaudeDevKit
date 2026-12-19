# Three agent-kit fixes handed over by the retro of 2026-12-19

Source: the retro's `task:` lines (no owner words of its own; the owner's complaints are in the items). Item files:
`C:/Users/korov/.claude/rules-kit/sets/agent-kit/items/<key>.md`.

1. `agent-kit/helper-line-twice`: after a helper launch the launch line already stands, the host asks for visible
   output and the session writes a second status line about the same helper. The rule (agent-kit `rules.md`, "Launch
   line" and "Waits") is ignored, so no new wording: a check, or another means, that stops the second line. It must not
   loop with the host's demand for output and must allow «**Без змін:**» and the line `dev-kit-sessions unchanged` prints.
2. `agent-kit/count-line-without-what`: `hooks/question-line.py` sends back a count line with a number above 0 that has
   no " - " part (nothing says what waits). The closing forms named in the rules stay allowed.
3. `agent-kit/small-helpers-full-rules`: add `rules-kit:approver` and `web-kit:shot-taker` to NARROW in agent-kit
   `hooks/session-line.py`; add `recipe-worker` and `catalogue-judge` to `narrow_helpers` in Zhratva's
   `.claude/agent-kit.json` (another repository: through the `other-repo-editor` helper).

Success: a failing test first for 1 and 2, then passing; the existing hook tests and the lint pass; each item's commit
carries its `Retro-Item: agent-kit/<key>` trailer and is recorded with `rules-kit change --item`.

## Status

- Not started.

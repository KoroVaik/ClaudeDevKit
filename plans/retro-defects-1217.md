# Three retro scan defects from BACKLOG.md

Status: started 2026-12-17 by the Lead (defects, no owner ask).

Items (BACKLOG.md, last three entries; remove them there when fixed):
1. The talk scan counts bold or italic title lines as sentences (`plugins/rules-kit/scripts/talk.py:151-154`; `agent-kit/hooks/word-caps.py:30` already skips them).
2. The replay writes a problem packet from an empty first part when a `seen:` line names no lines or agent (`plugins/rules-kit/scripts/fixes.py`, the root fallback).
3. The talk scan takes a status line at a task notification as the agent reply (`plugins/rules-kit/scripts/talk.py`, where it closes the owner turn).

Success criterion: a test for each case fails before and passes after; rules-kit bumped with its release mark.

## Result

- Item 1: `talk.py` skips a bold or italic title line (`TITLE_LINE`, same shape as word-caps).
- Item 2: `fixes.pick_part` reads a one-line `L<n>` and a skill or agent short name from the finding text, and never
  falls back to the bare session root (its excerpt was only start hooks); no named part means no problem packet.
- Item 3: `talk.owner_turns` closes the owner turn at a `queued_command` attachment holding a task notice.
- Tests: three new tests in `tools/tests/test_parts.py` and `test_fixes.py` fail before, pass after. rules-kit 0.1.42.

Spend: ~2% of the weekly limit, estimate; API: 0 USD
